import { EventEmitter } from 'node:events';
import type { Pool } from 'pg';
import {
  PostgresService,
  type SqlClient,
} from '../database/postgres.service.js';
import assert from 'node:assert/strict';
import { it } from 'node:test';
import { database_connection_url } from '../infra/database/connection_url.js';
import { transaction_with_connection_retry } from '../../prisma/transaction_retry.js';
import type {
  AppPrismaClient,
  TransactionClient,
} from '../../prisma/client.js';

it('allows time for a remote PostgreSQL connection while preserving connection settings', () => {
  const input =
    'postgresql://fixture:fixture%40secret@localhost:5432/api_unit_test?sslmode=require&schema=public';
  const url = new URL(database_connection_url(input));
  assert.equal(url.searchParams.get('connect_timeout'), '15');
  assert.equal(url.searchParams.get('pool_timeout'), '30');
  assert.equal(url.searchParams.get('sslmode'), 'require');
  assert.equal(url.searchParams.get('schema'), 'public');
  assert.equal(url.username, 'fixture');
  assert.equal(url.password, 'fixture%40secret');
});

it('bounds each serverless pool while keeping explicit operator settings and local pools', () => {
  const input = 'postgresql://fixture:password@localhost/api_unit_test';
  const hosted = new URL(database_connection_url(input, { serverless: true }));
  assert.equal(hosted.searchParams.get('connection_limit'), '5');
  const local = new URL(database_connection_url(input, { serverless: false }));
  assert.equal(local.searchParams.get('connection_limit'), null);
  const custom = new URL(
    database_connection_url(
      input + '?connection_limit=2&pool_timeout=0&connect_timeout=25',
      { serverless: true },
    ),
  );
  assert.equal(custom.searchParams.get('connection_limit'), '2');
  assert.equal(custom.searchParams.get('pool_timeout'), '0');
  assert.equal(custom.searchParams.get('connect_timeout'), '25');
});

it('pins legacy pg TLS aliases while preserving explicit libpq and local modes', () => {
  const input = 'postgresql://localhost/api_unit_test?';
  const pgUrl = (query: string) =>
    new URL(database_connection_url(input + query, { nodePostgres: true }));
  for (const mode of ['prefer', 'require', 'verify-ca']) {
    const url = pgUrl('sslmode=' + mode + '&channel_binding=require');
    assert.equal(url.searchParams.get('sslmode'), 'verify-full');
    assert.equal(url.searchParams.get('channel_binding'), 'require');
  }
  assert.equal(
    pgUrl('uselibpqcompat=true&sslmode=require').searchParams.get('sslmode'),
    'require',
  );
  assert.equal(pgUrl('sslmode=disable').searchParams.get('sslmode'), 'disable');
  assert.equal(pgUrl('').searchParams.get('sslmode'), null);
});

it('recovers one failed transaction acquisition, including Prisma initialization errors, before running writes once', async () => {
  for (const failure of [
    { code: 'P2024' },
    { errorCode: 'P2024' },
    { code: 'P2028' },
  ]) {
    let attempts = 0,
      writes = 0;
    const database = {
      $transaction: async (
        work: (tx: TransactionClient) => Promise<string>,
        options: Record<string, unknown>,
      ) => {
        assert.equal(options.maxWait, 30000);
        assert.equal(options.timeout, 12000);
        if (++attempts === 1) throw failure;
        return work({} as TransactionClient);
      },
    } as unknown as AppPrismaClient;
    const result = await transaction_with_connection_retry(
      database,
      async () => {
        writes++;
        return 'saved';
      },
      { timeout: 12000 },
    );
    assert.equal(result, 'saved');
    assert.equal(attempts, 2);
    assert.equal(writes, 1);
  }
});

it('does not replay an entered transaction or a lost commit acknowledgement', async () => {
  for (const afterCommit of [false, true]) {
    let attempts = 0,
      writes = 0;
    const error = { code: 'P2024' };
    const database = {
      $transaction: async (work: (tx: TransactionClient) => Promise<void>) => {
        attempts++;
        await work({} as TransactionClient);
        throw error;
      },
    } as unknown as AppPrismaClient;
    await assert.rejects(
      transaction_with_connection_retry(database, async () => {
        writes++;
        if (!afterCommit) throw error;
      }),
      (caught) => caught === error,
    );
    assert.equal(attempts, 1);
    assert.equal(writes, 1);
  }
});

it('bounds acquisition retries and preserves unrelated database errors', async () => {
  for (const code of ['P2024', 'P1000', 'P2002', 'P1001']) {
    let attempts = 0;
    const error = { code };
    const database = {
      $transaction: async () => {
        attempts++;
        throw error;
      },
    } as unknown as AppPrismaClient;
    await assert.rejects(
      transaction_with_connection_retry(database, async () => {}),
      (caught) => caught === error,
    );
    assert.equal(attempts, code === 'P2024' ? 2 : 1);
  }
});

it('respects an explicit database connection timeout', () => {
  const url = database_connection_url(
    'postgresql://localhost/api_unit_test?connect_timeout=30&pool_timeout=20',
  );
  assert.equal(new URL(url).searchParams.get('connect_timeout'), '30');
  assert.equal(new URL(url).searchParams.get('pool_timeout'), '20');
});

it('leaves other Prisma connection protocols unchanged', () => {
  const url = 'prisma://localhost/?api_key=fixture';
  assert.equal(database_connection_url(url), url);
});

it('does not expose a malformed connection string in startup errors', () => {
  assert.throws(
    () => database_connection_url('fixture-private-invalid-connection'),
    (error) =>
      error instanceof Error &&
      !error.message.includes('fixture-private-invalid-connection') &&
      !('input' in error),
  );
});

it('rejects work through a transaction handle once the callback has finished', async () => {
  const statements: { text: string; query_timeout: number }[] = [];
  const releases: boolean[] = [];
  const pool = Object.assign(new EventEmitter(), {
    connect: async () => ({
      query: async (sql: { text: string; query_timeout: number }) => {
        statements.push(sql);
        return {
          command: sql.text === 'COMMIT' ? 'COMMIT' : 'SELECT',
          rows: [],
        };
      },
      release: (discard: boolean) => releases.push(discard),
    }),
  });
  const database = new PostgresService(pool as unknown as Pool);
  let retained: SqlClient | undefined;
  await database.transaction(
    async (tx) => {
      retained = tx;
      await tx.query('SELECT 1');
    },
    'READ COMMITTED',
    { checkoutMs: 10000, statementMs: 30000 },
  );
  assert.ok(retained);
  await assert.rejects(retained.query('SELECT 2'), /transaction is closed/);
  assert.equal(statements.at(-1)?.text, 'COMMIT');
  assert.ok(statements.every((statement) => statement.query_timeout === 35000));
  assert.deepEqual(releases, [false]);
});

it('keeps healthy connections after SQL errors and discards broken connections', async () => {
  const releases: boolean[] = [];
  let failure: { code?: string; message?: string } = { code: '23505' };
  const pool = Object.assign(new EventEmitter(), {
    connect: async () => ({
      query: async () => {
        throw failure;
      },
      release: (discard: boolean) => releases.push(discard),
    }),
  });
  const database = new PostgresService(pool as unknown as Pool);
  await assert.rejects(database.query('INSERT'), {
    error_code: 'RECORD_EXISTS',
  });
  failure = { code: '08006' };
  await assert.rejects(database.query('SELECT 1'), {
    error_code: 'DATABASE_UNAVAILABLE',
  });
  failure = { code: 'EPIPE' };
  await assert.rejects(database.query('SELECT 1'), {
    error_code: 'DATABASE_UNAVAILABLE',
  });
  failure = new Error('Connection terminated unexpectedly');
  await assert.rejects(database.query('SELECT 1'), {
    error_code: 'DATABASE_UNAVAILABLE',
  });
  assert.deepEqual(releases, [false, true, true, true]);
});
