import 'package:flutter/material.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/features/engagement/models/engagement.dart';

const leaderboardMuted = RideTokens.muted;

class LeaderboardPodium extends StatelessWidget {
  final List<LeaderboardRow> rows;
  const LeaderboardPodium(this.rows, {super.key});

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.end,
    children: [
      for (final index in const [1, 0, 2])
        Expanded(
          child: index >= rows.length
              ? const SizedBox.shrink()
              : _PodiumPlace(row: rows[index], place: index),
        ),
    ],
  );
}

class _PodiumPlace extends StatelessWidget {
  final LeaderboardRow row;
  final int place;
  const _PodiumPlace({required this.row, required this.place});

  @override
  Widget build(BuildContext context) {
    final height = switch (place) {
      0 => 100.0,
      1 => 82.0,
      _ => 63.0,
    };
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Stack(
          clipBehavior: Clip.none,
          alignment: Alignment.topCenter,
          children: [
            LeaderboardAvatar(row, size: place == 0 ? 66 : 56, bordered: true),
            Positioned(top: -10, child: LeaderboardRank(row.rank)),
          ],
        ),
        const SizedBox(height: 8),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 4),
          child: Text(
            row.name,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.center,
            style: const TextStyle(color: RideTokens.ink, fontSize: 13),
          ),
        ),
        const SizedBox(height: 3),
        Text(
          leaderboardDays(row.streak),
          style: const TextStyle(color: leaderboardMuted, fontSize: 12),
        ),
        const SizedBox(height: 14),
        Container(
          height: height,
          width: double.infinity,
          margin: const EdgeInsets.symmetric(horizontal: 2),
          decoration: const BoxDecoration(
            color: Color(0xFFF6F7F8),
            border: Border.fromBorderSide(BorderSide(color: RideTokens.line)),
            borderRadius: BorderRadius.vertical(top: Radius.circular(5)),
          ),
          child: Center(
            child: Text(
              '${row.rank}',
              style: const TextStyle(
                fontSize: 52,
                height: 1,
                fontWeight: FontWeight.w700,
                color: Color(0xFF64748B),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

String leaderboardDays(int count) => '$count ${count == 1 ? 'day' : 'days'}';

class LeaderboardAvatar extends StatelessWidget {
  final LeaderboardRow row;
  final double size;
  final bool bordered;
  const LeaderboardAvatar(
    this.row, {
    super.key,
    required this.size,
    this.bordered = false,
  });

  @override
  Widget build(BuildContext context) {
    final uri = Uri.tryParse(row.avatarUrl ?? '');
    final initial = row.name.isEmpty
        ? '?'
        : row.name.characters.first.toUpperCase();
    final fallback = ColoredBox(
      color: const Color(0xFFF0F2F5),
      child: Center(
        child: Text(
          initial,
          style: const TextStyle(
            color: RideTokens.ink,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        border: bordered ? Border.all(color: RideTokens.line, width: 2) : null,
      ),
      clipBehavior: Clip.antiAlias,
      child: uri?.scheme == 'https' && uri?.hasAuthority == true
          ? Image.network(
              uri.toString(),
              cacheWidth: (size * MediaQuery.devicePixelRatioOf(context))
                  .ceil(),
              fit: BoxFit.cover,
              excludeFromSemantics: true,
              errorBuilder: (_, _, _) => fallback,
            )
          : fallback,
    );
  }
}

class LeaderboardRank extends StatelessWidget {
  final int rank;
  const LeaderboardRank(this.rank, {super.key});

  @override
  Widget build(BuildContext context) => Container(
    constraints: const BoxConstraints(minWidth: 24, minHeight: 24),
    padding: const EdgeInsets.symmetric(horizontal: 4),
    alignment: Alignment.center,
    decoration: BoxDecoration(
      color: switch (rank) {
        1 => const Color(0xFFF7DD8A),
        2 => const Color(0xFFE5E7EB),
        3 => const Color(0xFFF2CFBC),
        _ => const Color(0xFFF2F3F5),
      },
      borderRadius: BorderRadius.circular(16),
    ),
    child: Text(
      '$rank',
      style: TextStyle(
        fontSize: 12,
        color: RideTokens.ink,
        fontWeight: FontWeight.w700,
      ),
    ),
  );
}
