import { Module } from '@nestjs/common';
import { APP_INTERCEPTOR } from '@nestjs/core';
import { DatabaseModule } from '../../database/database.module.js';
import {
  AdminNotificationDeliveryController,
  NotificationDeliveryController,
} from './notification-delivery.controller.js';
import { NotificationDeliveryInterceptor } from './notification-delivery.interceptor.js';
import { NotificationDeliveryService } from './notification-delivery.service.js';

@Module({
  imports: [DatabaseModule],
  controllers: [
    NotificationDeliveryController,
    AdminNotificationDeliveryController,
  ],
  providers: [
    NotificationDeliveryService,
    { provide: APP_INTERCEPTOR, useClass: NotificationDeliveryInterceptor },
  ],
  exports: [NotificationDeliveryService],
})
export class NotificationDeliveryModule {}
