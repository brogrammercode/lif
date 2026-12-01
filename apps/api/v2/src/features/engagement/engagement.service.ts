import { Injectable } from '@nestjs/common';
import type {
  AdminLeaderboardQuery,
  HomeQuery,
  LeaderboardQuery,
} from './dto/engagement.dto.js';
import { EngagementRepository } from './engagement.repository.js';

@Injectable()
export class EngagementService {
  constructor(private readonly repository: EngagementRepository) {}

  home(user: string, query: HomeQuery) {
    return this.repository.home(user, query);
  }

  standings(user: string, role: string, query: LeaderboardQuery) {
    return this.repository.standings(user, role, query);
  }

  adminStandings(query: AdminLeaderboardQuery) {
    return this.repository.adminStandings(query);
  }

  refreshLeaderboard() {
    return this.repository.refreshLeaderboard();
  }
}
