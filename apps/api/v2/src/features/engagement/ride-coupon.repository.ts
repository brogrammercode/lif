import { Injectable } from '@nestjs/common';
import { AppError } from '../../core/error.js';
import {
  PostgresService,
  type SqlClient,
} from '../../database/postgres.service.js';
import { insertUserLog } from '../../database/user-log.js';
import { writeRideAccess } from '../driver_operations/sql/trip-access.sql.js';
import { rideCouponSql as sql } from './sql/ride-coupon.sql.js';

type Coupon = {
  id: string;
  title: string;
  images: string[];
  discount_amount: string;
  payable_amount: string;
};
type Checkout = {
  original_amount: string | null;
  payable_amount: string | null;
  editable: boolean;
  applied: Coupon | null;
  offers: Coupon[];
};

@Injectable()
export class RideCouponRepository {
  constructor(private readonly db: PostgresService) {}

  async checkout(user: string, rideId: string, db: SqlClient = this.db) {
    const {
      rows: [result],
    } = await db.query<Checkout>(sql.context, [rideId, user]);
    if (!result)
      throw new AppError(404, 'RIDE_NOT_FOUND', 'This ride is unavailable.');
    return result;
  }

  choose(user: string, rideId: string, couponId: string | null) {
    return writeRideAccess(this.db, rideId, user, async (tx) => {
      const current = await this.checkout(user, rideId, tx);
      if ((current.applied?.id ?? null) === couponId) return current;
      if (!current.editable)
        throw new AppError(
          409,
          'RIDE_COUPON_LOCKED',
          'The coupon cannot change after payment starts.',
        );
      if (couponId) {
        await tx.query(sql.lock, [couponId]);
        const {
          rows: [coupon],
        } = await tx.query<Omit<Coupon, 'id' | 'images'>>(sql.candidate, [
          rideId,
          user,
          couponId,
        ]);
        if (!coupon)
          throw new AppError(
            409,
            'RIDE_COUPON_UNAVAILABLE',
            'This coupon has expired or is unavailable for this ride.',
          );
        await tx.query(sql.apply, [
          rideId,
          couponId,
          user,
          coupon.title,
          coupon.discount_amount,
          coupon.payable_amount,
        ]);
        await tx.query(sql.refreshAmount, [rideId, coupon.payable_amount]);
      } else {
        await tx.query(sql.remove, [rideId]);
        await tx.query(sql.refreshAmount, [rideId, current.original_amount]);
      }
      await insertUserLog(tx, {
        actor_id: user,
        entity_type: 'Ride',
        entity_id: rideId,
        action: 'CHANGE_RIDE_COUPON',
        before_data: current.applied ? { coupon_id: current.applied.id } : null,
        after_data: { coupon_id: couponId },
      });
      return this.checkout(user, rideId, tx);
    });
  }
}
