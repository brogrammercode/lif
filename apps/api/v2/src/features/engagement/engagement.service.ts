import { waitUntil } from '@vercel/functions';
import { NotificationDeliveryService } from '../notifications/notification-delivery.service.js';
import { Injectable } from '@nestjs/common';
import type {
  AdminLeaderboardQuery,
  HomeQuery,
  LeaderboardQuery,
} from './dto/engagement.dto.js';
import { EngagementRepository } from './engagement.repository.js';

@Injectable()
export class EngagementService {
  constructor(
    private readonly repository: EngagementRepository,
    private readonly notifications: NotificationDeliveryService,
  ) {}

  async home(user: string, query: HomeQuery) {
    const home = await this.repository.home(user, query);
    if (home.offers.length) {
      const work = this.notifications
        .queueEligibleCampaign(user, query.latitude, query.longitude)
        .catch(() => undefined);
      try {
        waitUntil(work);
      } catch {
        // The local server retains the task without a Vercel request context.
      }
    }
    return home;
  }

  standings(user: string, query: LeaderboardQuery) {
    return this.repository.standings(user, query);
  }

  adminStandings(query: AdminLeaderboardQuery) {
    return this.repository.adminStandings(query);
  }

  refreshLeaderboard() {
    return this.repository.refreshLeaderboard();
  }
}
