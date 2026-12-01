import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { it } from 'node:test';
import { create_application } from '../bootstrap.js';
import { config } from '../core/config.js';
import { PostgresService } from '../database/postgres.service.js';
import { AdminAuditRepository } from '../database/admin-audit.repository.js';
import { offerCreate } from '../features/engagement/dto/engagement.dto.js';
import { EngagementRepository } from '../features/engagement/engagement.repository.js';
import { PromotionalOfferRepository } from '../features/engagement/promotional-offer.repository.js';
import { PromotionalOfferService } from '../features/engagement/promotional-offer.service.js';
import { CloudinaryService } from '../infra/media/cloudinary.js';
import { RideCouponRepository } from '../features/engagement/ride-coupon.repository.js';
import { DriverOperationsService } from '../features/driver_operations/driver_operations.service.js';
import { upiCheckoutRide } from '../features/wallet/sql/ride-upi.sql.js';
import { RideUpi } from '../features/wallet/ride-upi.js';
import { WalletRideRepository } from '../features/wallet/wallet-ride.repository.js';
import type { RazorpayWallet } from '../features/wallet/razorpay-wallet.js';
import { receiptSql } from '../features/payment/sql/receipt.sql.js';
import { leaderboardSql } from '../features/engagement/sql/leaderboard.sql.js';

it(
  'calculates role-specific streaks and applies promotional visibility in PostgreSQL',
  { skip: process.env.LIF_RUN_SQL_PILOT !== '1' },
  async (t) => {
    const url = new URL(config.DB_STRING);
    assert.equal(url.hostname, '127.0.0.1');
    assert.equal(url.pathname, '/lif_migration_test');
    const app = await create_application({ logger: false });
    const db = app.get(PostgresService);
    const engagement = app.get(EngagementRepository);
    const offers = app.get(PromotionalOfferRepository);
    const service = app.get(PromotionalOfferService);
    const coupons = app.get(RideCouponRepository);
    const rider = randomUUID();
    const driver = randomUUID();
    const peer = randomUUID();
    const tied = randomUUID();
    const admin = randomUUID();
    const profile = randomUUID();
    const offerIds: string[] = [];
    const auditId = randomUUID();
    try {
      await db.query(
        `INSERT INTO users(id,role,first_name,last_name,updated_at)
        VALUES ($1,'RIDER','Test','Rider',NOW()),($2,'DRIVER','Test','Driver',NOW()),
        ($3,'RIDER','Another','Rider',NOW()),($4,'ADMIN','Test','Admin',NOW()),
        ($5,'RIDER','Tied','Rider',NOW())`,
        [rider, driver, peer, admin, tied],
      );
      await db.query(
        'INSERT INTO driver_profiles(id,user_id,updated_at) VALUES($1,$2,NOW())',
        [profile, driver],
      );
      const tag = randomUUID();
      const ride = `INSERT INTO rides (
        id,rider_id,driver_id,status,pickup_address,pickup_latitude,pickup_longitude,
        dropoff_address,dropoff_latitude,dropoff_longitude,completed_at,actual_distance_m,updated_at
      )
      SELECT gen_random_uuid()::text,$1,$2,$3,$4,25,87,'Destination',25.1,87.1,
        CASE WHEN offset_days=0 THEN NOW() ELSE
          (((NOW() AT TIME ZONE 'Asia/Kolkata')::date-offset_days)::timestamp + interval '12 hours') AT TIME ZONE 'Asia/Kolkata'
        END,1500,NOW() FROM unnest($5::int[]) offset_days`;
      await db.query(ride, [
        rider,
        profile,
        'COMPLETED',
        tag,
        [0, 0, 1, 2, 3, 4, 5, 6, 7],
      ]);
      await db.query(ride, [peer, null, 'COMPLETED', tag, [2, 3, 5]]);
      await db.query(ride, [
        tied,
        null,
        'COMPLETED',
        tag,
        [0, 1, 2, 3, 4, 5, 6],
      ]);
      await db.query(ride, [rider, profile, 'CANCELLED', tag, [8]]);
      await db.query(
        "UPDATE users SET avatar_url='https://example.invalid/rank.webp' WHERE id=$1",
        [tied],
      );
      const stats = await engagement.home(rider, {});
      assert.equal((await engagement.home(admin, {})).total_rides, 0);
      assert.equal((await engagement.home(driver, {})).total_rides, 9);
      assert.equal(stats.current_streak, 8);
      assert.equal(stats.total_rides, 9);
      assert.equal(stats.total_metres, 13_500);
      assert.equal((await engagement.home(peer, {})).current_streak, 0);
      const unknown = randomUUID();
      await assert.rejects(engagement.home(unknown, {}), {
        error_code: 'ENGAGEMENT_ACCESS_REQUIRED',
      });
      const {
        rows: [archive],
      } = await db.query<{ start: string; year: string }>(`
        SELECT (date_trunc('year',NOW() AT TIME ZONE 'Asia/Kolkata')-interval '1 year')::date::text AS year,
          (date_trunc('year',NOW() AT TIME ZONE 'Asia/Kolkata')-interval '11 months')::date::text AS start`);
      assert.ok(archive);
      await db.query(
        `INSERT INTO rides (id,rider_id,status,pickup_address,pickup_latitude,pickup_longitude,
          dropoff_address,dropoff_latitude,dropoff_longitude,completed_at,updated_at)
          VALUES ($1,$2,'COMPLETED',$3,25,87,'Destination',25.1,87.1,
            ($4::date::timestamp AT TIME ZONE 'Asia/Kolkata'),NOW())`,
        [randomUUID(), peer, tag, archive.start],
      );
      // This integration uses a dedicated database and simulates the initial publication.
      // Activated partners can retain a different stored account role.
      await db.query(
        "UPDATE users SET role='RIDER',partner_activated_at=NOW() WHERE id=$1",
        [driver],
      );
      await db.query("DELETE FROM leaderboard_periods WHERE period='weekly'");
      await engagement.refreshLeaderboard();
      const archivedMonth = {
        period: 'monthly',
        role: 'RIDER',
        page: 1,
        period_start: archive.start,
      } as const;
      const archivedYear = {
        ...archivedMonth,
        period: 'yearly',
        period_start: archive.year,
      } as const;
      for (const query of [archivedMonth, archivedYear]) {
        const snapshot = await engagement.adminStandings(query);
        assert.ok(snapshot.periods.includes(query.period_start));
        assert.equal(
          snapshot.rows.find(({ user_id }) => user_id === peer)?.name,
          'Another R.',
        );
      }
      const liveAdmin = await engagement.adminStandings({
        period: 'weekly',
        role: 'DRIVER',
        page: 1,
      });
      assert.deepEqual(liveAdmin.periods, []);
      assert.equal(liveAdmin.period_start, null);
      assert.ok(liveAdmin.rows.some(({ user_id }) => user_id === driver));
      const audit = app.get(AdminAuditRepository);
      const audited = {
        request_id: auditId,
        actor_id: admin,
        method: 'GET',
        path: '/api/v2/admin/leaderboard',
        action: 'View leaderboard standings',
        started_at: new Date(),
        completed_at: new Date(),
        status_code: 200,
      };
      await Promise.all([audit.recordRead(audited), audit.recordRead(audited)]);
      const auditRows = await db.query<{
        actor_id: string;
        status_code: number;
      }>(
        'SELECT actor_id,status_code FROM admin_activity WHERE request_id=$1',
        [auditId],
      );
      assert.deepEqual(auditRows.rows, [{ actor_id: admin, status_code: 200 }]);
      const plan = await db.query(`EXPLAIN (FORMAT JSON) ${leaderboardSql}`, [
        rider,
        'weekly',
        26,
        0,
      ]);
      assert.doesNotMatch(
        JSON.stringify(plan.rows),
        /"Relation Name":"(?:rides|driver_profiles)"/,
      );
      assert.match(JSON.stringify(plan.rows), /"Index Name":"users_pkey"/);
      const weekly = await engagement.standings(rider, {
        period: 'weekly',
        page: 1,
      });
      assert.equal(weekly.my_period_streak, 7);
      assert.equal(weekly.my_rank, 1);
      assert.equal(weekly.rows.find((row) => row.name === 'Tied R.')?.rank, 1);
      assert.equal(
        weekly.rows.find((row) => row.name === 'Tied R.')?.avatar_url,
        'https://example.invalid/rank.webp',
      );
      const driverBoard = await engagement.standings(driver, {
        period: 'weekly',
        page: 1,
      });
      assert.equal(driverBoard.role, 'DRIVER');
      assert.equal(driverBoard.my_period_streak, 7);
      assert.ok(!driverBoard.rows.some((row) => row.name === 'Another R.'));
      assert.equal((await engagement.home(driver, {})).total_rides, 9);
      await db.query(
        "UPDATE users SET role='DRIVER',partner_activated_at=NULL WHERE id=$1",
        [driver],
      );
      for (const period of ['weekly', 'monthly', 'yearly'] as const) {
        const staffBoard = await engagement.standings(admin, {
          period,
          page: 1,
        });
        assert.equal(staffBoard.role, 'RIDER');
        assert.equal(staffBoard.my_rank, null);
      }
      await assert.rejects(
        engagement.standings(unknown, { period: 'weekly', page: 1 }),
        { error_code: 'ENGAGEMENT_ACCESS_REQUIRED' },
      );
      const {
        rows: [calendar],
      } = await db.query<{ month: number; year: number }>(`
        SELECT extract(day FROM NOW() AT TIME ZONE 'Asia/Kolkata')::int AS month,
          extract(doy FROM NOW() AT TIME ZONE 'Asia/Kolkata')::int AS year`);
      for (const [period, allowed] of [
        ['monthly', calendar!.month],
        ['yearly', calendar!.year],
      ] as const) {
        assert.equal(
          (await engagement.standings(rider, { period, page: 1 }))
            .my_period_streak,
          Math.min(8, allowed),
        );
      }

      const create = async (overrides: Record<string, unknown>) => {
        const offer = await offers.save(
          admin,
          offerCreate.parse({
            title: 'Fixture banner',
            enabled: true,
            route: 'saved-places',
            images: [
              'https://example.invalid/one.webp',
              'https://example.invalid/two.webp',
            ],
            ...overrides,
          }),
        );
        offerIds.push(offer.id);
        return offer;
      };
      const global = await create({ blacklistedUserIds: [peer] });
      const local = await create({
        audienceType: 'SELECTED',
        selectedUserIds: [rider, peer],
        blacklistedUserIds: [peer],
        isLocationBased: true,
        locations: [{ latitude: 25, longitude: 87, radiusKm: 2 }],
      });
      const draft = await create({ enabled: false });
      const media = app.get(CloudinaryService);
      t.mock.method(
        media,
        'upload_image',
        async (file: { file_name: string }) => {
          if (file.file_name === 'fail.png')
            throw new Error('Media fixture failed');
          return {
            public_id: file.file_name,
            url: `https://example.invalid/${file.file_name}.webp`,
          };
        },
      );
      const discarded: string[] = [];
      t.mock.method(media, 'discard_image', async (id: string) => {
        discarded.push(id);
      });
      const image = (name: string) => ({
        file_name: name,
        data_url:
          'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0d8AAAAASUVORK5CYII=',
      });
      const uploadInput = (names: string[]) =>
        offerCreate.parse({
          title: 'Uploaded banners',
          enabled: true,
          route: 'saved-places',
          image_uploads: names.map(image),
        });
      const published = await service.save(
        admin,
        uploadInput(['first.png', 'second.png']),
      );
      offerIds.push(published.id);
      assert.deepEqual(published.images, [
        'https://example.invalid/first.png.webp',
        'https://example.invalid/second.png.webp',
      ]);
      await assert.rejects(
        service.save(admin, uploadInput(['orphan.png', 'fail.png'])),
        /Media fixture failed/,
      );
      assert.deepEqual(discarded, ['orphan.png']);
      const ids = async (
        user: string,
        location: { latitude?: number; longitude?: number } = {},
      ) =>
        (await engagement.home(user, location)).offers.map((offer) => offer.id);
      assert.ok((await ids(rider)).includes(global.id));
      assert.ok((await ids(rider)).includes(published.id));
      assert.ok(
        !(await ids(peer, { latitude: 25, longitude: 87 })).includes(global.id),
      );
      assert.ok(
        !(await ids(peer, { latitude: 25, longitude: 87 })).includes(local.id),
      );
      assert.ok(
        !(await ids(driver, { latitude: 25, longitude: 87 })).includes(
          local.id,
        ),
      );
      assert.ok(!(await ids(rider)).includes(local.id));
      assert.ok(
        !(await ids(rider, { latitude: 26, longitude: 87 })).includes(local.id),
      );
      const visible = (
        await engagement.home(rider, { latitude: 25.005, longitude: 87 })
      ).offers.find((row) => row.id === local.id);
      assert.deepEqual(visible?.images, local.images);
      assert.equal(visible?.route, 'saved-places');
      assert.ok(!(await ids(rider)).includes(draft.id));
      const { id, created_at: _, updated_at: __, ...fields } = global;
      await assert.rejects(
        offers.save(admin, { ...fields, revision: 20 }, id),
        { error_code: 'OFFER_CHANGED' },
      );
      const disabled = await offers.save(
        admin,
        { ...fields, enabled: false },
        id,
      );
      assert.equal(disabled.revision, 2);
      assert.ok(!(await ids(rider)).includes(id));
      assert.equal(
        offerCreate.safeParse({ ...fields, route: 'https://example.invalid' })
          .success,
        false,
      );
      const campaign = await create({
        kind: 'COUPON',
        audienceType: 'SELECTED',
        selectedUserIds: [rider, peer],
        blacklistedUserIds: [peer],
        isLocationBased: true,
        locations: [{ latitude: 25, longitude: 87, radiusKm: 1 }],
        coupon: {
          code: 'PILOT25',
          role: 'RIDER',
          mode: 'PERCENT',
          value: 25,
          expiresAt: new Date(Date.now() + 60_000).toISOString(),
          limit: 1,
          accountLimit: 1,
        },
      });
      assert.ok(!(await ids(rider)).includes(campaign.id));

      const fixtureRide = async (owner: string, latitude = 25) => {
        const rideId = randomUUID();
        await db.query(
          `INSERT INTO rides(id,rider_id,driver_id,status,pickup_address,pickup_latitude,
          pickup_longitude,dropoff_address,dropoff_latitude,dropoff_longitude,completed_at,final_fare,updated_at)
          VALUES($1,$2,$3,'COMPLETED',$4,$5,87,'Destination',25.1,87.1,NOW(),100,NOW())`,
          [rideId, owner, profile, tag, latitude],
        );
        return rideId;
      };
      const first = await fixtureRide(rider);
      const second = await fixtureRide(rider);
      assert.equal(
        (await coupons.checkout(rider, first)).offers.find(
          (offer) => offer.id === campaign.id,
        )?.discount_amount,
        '25.00',
      );
      assert.equal((await coupons.checkout(driver, first)).offers.length, 0);
      assert.equal(
        (await coupons.checkout(peer, await fixtureRide(peer))).offers.length,
        0,
      );
      assert.equal(
        (await coupons.checkout(rider, await fixtureRide(rider, 26))).offers
          .length,
        0,
      );
      const claims = await Promise.allSettled([
        coupons.choose(rider, first, campaign.id),
        coupons.choose(rider, second, campaign.id),
      ]);
      assert.equal(
        claims.filter((claim) => claim.status === 'fulfilled').length,
        1,
      );
      const discountedRide = claims[0]?.status === 'fulfilled' ? first : second;
      const methodAmount = await db.query<{ final_fare: string }>(
        upiCheckoutRide,
        [discountedRide, rider],
      );
      assert.equal(methodAmount.rows[0]?.final_fare, '75.00');
      assert.equal(
        (await coupons.checkout(driver, discountedRide)).applied?.id,
        campaign.id,
      );
      const operations = app.get(DriverOperationsService);
      const discountedContext = await operations.context(
        driver,
        discountedRide,
      );
      assert.equal(discountedContext.trip.coupon_id, campaign.id);
      assert.equal(Number(discountedContext.trip.coupon_payable), 75);
      assert.equal(Number(discountedContext.trip.discount_amount), 25);
      await operations.payment(rider, discountedRide, 'CASH');
      await assert.rejects(coupons.choose(rider, discountedRide, null), {
        error_code: 'RIDE_COUPON_LOCKED',
      });
      await operations.payment(driver, discountedRide, 'CASH', {
        received: true,
      });
      const payment = await db.query<{ amount: string; status: string }>(
        'SELECT amount,status FROM payments WHERE ride_id=$1',
        [discountedRide],
      );
      assert.deepEqual(payment.rows[0], {
        amount: '75.00',
        status: 'CAPTURED',
      });
      const receipt = await db.query<{
        final_fare: string;
        discount_amount: string;
        payment: { amount: string };
      }>(receiptSql, [discountedRide, rider]);
      assert.equal(Number(receipt.rows[0]?.final_fare), 100);
      assert.equal(Number(receipt.rows[0]?.discount_amount), 25);
      assert.equal(Number(receipt.rows[0]?.payment.amount), 75);
      const fixed = await create({
        kind: 'COUPON',
        coupon: {
          code: 'PILOT10',
          role: 'DRIVER',
          mode: 'FIXED',
          value: 10,
          expiresAt: new Date(Date.now() + 60_000).toISOString(),
          limit: null,
          accountLimit: 2,
        },
      });
      const walletRide = await fixtureRide(rider);
      const upiRide = await fixtureRide(rider);
      await coupons.choose(driver, walletRide, null, 'PILOT10');
      await coupons.choose(driver, upiRide, fixed.id);
      assert.equal(
        (await coupons.checkout(driver, walletRide)).applied?.code,
        'PILOT10',
      );
      await db.query(
        `INSERT INTO fare_quotes(id,ride_id,vehicle_type,distance_m,duration_s,base_fare,distance_fare,
        time_fare,total_fare,expires_at,selected_at,category_snapshot,updated_at)
        VALUES ($1,$2,'SEDAN',1000,60,100,0,0,100,NOW(),NOW(),
        '{"payment_policy":{"direct_upi_enabled":true,"commission_percent":0}}'::jsonb,NOW())`,
        [randomUUID(), upiRide],
      );
      const {
        rows: [flags],
      } = await db.query<{
        wallet_ride_collection_enabled: boolean;
        razorpay_ride_upi_enabled: boolean;
      }>(
        "SELECT wallet_ride_collection_enabled,razorpay_ride_upi_enabled FROM payout_schedules WHERE id='default'",
      );
      await db.query(`INSERT INTO payout_schedules(id,wallet_ride_collection_enabled,razorpay_ride_upi_enabled,updated_at)
        VALUES('default',true,true,NOW()) ON CONFLICT(id) DO UPDATE
        SET wallet_ride_collection_enabled=true,razorpay_ride_upi_enabled=true`);
      try {
        const wallet = app.get(WalletRideRepository);
        await assert.rejects(wallet.pay_ride(rider, walletRide), {
          error_code: 'WALLET_INSUFFICIENT_BALANCE',
        });
        assert.equal(
          (await coupons.checkout(driver, walletRide)).editable,
          true,
        );
        await db.query(
          `INSERT INTO wallets(id,user_id,kind,currency,available_paise)
          VALUES($1,$2,'RIDER','INR',20000) ON CONFLICT(user_id,kind) DO UPDATE SET available_paise=20000`,
          [randomUUID(), rider],
        );
        const walletPayment = await wallet.pay_ride(rider, walletRide);
        assert.equal(Number(walletPayment?.amount), 90);
        const {
          rows: [balance],
        } = await db.query<{ available_paise: string }>(
          "SELECT available_paise FROM wallets WHERE user_id=$1 AND kind='RIDER'",
          [rider],
        );
        assert.equal(balance?.available_paise, '11000');
        const upi = new RideUpi(db, {
          credential_mode: 'live',
          create_order: async (receipt: string, amount: number) => {
            assert.equal(amount, 9000);
            return {
              id: `order_${upiRide.replaceAll('-', '')}`,
              receipt,
              currency: 'INR',
              amount,
              status: 'created',
            };
          },
        } as unknown as RazorpayWallet);
        assert.equal((await upi.checkout(rider, upiRide)).amount_paise, '9000');
      } finally {
        await db.query(
          `UPDATE payout_schedules SET wallet_ride_collection_enabled=$1,razorpay_ride_upi_enabled=$2
          WHERE id='default'`,
          [
            flags?.wallet_ride_collection_enabled ?? false,
            flags?.razorpay_ride_upi_enabled ?? false,
          ],
        );
      }
      assert.equal(
        (
          await engagement.standings(rider, {
            period: 'weekly',
            page: 1,
          })
        ).total_rides,
        9,
      );
      assert.ok((await engagement.home(rider, {})).total_rides > 9);
      await db.query("UPDATE users SET first_name='Renamed' WHERE id=$1", [
        peer,
      ]);
      assert.ok(weekly.rows.some(({ name }) => name === 'Another R.'));
      assert.ok(
        (
          await engagement.standings(rider, {
            period: 'weekly',
            page: 1,
          })
        ).rows.some(({ name }) => name === 'Another R.'),
      );
      await engagement.refreshLeaderboard();
      assert.ok(
        (
          await engagement.standings(rider, {
            period: 'weekly',
            page: 1,
          })
        ).rows.some(({ name }) => name === 'Renamed R.'),
      );
      for (const query of [archivedMonth, archivedYear]) {
        const snapshot = await engagement.adminStandings(query);
        assert.equal(
          snapshot.rows.find(({ user_id }) => user_id === peer)?.name,
          'Another R.',
        );
      }
    } finally {
      await db.query('DELETE FROM admin_activity WHERE request_id=$1', [
        auditId,
      ]);
      await db.query(
        'DELETE FROM leaderboard_snapshots WHERE user_id=ANY($1::text[])',
        [[rider, driver, peer, tied]],
      );
      await db.query(
        'DELETE FROM ride_coupon_redemptions WHERE offer_id=ANY($1::text[])',
        [offerIds],
      );
      await db.query(
        'DELETE FROM promotional_offers WHERE id=ANY($1::text[])',
        [offerIds],
      );
      await db.query(
        `DELETE FROM wallet_entries WHERE wallet_id IN (
        SELECT id FROM wallets WHERE user_id=ANY($1::text[]))`,
        [[rider, driver, peer, tied]],
      );
      await db.query('DELETE FROM wallets WHERE user_id=ANY($1::text[])', [
        [rider, driver, peer, tied],
      ]);
      await db.query(
        `DELETE FROM payments WHERE ride_id IN (
        SELECT id FROM rides WHERE rider_id=ANY($1::text[]))`,
        [[rider, peer, tied]],
      );
      await db.query('DELETE FROM rides WHERE rider_id=ANY($1::text[])', [
        [rider, peer, tied],
      ]);
      await db.query('DELETE FROM driver_profiles WHERE id=$1', [profile]);
      await db.query('DELETE FROM users WHERE id=ANY($1::text[])', [
        [rider, driver, peer, admin, tied],
      ]);
      await app.close();
    }
  },
);
