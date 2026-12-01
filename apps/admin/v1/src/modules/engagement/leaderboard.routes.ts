export const leaderboardPeriods = ["weekly", "monthly", "yearly"] as const;
export type LeaderboardPeriod = (typeof leaderboardPeriods)[number];
