import { Injectable, type ExecutionContext } from '@nestjs/common';
import type { Request } from 'express';
import { AuthGuard } from '../../common/guards/auth.guard.js';
import { AccessRepository } from '../../database/access.repository.js';

@Injectable()
export class GeocodeSearchGuard extends AuthGuard {
  constructor(access: AccessRepository) {
    super(access);
  }

  override async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<Request>();
    // Preserve submitted external search for existing anonymous callers.
    return request.header('authorization') ? super.canActivate(context) : true;
  }
}
