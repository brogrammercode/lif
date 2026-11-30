import { Injectable } from '@nestjs/common';
import {
  requireActiveAccount,
  requireDriverWalletAccess,
} from '../../database/account-locks.js';
import { AppError } from '../../core/error.js';
import {
  PostgresService,
  type SqlClient,
} from '../../database/postgres.service.js';
import { present_payout_schedule } from '../wallet/payout-schedule.js';
import { readPayoutSchedule } from '../wallet/sql/payout-cycles.sql.js';
import {
  driverBalance,
  driverEarnings,
  ledgerEntries,
  walletRow,
} from '../wallet/sql/wallet-ledger.sql.js';
import { payout_schedule_id } from '../wallet/wallet-controls.js';
import { supportAccountSql as sql } from './sql/support-account.sql.js';
import type { AccountIntent, AccountTopic } from './support-account.intent.js';

type Field = {
  label: string;
  value: string;
  format?: 'status' | 'date' | 'money';
  currency?: string;
};
type Destination =
  | 'ride'
  | 'driver_ride'
  | 'rides'
  | 'driver_rides'
  | 'wallet'
  | 'driver_wallet'
  | 'profile'
  | 'vehicles'
  | 'partner'
  | 'partner_exit'
  | 'places'
  | 'notifications'
  | 'support'
  | 'emergency';
type Card = {
  kind: AccountTopic;
  title: string;
  fields: Field[];
  destination: Destination;
  record_id?: string;
};
export type AccountAnswer = {
  version: 1;
  as_of: string;
  cards: Card[];
  required_role?: 'DRIVER';
};
type Values = Record<string, string | null>;

const field = (
  label: string,
  value: string | Date | null | undefined,
  format?: Field['format'],
): Field[] =>
  value
    ? [
        {
          label,
          value: value instanceof Date ? value.toISOString() : value,
          ...(format ? { format } : {}),
        },
      ]
    : [];

function money(
  label: string,
  value: string | null | undefined,
  currency: string,
  fromPaise = false,
): Field[] {
  if (value == null) return [];
  if (!fromPaise) return [{ label, value, currency, format: 'money' }];
  if (!/^-?\d+$/.test(value)) return [];
  const amount = BigInt(value);
  const absolute = amount < 0n ? -amount : amount;
  return [
    {
      label,
      value: `${amount < 0n ? '-' : ''}${absolute / 100n}.${String(absolute % 100n).padStart(2, '0')}`,
      currency,
      format: 'money',
    },
  ];
}

function card(
  kind: AccountTopic,
  title: string,
  destination: Destination,
  fields: Field[],
  record_id?: string,
): Card {
  return {
    kind,
    title,
    fields,
    destination,
    ...(record_id ? { record_id } : {}),
  };
}

@Injectable()
export class SupportAccountRepository {
  constructor(private readonly db: PostgresService) {}

  async answer(
    userId: string,
    ticketId: string,
    intent: AccountIntent,
    rideId: string | null,
  ) {
    return this.db.transaction(async (tx) => {
      const { role } = await requireActiveAccount(tx, userId);
      const driver = role === 'DRIVER' && !intent.rider;
      const driverFinancial = intent.topics.some(
        (topic) =>
          topic === 'payout' ||
          ((topic === 'wallet' || topic === 'ledger') && driver),
      );
      let driverAccess = false;
      if (driverFinancial && driver) {
        try {
          await requireDriverWalletAccess(tx, userId);
          driverAccess = true;
        } catch (error) {
          if (
            !(error instanceof AppError) ||
            error.error_code !== 'DRIVER_ACCESS_REQUIRED'
          )
            throw error;
        }
      }
      const asOf = new Date();
      const cards = (
        await Promise.all(
          intent.topics.map(async (topic): Promise<Card[]> => {
            switch (topic) {
              case 'ride':
                return intent.driver && role !== 'DRIVER'
                  ? [
                      card(
                        'ride',
                        'Driver rides',
                        'rides',
                        field(
                          'Status',
                          'Driver rides are unavailable for this account.',
                        ),
                      ),
                    ]
                  : this.rides(
                      tx,
                      userId,
                      driver,
                      intent,
                      intent.rideId ?? rideId,
                    );
              case 'wallet':
              case 'ledger': {
                if ((intent.driver || driver) && !driverAccess) {
                  return [
                    card(
                      topic,
                      'Driver wallet',
                      'profile',
                      field(
                        'Status',
                        'Driver wallet is unavailable for this account.',
                      ),
                    ),
                  ];
                }
                return this.wallet(tx, userId, topic, driver, asOf);
              }
              case 'payout':
                return driverAccess
                  ? this.payout(tx, userId)
                  : [
                      card(
                        topic,
                        'Driver payout',
                        'profile',
                        field(
                          'Status',
                          'Driver payouts are unavailable for this account.',
                        ),
                      ),
                    ];
              default:
                return this.account(
                  tx,
                  topic,
                  userId,
                  ticketId,
                  intent,
                  role === 'DRIVER',
                );
            }
          }),
        )
      ).flat();
      const requiredRole = cards.some(({ destination }) =>
        ['driver_ride', 'driver_rides', 'driver_wallet', 'vehicles'].includes(
          destination,
        ),
      );
      return {
        role,
        payload: {
          version: 1,
          as_of: asOf.toISOString(),
          cards,
          ...(requiredRole ? { required_role: 'DRIVER' } : {}),
        } satisfies AccountAnswer,
      };
    }, 'REPEATABLE READ');
  }

  private async rides(
    tx: SqlClient,
    userId: string,
    driver: boolean,
    intent: AccountIntent,
    rideId: string | null,
  ) {
    const { rows } = await tx.query<
      Values & { id: string; driver_trip: boolean }
    >(sql.ride, [
      userId,
      driver,
      rideId,
      rideId ? 'latest' : intent.rideMode,
      intent.rideList ? 3 : 1,
      intent.driver,
    ]);
    if (!rows.length)
      return [
        card(
          'ride',
          'Ride lookup',
          driver ? 'driver_rides' : 'rides',
          field('Status', 'No matching ride found.'),
        ),
      ];
    const title = intent.rideList
      ? 'Recent ride'
      : intent.followRide || rideId
        ? 'Ride details'
        : intent.rideMode === 'active'
          ? 'Current ride'
          : intent.rideMode === 'completed'
            ? 'Last completed ride'
            : intent.rideMode === 'previous'
              ? 'Previous ride'
              : 'Latest ride';
    return rows.map((row) =>
      card(
        'ride',
        title,
        row.driver_trip ? 'driver_ride' : 'ride',
        [
          ...field('Status', row.status, 'status'),
          ...field('Date', row.ride_at, 'date'),
          ...field('Pickup', row.pickup_address),
          ...field('Drop-off', row.dropoff_address),
          ...money(
            row.final_fare ? 'Fare' : 'Estimated fare',
            row.final_fare ?? row.estimated_fare,
            row.currency ?? 'INR',
          ),
          ...field('Payment', row.payment_status, 'status'),
          ...field('Method', row.payment_method, 'status'),
          ...money('Payment amount', row.payment_amount, row.currency ?? 'INR'),
          ...(row.payment_status === 'CAPTURED' && row.status === 'COMPLETED'
            ? field('Receipt', 'Available in ride details')
            : []),
        ],
        row.id,
      ),
    );
  }

  private async wallet(
    tx: SqlClient,
    userId: string,
    kind: 'wallet' | 'ledger',
    driver: boolean,
    asOf: Date,
  ) {
    const {
      rows: [wallet],
    } = await tx.query<{
      id: string;
      currency: string;
      available_paise: string;
      held_paise: string;
    }>(walletRow, [userId, driver ? 'DRIVER' : 'RIDER']);
    const destination = driver ? 'driver_wallet' : 'wallet';
    if (kind === 'ledger') {
      const rows = wallet
        ? (
            await tx.query<{ entry: Values & { reversed: boolean } }>(
              ledgerEntries,
              [wallet.id, null, null, null, null, 3, 0],
            )
          ).rows
        : [];
      if (!rows.length)
        return [
          card(
            kind,
            'Wallet ledger',
            destination,
            field('Status', 'No wallet transactions found.'),
          ),
        ];
      return rows.map(({ entry }) =>
        card(kind, 'Wallet ledger', destination, [
          ...field('Type', entry.kind, 'status'),
          ...money(
            'Amount',
            entry.external_amount_paise ?? entry.available_delta_paise,
            wallet?.currency ?? 'INR',
            true,
          ),
          ...field('Date', entry.created_at, 'date'),
          ...money(
            'Commission',
            entry.commission_paise,
            wallet?.currency ?? 'INR',
            true,
          ),
          ...field('Status', entry.reversed ? 'Reversed' : null),
        ]),
      );
    }
    const currency = wallet?.currency ?? 'INR';
    if (!driver)
      return [
        card(
          kind,
          'Wallet balance',
          destination,
          money('Available', wallet?.available_paise ?? '0', currency, true),
        ),
      ];
    const [balance, earnings] = wallet
      ? await Promise.all([
          tx
            .query<Values>(driverBalance, [
              wallet.id,
              wallet.available_paise,
              asOf,
            ])
            .then(({ rows }) => rows[0]),
          tx
            .query<Values>(driverEarnings, [wallet.id])
            .then(({ rows }) => rows[0]),
        ])
      : [undefined, undefined];
    return [
      card(kind, 'Driver wallet', destination, [
        ...money(
          'Available for payout',
          balance?.payout_available_paise ?? '0',
          currency,
          true,
        ),
        ...money(
          'Cash already settled',
          balance?.cash_collected_paise ?? '0',
          currency,
          true,
        ),
        ...money(
          'Wallet earnings',
          earnings?.earnings_paise ?? '0',
          currency,
          true,
        ),
      ]),
    ];
  }

  private async payout(tx: SqlClient, userId: string) {
    const [schedule, history, setup] = await Promise.all([
      readPayoutSchedule(tx, payout_schedule_id),
      tx.query<Values>(sql.payout, [userId]),
      tx.query<Values>(sql.payoutMethod, [userId]),
    ]);
    const next = present_payout_schedule(schedule).next_run_at;
    const last = history.rows[0];
    return [
      card('payout', 'Driver payouts', 'driver_wallet', [
        ...field(
          'Payout setup',
          setup.rows[0]?.status ?? 'NOT_SET_UP',
          'status',
        ),
        ...field(
          'Next payout',
          next?.toISOString() ?? 'No payout scheduled',
          next ? 'date' : undefined,
        ),
        ...money(
          'Last paid',
          last?.amount_paise,
          last?.currency ?? 'INR',
          true,
        ),
        ...field('Last paid date', last?.updated_at, 'date'),
      ]),
    ];
  }

  private async account(
    tx: SqlClient,
    topic: Exclude<AccountTopic, 'ride' | 'wallet' | 'ledger' | 'payout'>,
    userId: string,
    ticketId: string,
    intent: AccountIntent,
    driver: boolean,
  ): Promise<Card[]> {
    switch (topic) {
      case 'topup': {
        const {
          rows: [row],
        } = await tx.query<Values>(sql.topUp, [userId, intent.topupStatus]);
        return [
          card(
            topic,
            'Wallet top-up',
            'wallet',
            row
              ? [
                  ...money(
                    'Amount',
                    row.amount_paise,
                    row.currency ?? 'INR',
                    true,
                  ),
                  ...field('Status', row.status, 'status'),
                  ...field('Updated', row.updated_at, 'date'),
                ]
              : field('Status', 'No matching top-up found.'),
          ),
        ];
      }
      case 'profile': {
        const {
          rows: [row],
        } = await tx.query<{
          name: string | null;
          role: string;
          has_email: boolean;
          has_phone: boolean;
          has_avatar: boolean;
        }>(sql.profile, [userId]);
        if (!row) return [];
        return [
          card(topic, 'Your profile', 'profile', [
            ...field('Name', row.name),
            ...field('Role', row.role, 'status'),
            ...field('Email', row.has_email ? 'Added' : 'Missing'),
            ...field('Phone', row.has_phone ? 'Added' : 'Missing'),
            ...field('Photo', row.has_avatar ? 'Added' : 'Missing'),
          ]),
        ];
      }
      case 'vehicles': {
        if (!driver)
          return [
            card(
              topic,
              'Vehicle verification',
              'partner',
              field(
                'Status',
                'Driver vehicle verification is available after partner activation.',
              ),
            ),
          ];
        const { rows } = await tx.query<Values>(sql.vehicles, [userId]);
        return rows.length
          ? rows.map((row) =>
              card(
                topic,
                [row.make, row.model].filter(Boolean).join(' ') || 'Vehicle',
                'vehicles',
                field('Verification', row.status, 'status'),
              ),
            )
          : [
              card(
                topic,
                'Vehicles',
                'vehicles',
                field('Status', 'No vehicles found.'),
              ),
            ];
      }
      case 'partner': {
        const {
          rows: [row],
        } = await tx.query<Values>(sql.partner, [userId]);
        return [
          card(
            topic,
            'Partner Program',
            row?.exit_status && driver ? 'partner_exit' : 'partner',
            [
              ...field('Application', row?.status ?? 'NOT_SUBMITTED', 'status'),
              ...field('Exit request', row?.exit_status, 'status'),
              ...field('Correction', row?.correction),
              ...field('Exit decision', row?.rejection_reason),
            ],
          ),
        ];
      }
      case 'places': {
        const { rows } = await tx.query<Values>(sql.places, [userId]);
        return [
          card(
            topic,
            'Saved places',
            'places',
            rows.length
              ? rows.flatMap((row) =>
                  field(row.label ?? 'Saved place', row.address),
                )
              : field('Status', 'No saved places found.'),
          ),
        ];
      }
      case 'notifications': {
        const { rows } = await tx.query<Values>(sql.notifications, [userId]);
        return rows.length
          ? rows.map((row) =>
              card(topic, row.title ?? 'Notification', 'notifications', [
                ...field('Status', row.read_at ? 'Read' : 'Unread'),
                ...field('Date', row.created_at, 'date'),
              ]),
            )
          : [
              card(
                topic,
                'Notifications',
                'notifications',
                field('Status', 'No notifications found.'),
              ),
            ];
      }
      case 'support': {
        const { rows } = await tx.query<Values>(sql.support, [
          userId,
          ticketId,
        ]);
        return [
          card(
            topic,
            'Your recent support cases',
            'support',
            rows.length
              ? rows.flatMap((row) =>
                  field(
                    row.subject ?? 'Case',
                    row.routing === 'AGENT_QUEUE' && row.status === 'OPEN'
                      ? 'WAITING_FOR_AGENT'
                      : row.status,
                    'status',
                  ),
                )
              : field('Status', 'No support cases found.'),
          ),
        ];
      }
      case 'emergency': {
        const {
          rows: [row],
        } = await tx.query<{ total: number }>(sql.emergency, [userId]);
        return [
          card(
            topic,
            'Emergency contacts',
            'emergency',
            field('Saved contacts', String(row?.total ?? 0)),
          ),
        ];
      }
    }
  }
}
