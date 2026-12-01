import { Injectable } from '@nestjs/common';
import { AppError } from '../../core/error.js';
import { requireActiveAdmin } from '../../database/account-locks.js';
import { nextEntityId } from '../../database/entity-id.js';
import {
  PostgresService,
  type SqlClient,
} from '../../database/postgres.service.js';
import { insertUserLog } from '../../database/user-log.js';
import type { OfferInput, OfferUpdate } from './dto/engagement.dto.js';
import { promotionalOfferSql as sql } from './sql/promotional-offer.sql.js';

type Offer = OfferInput & {
  id: string;
  revision: number;
  created_at: Date;
  updated_at: Date;
};
const pageSize = 25;

@Injectable()
export class PromotionalOfferRepository {
  constructor(private readonly db: PostgresService) {}

  async list(page: number, kind: OfferInput['kind'] = 'BANNER') {
    const {
      rows: [result],
    } = await this.db.query<{ rows: Offer[]; total: number }>(sql.list, [
      pageSize,
      (page - 1) * pageSize,
      kind,
    ]);
    return { ...result!, page, page_size: pageSize };
  }

  async accounts(id: string) {
    return (await this.db.query(sql.accounts, [id])).rows;
  }

  private async readForUpdate(tx: SqlClient, id: string, revision: number) {
    const {
      rows: [current],
    } = await tx.query<Offer>(sql.lock, [id]);
    if (!current)
      throw new AppError(404, 'OFFER_NOT_FOUND', 'The offer no longer exists.');
    if (current.revision !== revision)
      throw new AppError(
        409,
        'OFFER_CHANGED',
        'Reload the offer before editing it.',
      );
    return current;
  }

  async save(actor: string, input: OfferInput | OfferUpdate, offerId?: string) {
    return this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      const id = offerId ?? (await nextEntityId(tx));
      const before =
        offerId && 'revision' in input
          ? await this.readForUpdate(tx, id, input.revision)
          : null;
      const targetIds = [
        ...new Set([...input.selectedUserIds, ...input.blacklistedUserIds]),
      ];
      if (before && before.kind !== input.kind)
        throw new AppError(
          409,
          'OFFER_KIND_MISMATCH',
          'This campaign cannot be moved between banners and coupons.',
        );
      if (targetIds.length) {
        const { rowCount } = await tx.query(sql.audience, [targetIds]);
        if (rowCount !== targetIds.length)
          throw new AppError(
            422,
            'OFFER_ACCOUNTS_UNKNOWN',
            'One or more audience account IDs do not exist.',
          );
      }
      const values = [
        id,
        input.title,
        input.enabled,
        input.audienceType,
        input.selectedUserIds,
        input.blacklistedUserIds,
        input.isLocationBased,
        JSON.stringify(input.locations),
        input.images,
        input.route,
        input.kind,
        input.coupon?.role ?? null,
        input.coupon?.code ?? null,
        input.coupon?.mode ?? null,
        input.coupon?.value ?? null,
        input.coupon?.expiresAt ?? null,
        input.coupon?.limit ?? null,
        input.coupon?.accountLimit ?? null,
      ];
      const {
        rows: [offer],
      } = await tx.query<Offer>(before ? sql.update : sql.insert, values);
      await insertUserLog(tx, {
        actor_id: actor,
        entity_id: id,
        entity_type: 'PromotionalOffer',
        action: before
          ? 'UPDATE_PROMOTIONAL_OFFER'
          : 'CREATE_PROMOTIONAL_OFFER',
        before_data: before,
        after_data: offer,
      });
      return offer!;
    });
  }

  async appendImage(actor: string, id: string, revision: number, url: string) {
    return this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      const before = await this.readForUpdate(tx, id, revision);
      if (before.images.length >= 8)
        throw new AppError(
          422,
          'OFFER_IMAGE_LIMIT',
          'An offer can have up to eight images.',
        );
      const {
        rows: [offer],
      } = await tx.query<Offer>(sql.appendImage, [id, url]);
      await insertUserLog(tx, {
        actor_id: actor,
        entity_id: id,
        entity_type: 'PromotionalOffer',
        action: 'ADD_PROMOTIONAL_OFFER_IMAGE',
        before_data: before,
        after_data: offer,
      });
      return offer!;
    });
  }
}
