import assert from 'node:assert/strict';
import { it } from 'node:test';
import {
  chooseRideCoupon,
  offerUpdate,
} from '../features/engagement/dto/engagement.dto.js';

const update = (value: number) =>
  offerUpdate.safeParse({
    revision: 1,
    title: 'Weekend offer',
    enabled: false,
    audienceType: 'ALL',
    selectedUserIds: [],
    blacklistedUserIds: [],
    isLocationBased: false,
    locations: [],
    images: [],
    image_uploads: [],
    route: 'my-rides',
    kind: 'COUPON',
    coupon: {
      code: 'RIDE15',
      role: 'BOTH',
      mode: 'FIXED',
      value,
      expiresAt: '2026-12-31T18:30:00.000Z',
      limit: null,
      accountLimit: null,
    },
  });

it('accepts standard two-decimal coupon values in an offer update', () => {
  for (const value of [0.01, 1.15, 1.81, 99.99, 9999999999.99]) {
    const parsed = update(value);
    assert.equal(parsed.success, true, `expected ${value} to be valid`);
    if (parsed.success) assert.equal(parsed.data.coupon?.code, 'RIDE15');
  }
});

it('rejects coupon values with more than two decimal places', () => {
  assert.equal(update(1.155).success, false);
});

it('accepts a manual code or legacy offer ID, but not both or neither', () => {
  assert.equal(
    chooseRideCoupon.safeParse({ coupon_code: 'ride15' }).success,
    true,
  );
  assert.equal(
    chooseRideCoupon.safeParse({ coupon_id: 'offer-id' }).success,
    true,
  );
  assert.equal(
    chooseRideCoupon.safeParse({ coupon_id: 'offer-id', coupon_code: 'RIDE15' })
      .success,
    false,
  );
  assert.equal(chooseRideCoupon.safeParse({}).success, false);
});
