import { is_pending_poll } from '../features/admin_pending/pending.rules.js';
import {
  Injectable,
  type NestInterceptor,
  type ExecutionContext,
  type CallHandler,
} from '@nestjs/common';
import type { Request, Response } from 'express';
import { concatMap } from 'rxjs';
import {
  AdminAuditService,
  audit_read_after_response,
  should_audit_admin,
} from './admin_audit.service.js';

@Injectable()
export class AdminAuditInterceptor implements NestInterceptor {
  constructor(private readonly audit: AdminAuditService) {}
  async intercept(context: ExecutionContext, next: CallHandler) {
    const request = context.switchToHttp().getRequest<Request>();
    const audited = should_audit_admin(request);
    if (!audited || audit_read_after_response(request)) return next.handle();
    if (
      audited &&
      !is_pending_poll(request.method, request.originalUrl || request.path)
    )
      await this.audit.start(request);
    const response = context.switchToHttp().getResponse<Response>();
    return next.handle().pipe(
      concatMap(async (value) => {
        // Finish before serializing success; finish/close middleware remains a
        // retry path. Never turn a committed mutation into a retryable error just
        // because its request-outcome update failed.
        if (audited)
          await this.audit
            .complete(request, response)
            .catch((error) => this.audit.report_failure(request, error));
        return value;
      }),
    );
  }
}
