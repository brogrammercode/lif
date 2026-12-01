import { Injectable } from '@nestjs/common';
import { AppError } from '../../core/error.js';
import { PostgresService } from '../../database/postgres.service.js';
import type {
  AdminLeaderboardQuery,
  HomeQuery,
  LeaderboardQuery,
} from './dto/engagement.dto.js';
import { homeEngagement } from './sql/engagement.sql.js';
import {
  leaderboardSql,
  adminLeaderboardSql,
  lastLeaderboardPublication,
  removeLeaderboardWindows,
  refreshLeaderboardSql,
} from './sql/leaderboard.sql.js';

const pageSize = 25;
type Streak = {
  total_rides: number;
  total_metres: number;
  current_streak: number;
};
type Home = Streak & {
  offers: {
    id: string;
    title: string;
    route: string;
    images: string[];
    isLocationBased: boolean;
  }[];
};
type Board = Streak & {
  role: 'RIDER' | 'DRIVER';
  my_rank: number | null;
  my_period_streak: number | null;
  rows: {
    rank: number;
    streak: number;
    name: string;
    is_me: boolean;
    avatar_url: string | null;
  }[];
};

const engagementAccessRequired = () =>
  new AppError(
    403,
    'ENGAGEMENT_ACCESS_REQUIRED',
    'Sign in with a rider or driver account.',
  );

@Injectable()
export class EngagementRepository {
  constructor(private readonly db: PostgresService) {}

  async home(id: string, query: HomeQuery) {
    const {
      rows: [home],
    } = await this.db.query<Home>(homeEngagement, [
      id,
      query.latitude ?? null,
      query.longitude ?? null,
    ]);
    if (!home) throw engagementAccessRequired();
    return home;
  }

  async standings(id: string, role: string, query: LeaderboardQuery) {
    if (role !== 'RIDER' && role !== 'DRIVER') throw engagementAccessRequired();
    const {
      rows: [board],
    } = await this.db.query<Board>(leaderboardSql, [
      id,
      query.period,
      pageSize + 1,
      (query.page - 1) * pageSize,
      role,
    ]);
    const result = board!;
    return {
      ...result,
      period: query.period,
      has_more: result.rows.length > pageSize && query.page < 1000,
      rows: result.rows.slice(0, pageSize),
    };
  }

  async adminStandings(query: AdminLeaderboardQuery) {
    const {
      rows: [board],
    } = await this.db.query<{
      period_start: string | null;
      refreshed_at: Date | null;
      periods: string[];
      rows: (Omit<Board['rows'][number], 'is_me'> & { user_id: string })[];
    }>(adminLeaderboardSql, [
      query.role,
      query.period,
      query.period_start ?? null,
      pageSize + 1,
      (query.page - 1) * pageSize,
    ]);
    return {
      ...board!,
      has_more: board!.rows.length > pageSize && query.page < 1000,
      rows: board!.rows.slice(0, pageSize),
    };
  }

  refreshLeaderboard() {
    return this.db.transaction(async (tx) => {
      const {
        rows: [lock],
      } = await tx.query<{ acquired: boolean }>(
        'SELECT pg_try_advisory_xact_lock(720085) AS acquired',
      );
      if (!lock?.acquired) return;
      const {
        rows: [last],
      } = await tx.query<{ day: string }>(lastLeaderboardPublication);
      const args = [last?.day ?? null];
      await tx.query(removeLeaderboardWindows, args);
      await tx.query(refreshLeaderboardSql, args);
    });
  }
}
