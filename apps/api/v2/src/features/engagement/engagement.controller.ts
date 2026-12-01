import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Post,
  Query,
  UseGuards,
} from '@nestjs/common';
import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { opaqueIdSchema } from '../../common/dto/opaque-id.dto.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { AdminGuard, AuthGuard } from '../../core/guards.js';
import { success } from '../../core/response.js';
import { EngagementService } from './engagement.service.js';
import { PromotionalOfferService } from './promotional-offer.service.js';
import { RideCouponRepository } from './ride-coupon.repository.js';
import {
  homeQuery,
  adminLeaderboardQuery,
  type AdminLeaderboardQuery,
  leaderboardQuery,
  offerCreate,
  offerImage,
  offerUpdate,
  offerListQuery,
  chooseRideCoupon,
  type OfferList,
  type HomeQuery,
  type LeaderboardQuery,
  type OfferWrite,
  type OfferWriteUpdate,
  type OfferImage,
} from './dto/engagement.dto.js';

@Controller('engagement')
@UseGuards(AuthGuard)
export class EngagementController {
  constructor(private readonly engagement: EngagementService) {}

  @Get('home')
  async home(
    @CurrentUserId() user: string,
    @Query(new ZodValidationPipe(homeQuery)) query: HomeQuery,
  ) {
    return success(
      await this.engagement.home(user, query),
      'Home engagement loaded',
    );
  }

  @Get('leaderboard')
  async leaderboard(
    @CurrentUserId() user: string,
    @Query(new ZodValidationPipe(leaderboardQuery)) query: LeaderboardQuery,
  ) {
    return success(
      await this.engagement.standings(user, query),
      'Leaderboard loaded',
    );
  }
}

@Controller('admin/leaderboard')
@UseGuards(AuthGuard, AdminGuard)
export class AdminLeaderboardController {
  constructor(private readonly engagement: EngagementService) {}

  @Get()
  async list(
    @Query(new ZodValidationPipe(adminLeaderboardQuery))
    query: AdminLeaderboardQuery,
  ) {
    return success(
      await this.engagement.adminStandings(query),
      'Leaderboard loaded',
    );
  }
}

@Controller('rides/:id')
@UseGuards(AuthGuard)
export class RideCouponController {
  constructor(private readonly coupons: RideCouponRepository) {}

  @Get('coupons')
  async list(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
  ) {
    return success(
      await this.coupons.checkout(user, id),
      'Ride coupons loaded',
    );
  }

  @Patch('coupon')
  async choose(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(chooseRideCoupon))
    body: { coupon_id?: string | null; coupon_code?: string },
  ) {
    return success(
      await this.coupons.choose(
        user,
        id,
        body.coupon_id ?? null,
        body.coupon_code?.toUpperCase() ?? null,
      ),
      'Ride coupon updated',
    );
  }
}

@Controller('admin/promotional-offers')
@UseGuards(AuthGuard, AdminGuard)
export class AdminPromotionalOfferController {
  constructor(private readonly offers: PromotionalOfferService) {}

  @Get()
  async list(@Query(new ZodValidationPipe(offerListQuery)) query: OfferList) {
    return success(await this.offers.list(query), 'Offers loaded');
  }

  @Get(':id/accounts')
  async accounts(
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
  ) {
    return success(await this.offers.accounts(id), 'Audience accounts loaded');
  }

  @Post()
  async create(
    @CurrentUserId() actor: string,
    @Body(new ZodValidationPipe(offerCreate)) input: OfferWrite,
  ) {
    return success(await this.offers.save(actor, input), 'Offer created');
  }

  @Patch(':id')
  async update(
    @CurrentUserId() actor: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(offerUpdate)) input: OfferWriteUpdate,
  ) {
    return success(await this.offers.save(actor, input, id), 'Offer updated');
  }

  @Post(':id/images')
  async upload(
    @CurrentUserId() actor: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(offerImage)) input: OfferImage,
  ) {
    return success(
      await this.offers.upload(actor, id, input),
      'Banner image added',
    );
  }
}
