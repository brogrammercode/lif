import {
  Body,
  Controller,
  Get,
  HttpCode,
  Param,
  Patch,
  Post,
  Query,
  UseGuards,
} from '@nestjs/common';
import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { opaqueIdSchema } from '../../common/dto/opaque-id.dto.js';
import { AdminGuard, AuthGuard } from '../../core/guards.js';
import { success } from '../../core/response.js';
import { FaqRepository } from './faq.repository.js';
import {
  faqDraft,
  faqQuery,
  faqReview,
  type FaqDraft,
  type FaqQuery,
  type FaqReview,
} from './dto/faq.dto.js';

@Controller('support/faqs')
@UseGuards(AuthGuard)
export class SupportFaqController {
  constructor(private readonly repository: FaqRepository) {}
  @Get()
  async list(
    @Query(new ZodValidationPipe(faqQuery)) query: FaqQuery,
    @CurrentUserId() actor: string,
  ) {
    return success(
      await this.repository.list(query, false, actor),
      'FAQs loaded',
    );
  }
}

@Controller('admin/support/faqs')
@UseGuards(AuthGuard, AdminGuard)
export class AdminSupportFaqController {
  constructor(private readonly repository: FaqRepository) {}
  @Get()
  async list(@Query(new ZodValidationPipe(faqQuery)) query: FaqQuery) {
    return success(await this.repository.list(query, true), 'FAQs loaded');
  }
  @Post()
  @HttpCode(201)
  async draft(
    @CurrentUserId() actor: string,
    @Body(new ZodValidationPipe(faqDraft)) input: FaqDraft,
  ) {
    return success(
      await this.repository.draft(actor, input),
      'FAQ draft created',
    );
  }
  @Patch(':id')
  async review(
    @CurrentUserId() actor: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(faqReview)) input: FaqReview,
  ) {
    return success(
      await this.repository.review(actor, id, input),
      'FAQ updated',
    );
  }
}
