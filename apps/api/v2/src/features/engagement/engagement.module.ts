import { NotificationDeliveryModule } from '../notifications/notification-delivery.module.js';
import { Module } from '@nestjs/common';
import { DatabaseModule } from '../../database/database.module.js';
import {
  AdminPromotionalOfferController,
  AdminLeaderboardController,
  EngagementController,
  RideCouponController,
} from './engagement.controller.js';
import { EngagementRepository } from './engagement.repository.js';
import { EngagementService } from './engagement.service.js';
import { PromotionalOfferRepository } from './promotional-offer.repository.js';
import { PromotionalOfferService } from './promotional-offer.service.js';
import { RideCouponRepository } from './ride-coupon.repository.js';

@Module({
  imports: [DatabaseModule, NotificationDeliveryModule],
  controllers: [
    EngagementController,
    AdminLeaderboardController,
    AdminPromotionalOfferController,
    RideCouponController,
  ],
  providers: [
    EngagementRepository,
    PromotionalOfferRepository,
    PromotionalOfferService,
    EngagementService,
    RideCouponRepository,
  ],
  exports: [EngagementService],
})
export class EngagementModule {}
