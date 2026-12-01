import { Injectable } from '@nestjs/common';
import { PostgresService } from '../../database/postgres.service.js';
import { nextEntityId } from '../../database/entity-id.js';
import { requireActiveAdmin } from '../../database/account-locks.js';
import { insertUserLog } from '../../database/user-log.js';
import { AppError } from '../../core/error.js';
import type { FaqDraft, FaqQuery, FaqReview } from './dto/faq.dto.js';
import { faqSql } from './sql/faq.sql.js';

export type FaqArticle = {
  id: string;
  locale: string;
  category: string;
  question: string;
  answer: string;
};

export const normalizeFaqQuestion = (question: string) =>
  question
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ')
    .trim();

const faqStopWords = new Set([
  'the',
  'and',
  'how',
  'what',
  'when',
  'where',
  'can',
  'will',
  'does',
  'could',
  'would',
  'please',
  'you',
  'your',
  'about',
  'for',
  'from',
  'with',
  'that',
  'this',
  'have',
  'kya',
  'kaise',
  'mera',
  'meri',
  'hain',
  'hai',
  'karna',
  'karun',
  'mujhe',
  'mein',
  'batao',
]);

// Shared publication and provider guard for common private identifiers.
const privateFaqPattern =
  /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|(?:\+\d{1,3}[ -]?)?(?:\d[ -]?){9,}\d|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|\b(?:ride|trip|payment|ticket|order)\s*(?:id|reference|#)\s*[:#]?\s*[a-z]*\d{3,}/i;
export function containsPrivateFaqText(text: string): boolean {
  return privateFaqPattern.test(text);
}
export function redactSupportText(text: string): string {
  return text
    .replace(new RegExp(privateFaqPattern.source, 'gi'), '[redacted]')
    .replace(/\b\d{4,}\b/g, '[redacted]');
}

function normalizedDraft(input: FaqDraft) {
  const question = normalizeFaqQuestion(input.question);
  if (
    question.length < 5 ||
    containsPrivateFaqText(
      [input.category, input.question, input.answer].join('\n'),
    )
  )
    throw new AppError(
      422,
      'FAQ_PRIVATE_DETAILS',
      'Use a general question and remove private references before saving.',
    );
  return question;
}

@Injectable()
export class FaqRepository {
  constructor(private readonly db: PostgresService) {}

  async list(query: FaqQuery, admin = false, userId?: string) {
    const { rows } = await this.db.query<FaqArticle>(
      admin ? faqSql.admin : faqSql.published,
      [
        query.locale,
        query.q,
        (query.page - 1) * 25,
        ...(!admin ? [userId ?? null] : []),
      ],
    );
    return rows;
  }

  async exact(locale: string, question: string, role: string) {
    return (
      await this.db.query<FaqArticle>(faqSql.exact, [
        locale,
        normalizeFaqQuestion(question),
        role,
      ])
    ).rows[0];
  }

  async relevant(locale: string, query: string, role: string) {
    const terms = [...new Set(normalizeFaqQuestion(query).split(' '))]
      .filter((word) => word.length > 2 && !faqStopWords.has(word))
      .slice(0, 12);
    if (!terms.length) return [];
    return (
      await this.db.query<FaqArticle>(faqSql.relevant, [
        locale,
        terms.join(' OR '),
        role,
      ])
    ).rows;
  }

  async draft(actor: string, input: FaqDraft) {
    const question = normalizedDraft(input);
    return this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      if (
        input.source_message_id &&
        !(await tx.query(faqSql.source, [input.source_message_id])).rowCount
      )
        throw new AppError(
          404,
          'FAQ_SOURCE_NOT_FOUND',
          'This reply is unavailable for FAQ review.',
        );
      const {
        rows: [article],
      } = await tx.query<FaqArticle>(faqSql.create, [
        await nextEntityId(tx),
        input.locale,
        input.category,
        input.question,
        question,
        input.answer,
        input.source_message_id ?? null,
        actor,
      ]);
      if (!article)
        throw new AppError(
          409,
          'FAQ_DUPLICATE',
          'An FAQ for this question or reply already exists.',
        );
      await insertUserLog(tx, {
        actor_id: actor,
        entity_type: 'SupportArticle',
        entity_id: article.id,
        action: 'CREATE_SUPPORT_FAQ_DRAFT',
      });
      return article;
    });
  }

  async review(actor: string, id: string, input: FaqReview) {
    const archive = input.action === 'ARCHIVE';
    const question = archive ? null : normalizedDraft(input);
    try {
      return await this.db.transaction(async (tx) => {
        await requireActiveAdmin(tx, actor);
        const {
          rows: [article],
        } = archive
          ? await tx.query<FaqArticle>(faqSql.archive, [
              id,
              input.revision,
              actor,
            ])
          : await tx.query<FaqArticle>(faqSql.edit, [
              id,
              input.revision,
              input.locale,
              input.category,
              input.question,
              question,
              input.answer,
              input.action,
              actor,
            ]);
        if (!article)
          throw new AppError(
            409,
            'FAQ_CHANGED',
            'Reload the FAQ before editing it.',
          );
        await insertUserLog(tx, {
          actor_id: actor,
          entity_type: 'SupportArticle',
          entity_id: id,
          action: input.action + '_SUPPORT_FAQ',
        });
        return article;
      });
    } catch (error) {
      if (error instanceof AppError && error.error_code === 'RECORD_EXISTS')
        throw new AppError(
          409,
          'FAQ_DUPLICATE',
          'An FAQ for this question already exists.',
        );
      throw error;
    }
  }
}
