import 'dart:async';

import 'package:flutter/material.dart';
import 'package:user/components/ui/app_page.dart';
import 'package:user/components/ui/app_skeleton.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/engagement/controllers/engagement_controller.dart';
import 'package:user/features/engagement/models/engagement.dart';
import 'package:user/features/engagement/repositories/engagement_repository.dart';
import 'package:user/features/engagement/widgets/leaderboard_podium.dart';

const _pageInset = 20.0;

class LeaderboardPage extends StatefulWidget {
  final EngagementRepository? repository;
  const LeaderboardPage({super.key, this.repository});

  @override
  State<LeaderboardPage> createState() => _LeaderboardPageState();
}

class _LeaderboardPageState extends State<LeaderboardPage> {
  late final _controller = LeaderboardController(
    widget.repository ??
        EngagementRepository(client: DataSourceScope.read(context)?.client),
  );

  @override
  void initState() {
    super.initState();
    _controller.load();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _controller,
    builder: (context, _) {
      final board = _controller.board;
      final error = _controller.error;
      final period = _controller.period;
      final rows = _controller.rows;
      return SolidPage(
        title: board == null
            ? 'Leaderboard'
            : board.driver
            ? 'Driver leaderboard'
            : 'Rider leaderboard',
        action: IconButton(
          tooltip: 'My streak stats',
          icon: const Icon(Icons.insights_outlined),
          onPressed: board == null ? null : () => _showStats(board),
        ),
        child: RefreshIndicator(
          onRefresh: _controller.load,
          child: CustomScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            slivers: [
              const SliverToBoxAdapter(child: SizedBox(height: 8)),
              SliverPadding(
                padding: const EdgeInsets.symmetric(horizontal: _pageInset),
                sliver: SliverToBoxAdapter(
                  child: _PeriodBar(
                    period: period,
                    onSelected: (next) {
                      if (next != period) _controller.load(filter: next);
                    },
                  ),
                ),
              ),
              const SliverToBoxAdapter(child: SizedBox(height: 18)),
              SliverToBoxAdapter(child: _PeriodCountdown(period)),
              const SliverToBoxAdapter(child: SizedBox(height: 27)),
              if (rows.isNotEmpty)
                SliverPadding(
                  padding: const EdgeInsets.symmetric(horizontal: _pageInset),
                  sliver: SliverToBoxAdapter(
                    child: LeaderboardPodium(rows.take(3).toList()),
                  ),
                ),
              SliverPadding(
                padding: const EdgeInsets.symmetric(horizontal: _pageInset),
                sliver: DecoratedSliver(
                  decoration: const BoxDecoration(
                    color: Colors.white,
                    border: Border.fromBorderSide(
                      BorderSide(color: RideTokens.line),
                    ),
                    borderRadius: BorderRadius.all(Radius.circular(22)),
                  ),
                  sliver: SliverPadding(
                    padding: const EdgeInsets.all(12),
                    sliver: SliverMainAxisGroup(
                      slivers: [
                        if (board == null && _controller.loading)
                          SliverToBoxAdapter(
                            child: AppSkeleton(
                              label: 'Loading leaderboard',
                              child: Column(
                                children: [
                                  for (var index = 0; index < 5; index++)
                                    const _RankingRowSkeleton(),
                                ],
                              ),
                            ),
                          ),
                        if (error != null)
                          SliverToBoxAdapter(
                            child: AppLoadError(
                              message: ApiResult.errorMessage(error),
                              onRetry: () =>
                                  _controller.load(more: _controller.retryMore),
                            ),
                          ),
                        if (board != null && rows.isEmpty)
                          const SliverToBoxAdapter(
                            child: Padding(
                              padding: EdgeInsets.symmetric(vertical: 22),
                              child: Text(
                                'No completed rides this period',
                                textAlign: TextAlign.center,
                                style: TextStyle(color: leaderboardMuted),
                              ),
                            ),
                          ),
                        SliverList.builder(
                          itemCount: rows.length,
                          itemBuilder: (_, index) => _RankingRow(rows[index]),
                        ),
                        if (board?.hasMore == true)
                          SliverToBoxAdapter(
                            child: TextButton(
                              onPressed: _controller.loading
                                  ? null
                                  : () => _controller.load(more: true),
                              child: Text(
                                _controller.loading ? 'Loading…' : 'Load more',
                                style: const TextStyle(color: RideTokens.ink),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
              ),
              const SliverToBoxAdapter(child: SizedBox(height: 20)),
            ],
          ),
        ),
      );
    },
  );

  void _showStats(Leaderboard board) => showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (_) => SolidSheet(
      child: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'My streak stats',
                style: TextStyle(fontSize: 17, fontWeight: FontWeight.w500),
              ),
              const SizedBox(height: 10),
              _stat(
                'Current streak',
                leaderboardDays(board.stats.currentStreak),
              ),
              _stat(
                'Total distance',
                '${(board.stats.totalMetres / 1000).toStringAsFixed(1)} km',
              ),
              _stat('Completed rides', '${board.stats.totalRides}'),
              _stat(
                'Your rank',
                board.myRank == null ? 'Unranked' : '#${board.myRank}',
              ),
              _stat(
                'Best this period',
                leaderboardDays(board.myPeriodStreak ?? 0),
              ),
            ],
          ),
        ),
      ),
    ),
  );

  Widget _stat(String label, String value) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 7),
    child: Row(
      children: [
        Expanded(child: Text(label)),
        const SizedBox(width: 8),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: const TextStyle(fontWeight: FontWeight.w500),
          ),
        ),
      ],
    ),
  );
}

class _PeriodBar extends StatelessWidget {
  final StreakPeriod period;
  final ValueChanged<StreakPeriod> onSelected;
  const _PeriodBar({required this.period, required this.onSelected});

  @override
  Widget build(BuildContext context) => Container(
    decoration: BoxDecoration(
      border: Border.all(color: RideTokens.line),
      borderRadius: BorderRadius.circular(9),
    ),
    padding: const EdgeInsets.all(3),
    child: Row(
      children: [
        for (final choice in StreakPeriod.values)
          Expanded(
            child: Semantics(
              selected: period == choice,
              child: TextButton(
                onPressed: () => onSelected(choice),
                style: TextButton.styleFrom(
                  minimumSize: const Size(0, 38),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 4,
                    vertical: 7,
                  ),
                  backgroundColor: period == choice
                      ? Colors.black
                      : Colors.transparent,
                  foregroundColor: period == choice
                      ? Colors.white
                      : RideTokens.ink,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(6),
                  ),
                ),
                child: Text(switch (choice) {
                  StreakPeriod.weekly => 'Weekly',
                  StreakPeriod.monthly => 'Monthly',
                  StreakPeriod.yearly => 'Yearly',
                }, textAlign: TextAlign.center),
              ),
            ),
          ),
      ],
    ),
  );
}

class _PeriodCountdown extends StatefulWidget {
  final StreakPeriod period;
  const _PeriodCountdown(this.period);

  @override
  State<_PeriodCountdown> createState() => _PeriodCountdownState();
}

class _PeriodCountdownState extends State<_PeriodCountdown> {
  Timer? _ticker;

  @override
  void initState() {
    super.initState();
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (ModalRoute.isCurrentOf(context) != false) setState(() {});
    });
  }

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    const ist = Duration(hours: 5, minutes: 30);
    final now = DateTime.now().toUtc();
    final shifted = now.add(ist);
    final boundary = switch (widget.period) {
      StreakPeriod.weekly => DateTime.utc(
        shifted.year,
        shifted.month,
        shifted.day + (shifted.hour < 5 ? 0 : 1),
        5,
      ),
      StreakPeriod.monthly => DateTime.utc(shifted.year, shifted.month + 1),
      StreakPeriod.yearly => DateTime.utc(shifted.year + 1),
    };
    final remaining = boundary.subtract(ist).difference(now);
    String padded(int value) => value.toString().padLeft(2, '0');
    return Column(
      children: [
        Text(
          widget.period == StreakPeriod.weekly ? 'Updates in' : 'Ends in',
          style: const TextStyle(color: leaderboardMuted, fontSize: 14),
        ),
        const SizedBox(height: 4),
        Text(
          '${remaining.inDays}D ${padded(remaining.inHours % 24)}H ${padded(remaining.inMinutes % 60)}M ${padded(remaining.inSeconds % 60)}S',
          textAlign: TextAlign.center,
          style: const TextStyle(
            color: RideTokens.ink,
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }
}

class _RankingTile extends StatelessWidget {
  final Widget child;
  const _RankingTile({required this.child});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: SolidSurface(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: child,
    ),
  );
}

class _RankingRow extends StatelessWidget {
  final LeaderboardRow row;
  const _RankingRow(this.row);

  @override
  Widget build(BuildContext context) => _RankingTile(
    child: Row(
      children: [
        SizedBox(
          width: 64,
          height: 48,
          child: Stack(
            alignment: Alignment.centerRight,
            children: [
              LeaderboardAvatar(row, size: 46),
              Positioned(left: 0, child: LeaderboardRank(row.rank)),
            ],
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                row.name,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  color: RideTokens.ink,
                  fontSize: 15,
                  fontWeight: FontWeight.w500,
                ),
              ),
              const SizedBox(height: 3),
              Row(
                children: [
                  const Icon(
                    Icons.local_fire_department_rounded,
                    color: RideTokens.accent,
                    size: 16,
                  ),
                  const SizedBox(width: 4),
                  Flexible(
                    child: Text(
                      leaderboardDays(row.streak),
                      style: const TextStyle(
                        color: leaderboardMuted,
                        fontSize: 13,
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}

class _RankingRowSkeleton extends StatelessWidget {
  const _RankingRowSkeleton();

  @override
  Widget build(BuildContext context) => _RankingTile(
    child: Row(
      children: [
        SizedBox(
          width: 64,
          height: 48,
          child: Stack(
            alignment: Alignment.centerRight,
            children: [
              const SkeletonBox(width: 46, height: 46, circle: true),
              Positioned(
                left: 0,
                child: Container(
                  decoration: BoxDecoration(
                    color: Colors.white,
                    shape: BoxShape.circle,
                    border: Border.all(color: Colors.white, width: 2),
                  ),
                  child: const SkeletonBox(width: 24, height: 24, circle: true),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 12),
        const Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              SkeletonBox(width: 132, height: 15),
              SizedBox(height: 8),
              Row(
                children: [
                  SkeletonBox(width: 16, height: 16, circle: true),
                  SizedBox(width: 6),
                  SkeletonBox(width: 64, height: 12),
                ],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
