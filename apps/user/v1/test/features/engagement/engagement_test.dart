import 'package:flutter/material.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:user/core/routes.dart';
import 'package:user/features/engagement/controllers/engagement_controller.dart';
import 'package:user/features/engagement/models/engagement.dart';
import 'package:user/features/engagement/pages/leaderboard_page.dart';
import 'package:user/features/engagement/repositories/engagement_repository.dart';
import 'package:user/features/engagement/widgets/home_engagement.dart';

class FixtureEngagement extends EngagementRepository {
  final periods = <StreakPeriod>[];
  static const stats = StreakStats(3, 9, 15500);

  @override
  Future<Leaderboard> standings(StreakPeriod period, int page) async {
    periods.add(period);
    return Leaderboard(stats, true, false, period.index + 1, 3, [
      LeaderboardRow(period.index + 1, 3, 'You', true),
    ]);
  }

  @override
  Future<HomeEngagement> home(OfferLocation? location) async => (
    stats: stats,
    offers: [
      const PromotionalOffer('global', 'Ride more', 'my-rides', false, [
        'https://example.invalid/banner.webp',
        'https://example.invalid/banner2.webp',
      ]),
      if (location != null)
        const PromotionalOffer('local', 'Local banner', 'profile', true, [
          'https://example.invalid/local.webp',
        ]),
    ],
  );
}

void main() {
  setUpAll(
    () => dotenv.loadFromString(
      envString: 'API_BASE_URL=https://example.invalid',
    ),
  );
  testWidgets('leaderboard shows own statistics and switches periods', (
    tester,
  ) async {
    final repository = FixtureEngagement();
    await tester.pumpWidget(
      MaterialApp(home: LeaderboardPage(repository: repository)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Driver leaderboard'), findsOneWidget);
    expect(
      tester.widget<SolidPage>(find.byType(SolidPage)).bodyColor,
      Colors.white,
    );
    expect(find.text('Updates in'), findsOneWidget);
    await tester.tap(find.byTooltip('My streak stats'));
    await tester.pumpAndSettle();
    expect(find.text('15.5 km'), findsOneWidget);
    expect(find.text('#1'), findsOneWidget);
    Navigator.of(tester.element(find.text('15.5 km'))).pop();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Monthly'));
    await tester.pumpAndSettle();
    expect(find.text('Ends in'), findsOneWidget);
    expect(repository.periods, [StreakPeriod.weekly, StreakPeriod.monthly]);
    await tester.tap(find.text('Weekly'));
    await tester.pumpAndSettle();
    expect(find.text('Updates in'), findsOneWidget);
    expect(repository.periods, [StreakPeriod.weekly, StreakPeriod.monthly]);
  });

  testWidgets(
    'home flame and offer navigate to their configured destinations',
    (tester) async {
      final controller = HomeEngagementController(FixtureEngagement());
      addTearDown(controller.dispose);
      await controller.refresh();
      await tester.pumpWidget(
        MaterialApp(
          routes: {
            AppRoutes.driverRides: (_) =>
                const Scaffold(body: Text('Driver ride history')),
            AppRoutes.leaderboard: (_) =>
                const Scaffold(body: Text('Streak destination')),
          },
          home: Scaffold(
            body: Column(
              children: [
                HomeStreakButton(controller),
                HomeOfferStrip(controller, driver: true),
              ],
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('3'), findsOneWidget);
      await tester.tap(find.byTooltip('Current streak: 3 days'));
      await tester.pumpAndSettle();
      expect(find.text('Streak destination'), findsOneWidget);
      Navigator.of(tester.element(find.text('Streak destination'))).pop();
      await tester.pumpAndSettle();
      expect(find.byType(PageView), findsOneWidget);
      await tester.drag(find.byType(PageView), const Offset(-650, 0));
      await tester.pumpAndSettle();
      await tester.tap(find.byType(Image).first);
      await tester.pumpAndSettle();
      expect(find.text('Driver ride history'), findsOneWidget);
      expect(
        promotionalDestination('https://example.invalid', driver: true),
        isNull,
      );
    },
  );

  test(
    'location-bound banners disappear when a fresh location is unavailable',
    () async {
      final controller = HomeEngagementController(FixtureEngagement());
      addTearDown(controller.dispose);
      await controller.refresh(location: (latitude: 25, longitude: 87));
      expect(controller.offers.map((offer) => offer.id), ['global', 'local']);
      await controller.refresh();
      expect(controller.offers.map((offer) => offer.id), ['global']);
    },
  );
}
