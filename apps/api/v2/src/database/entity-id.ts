import type { SqlClient } from './postgres.service.js';

export async function nextEntityId(db: SqlClient): Promise<string> {
  const { rows } = await db.query<{ id: string }>(
    'SELECT next_entity_id() AS id',
  );
  return rows[0]!.id;
}
