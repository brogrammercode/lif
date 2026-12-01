enum StreakPeriod { weekly, monthly, yearly }

class StreakStats {
  final int currentStreak;
  final int totalRides;
  final double totalMetres;

  const StreakStats(this.currentStreak, this.totalRides, this.totalMetres);

  factory StreakStats.fromJson(Map<String, dynamic> json) => StreakStats(
    (json['current_streak'] as num).toInt(),
    (json['total_rides'] as num).toInt(),
    (json['total_metres'] as num).toDouble(),
  );
}

class PromotionalOffer {
  final String id, title, route;
  final bool locationBased;
  final List<String> images;

  const PromotionalOffer(
    this.id,
    this.title,
    this.route,
    this.locationBased,
    this.images,
  );

  factory PromotionalOffer.fromJson(Map<String, dynamic> json) =>
      PromotionalOffer(
        json['id'] as String,
        json['title'] as String,
        json['route'] as String,
        json['isLocationBased'] == true,
        List<String>.from(json['images'] as List),
      );
}

class LeaderboardRow {
  final int rank, streak;
  final String name;
  final bool isMe;
  final String? avatarUrl;

  const LeaderboardRow(
    this.rank,
    this.streak,
    this.name,
    this.isMe, {
    this.avatarUrl,
  });

  factory LeaderboardRow.fromJson(Map<String, dynamic> json) => LeaderboardRow(
    (json['rank'] as num).toInt(),
    (json['streak'] as num).toInt(),
    json['name'] as String,
    json['is_me'] == true,
    avatarUrl: json['avatar_url'] as String?,
  );
}

class Leaderboard {
  final StreakStats stats;
  final bool driver, hasMore;
  final int? myRank, myPeriodStreak;
  final List<LeaderboardRow> rows;

  const Leaderboard(
    this.stats,
    this.driver,
    this.hasMore,
    this.myRank,
    this.myPeriodStreak,
    this.rows,
  );

  factory Leaderboard.fromJson(Map<String, dynamic> json) => Leaderboard(
    StreakStats.fromJson(json),
    json['role'] == 'DRIVER',
    json['has_more'] == true,
    (json['my_rank'] as num?)?.toInt(),
    (json['my_period_streak'] as num?)?.toInt(),
    (json['rows'] as List)
        .map(
          (row) =>
              LeaderboardRow.fromJson(Map<String, dynamic>.from(row as Map)),
        )
        .toList(),
  );
}
