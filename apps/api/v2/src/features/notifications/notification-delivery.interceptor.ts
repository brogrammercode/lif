import {
  Injectable,
  type CallHandler,
  type ExecutionContext,
  type NestInterceptor,
} from '@nestjs/common';
import { waitUntil } from '@vercel/functions';
import type { Request } from 'express';
import { tap } from 'rxjs';
import { config } from '../../core/config.js';
import { NotificationDeliveryService } from './notification-delivery.service.js';

@Injectable()
export class NotificationDeliveryInterceptor implements NestInterceptor {
  constructor(private readonly delivery: NotificationDeliveryService) {}

  intercept(context: ExecutionContext, next: CallHandler) {
    if (!config.FCM_PROJECT_ID) return next.handle();
    const request = context.switchToHttp().getRequest<Request>();
    const matchingRead =
      /\/(rides|trips|driver\/offers|driver\/rides|driver\/operations)(\/|$)/.test(
        request.path,
      );
    if (
      request.method === 'HEAD' ||
      (request.method === 'GET' && !matchingRead)
    )
      return next.handle();
    return next.handle().pipe(
      tap(() => {
        const work = this.delivery.schedule();
        try {
          waitUntil(work);
        } catch {
          // The local server keeps running the task without a Vercel context.
        }
      }),
    );
  }
}
