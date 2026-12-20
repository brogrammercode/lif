import {
  Body,
  Controller,
  Get,
  HttpCode,
  Patch,
  Post,
  UseGuards,
} from '@nestjs/common';
import { z } from 'zod';
import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { AdminGuard, AuthGuard } from '../../core/guards.js';
import { success } from '../../core/response.js';
import { NotificationDeliveryService } from './notification-delivery.service.js';

const registration = z.object({
  token: z
    .string()
    .min(20)
    .max(4096)
    .regex(/^[A-Za-z0-9_:\-]+$/),
  platform: z.enum(['android', 'ios']),
  enabled: z.boolean(),
});

const preferences = z.object({
  promotions: z.boolean(),
  quiet_hours: z.boolean(),
});

@Controller('me/notifications')
@UseGuards(AuthGuard)
export class NotificationDeliveryController {
  constructor(private readonly delivery: NotificationDeliveryService) {}

  @Get('preferences')
  async get_preferences(@CurrentUserId() userId: string) {
    return success(
      await this.delivery.preferences(userId),
      'Notification preferences loaded',
    );
  }

  @Patch('preferences')
  async update_preferences(
    @CurrentUserId() userId: string,
    @Body(new ZodValidationPipe(preferences))
    input: z.infer<typeof preferences>,
  ) {
    return success(
      await this.delivery.savePreferences(userId, input),
      'Notification preferences saved',
    );
  }

  @Post('device')
  @HttpCode(200)
  async register_device(
    @CurrentUserId() userId: string,
    @Body(new ZodValidationPipe(registration))
    input: z.infer<typeof registration>,
  ) {
    await this.delivery.updateDevice(userId, input);
    return success({ enabled: input.enabled }, 'Notification device updated');
  }
}

@Controller('admin/notifications')
@UseGuards(AuthGuard, AdminGuard)
export class AdminNotificationDeliveryController {
  constructor(private readonly delivery: NotificationDeliveryService) {}

  @Get('metrics')
  async metrics() {
    return success(
      await this.delivery.metrics(),
      'Notification delivery metrics loaded',
    );
  }
}
