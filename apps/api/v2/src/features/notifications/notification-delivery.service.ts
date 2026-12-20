import { notificationReminders } from './notification-reminders.sql.js';
import { Injectable, Logger } from '@nestjs/common';
import { GoogleAuth, type JWTInput } from 'google-auth-library';
import { config } from '../../core/config.js';
import { offerAudience } from '../engagement/sql/offer-visibility.sql.js';
import { PostgresService } from '../../database/postgres.service.js';
import {
  notificationChannel,
  notificationSounds,
} from './notification-delivery.policy.js';

interface Delivery {
  notification_id: string;
  device_id: string;
  push_token: string;
  attempts: number;
  event: string | null;
  title: string;
  expires_at: Date;
}

@Injectable()
export class NotificationDeliveryService {
  private readonly logger = new Logger(NotificationDeliveryService.name);
  private auth?: GoogleAuth;

  constructor(private readonly db: PostgresService) {}

  async metrics() {
    const { rows } = await this.db.query(
      `SELECT count(*) FILTER (WHERE completed_at IS NULL AND expires_at>now())::int AS queued,
        count(*) FILTER (WHERE completed_at IS NULL AND attempts>0 AND expires_at>now())::int AS retrying,
        count(*) FILTER (WHERE outcome='sent')::int AS accepted,
        count(*) FILTER (WHERE outcome='failed')::int AS failed,
        count(*) FILTER (WHERE outcome='expired')::int AS expired,
        count(*) FILTER (WHERE outcome='revoked')::int AS revoked,
        min(available_at) FILTER (WHERE completed_at IS NULL AND expires_at>now()) AS oldest_available_at
      FROM notification_deliveries WHERE expires_at>=now()-interval '7 days'`,
    );
    return { ...rows[0], window_days: 7 };
  }

  async preferences(userId: string) {
    const { rows } = await this.db.query<{
      promotions: boolean;
      quiet_hours: boolean;
    }>(
      'SELECT promotions,quiet_hours FROM notification_preferences WHERE user_id=$1',
      [userId],
    );
    return rows[0] ?? { promotions: false, quiet_hours: false };
  }

  async savePreferences(
    userId: string,
    input: { promotions: boolean; quiet_hours: boolean },
  ) {
    const { rows } = await this.db.query(
      `INSERT INTO notification_preferences (user_id,promotions,quiet_hours) VALUES ($1,$2,$3)
       ON CONFLICT (user_id) DO UPDATE SET promotions=EXCLUDED.promotions,quiet_hours=EXCLUDED.quiet_hours
       RETURNING promotions,quiet_hours`,
      [userId, input.promotions, input.quiet_hours],
    );
    return rows[0];
  }

  async queueEligibleCampaign(
    userId: string,
    latitude?: number,
    longitude?: number,
  ) {
    if (!config.FCM_PROJECT_ID) return;
    await this.db.transaction(async (tx) => {
      const consent = await tx.query(
        'SELECT user_id FROM notification_preferences WHERE user_id=$1 AND promotions FOR UPDATE',
        [userId],
      );
      if (!consent.rowCount) return;
      await tx.query(
        `WITH candidate AS (
           SELECT o.id FROM promotional_offers o
           WHERE o.enabled AND o.kind='BANNER'
             AND ${offerAudience('$1::text', '$2', '$3')}
             AND NOT EXISTS(SELECT FROM notification_campaign_receipts x
                            WHERE x.user_id=$1 AND x.offer_id=o.id)
             AND NOT EXISTS(SELECT FROM notification_campaign_receipts x
                            WHERE x.user_id=$1 AND x.created_at>now()-interval '24 hours')
           ORDER BY o.updated_at DESC,o.id DESC LIMIT 1
         ), claimed AS (
           INSERT INTO notification_campaign_receipts (user_id,offer_id)
           SELECT $1,id FROM candidate ON CONFLICT DO NOTHING RETURNING offer_id
         )
         SELECT emit_app_notification($1,'CAMPAIGN_AVAILABLE','PROMOTION','New 1More offer',
           'Open 1More to view your offer.',jsonb_build_object('campaign_id',offer_id,
             'latitude',$2::float8,'longitude',$3::float8),now()+interval '4 hours') FROM claimed`,
        [userId, latitude ?? null, longitude ?? null],
      );
    });
    await this.schedule();
  }

  async updateDevice(
    userId: string,
    input: {
      token: string;
      platform: 'android' | 'ios';
      enabled: boolean;
    },
  ) {
    if (!input.enabled) {
      await this.db.query(
        'UPDATE devices SET revoked_at=now(),updated_at=now() WHERE user_id=$1 AND push_token=$2',
        [userId, input.token],
      );
      return;
    }
    await this.db.query(
      `INSERT INTO devices (user_id,push_token,platform,updated_at)
       VALUES ($1,$2,$3,now())
       ON CONFLICT (push_token) DO UPDATE SET user_id=EXCLUDED.user_id,
         platform=EXCLUDED.platform, revoked_at=NULL,last_seen_at=now(),updated_at=now()`,
      [userId, input.token, input.platform],
    );
  }

  async drain(limit = 16) {
    if (!config.FCM_PROJECT_ID) return;
    const { rows } = await this.db.query<Delivery>(
      `WITH ready AS (
         SELECT q.notification_id,q.device_id
         FROM notification_deliveries q JOIN notifications n ON n.id=q.notification_id
         JOIN devices d ON d.id=q.device_id AND d.user_id=n.user_id
         JOIN users u ON u.id=n.user_id AND u.status='ACTIVE' AND u.deleted_at IS NULL
         LEFT JOIN notification_preferences p ON p.user_id=n.user_id
         WHERE q.completed_at IS NULL AND q.available_at<=now() AND q.expires_at>now()
           AND d.revoked_at IS NULL
           AND (n.type<>'PROMOTION' OR (p.promotions AND EXISTS (
             SELECT FROM promotional_offers o WHERE o.id=n.data->>'campaign_id' AND o.enabled
               AND (o.expires_at IS NULL OR o.expires_at>now())
               AND ${offerAudience('n.user_id', "(n.data->>'latitude')", "(n.data->>'longitude')")}
           )))
           AND (NOT COALESCE(p.quiet_hours,false) OR n.type='SAFETY' OR n.data->>'event' IN ('RIDER_DRIVER_FOUND','DRIVER_RIDE_REQUEST','DRIVER_RIDE_GRANTED','RIDER_DRIVER_ARRIVED','RIDER_RIDE_STARTED','RIDE_CANCELLED')
             OR (now() AT TIME ZONE 'Asia/Kolkata')::time BETWEEN time '08:00' AND time '21:59:59')

           AND (n.data->>'offer_id' IS NULL OR EXISTS (
             SELECT FROM ride_offers o JOIN rides r ON r.id=o.ride_id
             WHERE o.id=n.data->>'offer_id' AND o.status='SENT' AND o.expires_at>now()
               AND r.status='SEARCHING'
           ))
         ORDER BY q.available_at,q.notification_id,q.device_id LIMIT $1 FOR UPDATE OF q SKIP LOCKED
       )
       UPDATE notification_deliveries q SET available_at=now()+interval '2 minutes', attempts=q.attempts+1
       FROM ready, notifications n, devices d
       WHERE (q.notification_id,q.device_id)=(ready.notification_id,ready.device_id)
         AND n.id=q.notification_id AND d.id=q.device_id
       RETURNING q.notification_id,q.device_id,d.push_token,q.attempts,q.expires_at,
         n.data->>'event' AS event,n.title`,
      [limit],
    );
    if (rows.length === 0) return;
    await Promise.all(rows.map((row) => this.deliver(row)));
  }

  async recover() {
    await this.db.transaction(async (tx) => {
      const { rows } = await tx.query<{ acquired: boolean }>(
        'SELECT pg_try_advisory_xact_lock(720086) AS acquired',
      );
      if (rows[0]?.acquired) await tx.query(notificationReminders);
    });
    await this.db.query(
      `UPDATE notification_deliveries SET completed_at=now(),outcome='expired'
       WHERE (notification_id,device_id) IN (
         SELECT notification_id,device_id FROM notification_deliveries
         WHERE completed_at IS NULL AND expires_at<=now() ORDER BY expires_at
         LIMIT 1000 FOR UPDATE SKIP LOCKED
       )`,
    );
    await this.db.query(
      `DELETE FROM notification_deliveries WHERE (notification_id,device_id) IN (
         SELECT notification_id,device_id FROM notification_deliveries
         WHERE expires_at < now()-interval '30 days' LIMIT 1000
       )`,
    );
    await this.drain();
  }

  schedule() {
    return this.drain().catch(() => {
      this.logger.warn(
        'Push dispatch interrupted. Pending deliveries remain queued.',
      );
    });
  }

  private async deliver(row: Delivery) {
    let outcome: 'sent' | 'revoked' | 'failed' | 'retry' = 'retry';
    try {
      const auth = (this.auth ??= new GoogleAuth({
        scopes: ['https://www.googleapis.com/auth/firebase.messaging'],
        credentials: config.FCM_SERVICE_ACCOUNT_JSON
          ? (JSON.parse(config.FCM_SERVICE_ACCOUNT_JSON) as JWTInput)
          : undefined,
      }));
      const accessToken = await auth.getAccessToken();
      const ttl = Math.floor((row.expires_at.getTime() - Date.now()) / 1000);
      if (ttl <= 0) outcome = 'failed';
      else if (accessToken) {
        const sound = notificationSounds[row.event ?? ''];
        const response = await fetch(
          `https://fcm.googleapis.com/v1/projects/${config.FCM_PROJECT_ID}/messages:send`,
          {
            method: 'POST',
            headers: {
              Authorization: `Bearer ${accessToken}`,
              'Content-Type': 'application/json',
            },
            signal: AbortSignal.timeout(8000),
            body: JSON.stringify({
              message: {
                token: row.push_token,
                notification: {
                  title:
                    sound || row.event === 'CAMPAIGN_AVAILABLE'
                      ? row.title
                      : '1More update',
                  body: 'Open 1More to view the details.',
                },
                data: {
                  notification_id: row.notification_id,
                  sound: sound ?? '',
                },
                android: {
                  priority: sound ? 'HIGH' : 'NORMAL',
                  ttl: `${ttl}s`,
                  notification: {
                    channel_id: notificationChannel(sound),
                    icon: 'ic_notification',
                    sound: sound ?? 'default',
                    tag: row.notification_id,
                  },
                },
                apns: {
                  headers: {
                    'apns-expiration': String(
                      Math.floor(row.expires_at.getTime() / 1000),
                    ),
                    'apns-collapse-id': row.notification_id,
                  },
                  payload: {
                    aps: { sound: sound ? `${sound}.caf` : 'default' },
                  },
                },
              },
            }),
          },
        );
        if (response.ok) outcome = 'sent';
        else {
          const result = (await response.json().catch(() => null)) as {
            error?: { details?: { errorCode?: string }[] };
          } | null;
          if (
            result?.error?.details?.some(
              (detail) => detail.errorCode === 'UNREGISTERED',
            )
          ) {
            outcome = 'revoked';
          } else if (response.status === 400) {
            outcome = 'failed';
          }
          this.logger.warn({
            event: 'PUSH_PROVIDER_REJECTED',
            status: response.status,
          });
        }
      }
    } catch {
      this.logger.warn('Push provider request failed.');
    }
    await this.db.transaction(async (tx) => {
      if (outcome === 'revoked') {
        await tx.query(
          'UPDATE devices SET revoked_at=now(),updated_at=now() WHERE id=$1 AND push_token=$2',
          [row.device_id, row.push_token],
        );
      }
      if (outcome === 'sent') {
        await tx.query(
          'UPDATE notifications SET sent_at=now() WHERE id=$1 AND sent_at IS NULL',
          [row.notification_id],
        );
      }
      await tx.query(
        `UPDATE notification_deliveries
         SET completed_at=CASE WHEN $4 <> 'retry' OR attempts >= 5 THEN now() END,
             outcome=CASE WHEN $4='retry' AND attempts>=5 THEN 'failed' ELSE $4 END,
             available_at=now()+make_interval(secs => (30 * power(2, attempts-1))::integer + floor(random() * 10)::integer)
         WHERE (notification_id,device_id,attempts)=($1,$2,$3)`,
        [row.notification_id, row.device_id, row.attempts, outcome],
      );
    });
  }
}
