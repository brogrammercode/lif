import 'package:user/features/demos/widgets/demo_launcher.dart';
import 'package:user/features/rides/controllers/trip_safety_controller.dart';
import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:user/features/demos/controllers/ride_demo_controller.dart';
import 'package:user/features/demos/pages/ride_demo_host.dart';
import 'package:user/features/home/pages/home_page.dart';
import 'package:user/features/rides/pages/vehicle_selection_page.dart';
import 'package:user/features/rides/pages/ride_detail_page.dart';
import 'package:user/features/rides/widgets/ride_glass.dart';
import 'package:user/features/rides/widgets/rider_flow_components.dart';
import 'package:user/features/rides/controllers/rider_trip_controller.dart';
import 'package:user/features/rides/controllers/vehicle_selection_controller.dart';
import 'package:user/features/user_app/user_app.repo.dart';
import 'package:user/features/driver_operations/driver_operations.repo.dart';

void main() {
  setUpAll(() => GoogleFonts.config.allowRuntimeFetching = false);
  test('demo fixture provides usable photography for every image slot', () {
    final demo = RideDemoController();
    bool isHttpsImage(dynamic value) =>
        value is String && Uri.tryParse(value)?.scheme == 'https';

    expect(isHttpsImage(demo.profile['avatar_url']), isTrue);
    expect(isHttpsImage(demo.driver['user']['avatar_url']), isTrue);
    expect(isHttpsImage(demo.vehicleFor('demo-bike')['photo_url']), isTrue);
    expect(isHttpsImage(demo.vehicleFor('demo-car')['photo_url']), isTrue);
    expect(isHttpsImage(demo.vehicleFor('demo-xl')['photo_url']), isTrue);
    expect(
      isHttpsImage(demo.vehicleFor('demo-bike')['brand']['logo_url']),
      isTrue,
    );
    expect(
      isHttpsImage(demo.vehicleFor('demo-car')['brand']['logo_url']),
      isTrue,
    );
    expect(
      demo.vehicleFor('demo-bike')['brand']['logo_url'],
      'https://res.cloudinary.com/drxuvrw65/image/upload/v1792684132/1more-admin/vehicle-brands/74618f08-2e02-44c2-a9d5-42213978f227.webp',
    );
    expect(
      (demo.quote['quotes'] as List).every(
        (quote) => isHttpsImage(quote['category_snapshot']['image_url']),
      ),
      isTrue,
    );
    final activeCategoryImages = {
      'BIKE':
          'https://res.cloudinary.com/drxuvrw65/image/upload/v1794312100/1more-admin/vehicle-categories/ba556f0c-7fbd-457d-b29f-265c65db5a45.webp',
      'SEDAN':
          'https://res.cloudinary.com/drxuvrw65/image/upload/v1794312253/1more-admin/vehicle-categories/573d83dd-92e3-4d0b-8192-a268b324ea36.webp',
      'SUV':
          'https://res.cloudinary.com/drxuvrw65/image/upload/v1794312264/1more-admin/vehicle-categories/a7629980-03b1-47ec-a253-6d926e1c6af8.webp',
    };
    for (final quote in demo.quote['quotes'] as List) {
      final type = quote['vehicle_type'];
      expect(
        quote['category_snapshot']['image_url'],
        activeCategoryImages[type],
      );
    }
    expect(
      demo.places.every(
        (place) =>
            (place['photos'] as List).isNotEmpty &&
            (place['photos'] as List).every(
              (photo) => isHttpsImage(photo['url']),
            ),
      ),
      isTrue,
    );
    demo.dispose();
  });
  test(
    'demo adapters use production booking controller and retain selection',
    () async {
      final demo = RideDemoController();
      final repo = UserAppRepository(client: demo.transport);
      final selection = VehicleSelectionController(
        repository: repo,
        input: demo.endpoints,
        quote: await repo.requestQuote(demo.endpoints),
      );
      selection.select(1);
      selection.changePassengers(1);
      selection.changeNote('UI test pickup note');
      expect(await selection.submit(), RideDemoController.tripId);
      expect(demo.status, 'SEARCHING');
      expect(demo.passengers, 2);
      expect(demo.selectedQuote['id'], 'demo-car');
      expect(selection.driverDistanceLabel({'distance_m': 620}), '620 m away');
      expect(
        selection.driverDistanceLabel({'distance_m': 1450}),
        '1.5 km away',
      );
      selection.dispose();
      demo.dispose();
    },
  );
  test(
    'all trip stages satisfy production context verification and source changes',
    () async {
      final demo = RideDemoController();
      final trip = RiderTripController(
        repository: UserAppRepository(client: demo.transport),
        ops: DriverOperationsRepository(client: demo.transport),
      );
      trip.open(
        RideDemoController.tripId,
        source: demo,
        livePresentation: true,
      );
      for (final stage in RideDemoStep.values.skip(3)) {
        await trip.readDone?.future;
        demo.preview(stage);
        await trip.readDone?.future;
        expect(trip.error, isNull, reason: stage.name);
        expect(trip.status, demo.status);
        expect(trip.data?['is_driver'], false);
      }
      trip.dispose();
      demo.restart();
      demo.dispose();
      await expectLater(demo.transport.getData('/me'), throwsStateError);
    },
  );
  test(
    'unsupported actions cannot reach real services and responses are detached',
    () async {
      final demo = RideDemoController();
      await expectLater(demo.transport.postData('/payments'), throwsStateError);
      await expectLater(
        demo.transport.getData('/driver/dashboard'),
        throwsStateError,
      );
      expect(() => demo.transport.dio, throwsStateError);
      final repo = UserAppRepository(client: demo.transport);
      final first = await repo.profile();
      final safety = TripSafetyController(repo, allowExternalActions: false);
      expect(await safety.openExternal(Uri.https('wa.me')), false);
      safety.dispose();
      first['first_name'] = 'Changed';
      expect((await repo.profile())['first_name'], 'Aarav');
      demo.preview(RideDemoStep.inProgress);
      demo.preview(RideDemoStep.arrived);
      expect(demo.riderConfirmed, false);
      expect(demo.driverVerified, false);
      demo.restart();
      expect(demo.riderConfirmed, false);
      expect(demo.driverVerified, false);
      expect(demo.status, 'DRAFT');
      demo.dispose();
    },
  );
  testWidgets(
    'ride pickup and drop-off replace pasted locations before confirmation',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        ScreenUtilInit(
          designSize: const Size(390, 844),
          builder: (_, _) => MaterialApp(
            home: RideDemoHost(
              mapBuilder: (_) => const ColoredBox(color: Colors.grey),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      for (final (endpoint, input, confirmation) in [
        ('Pickup', '25.247369, 86.979143', 'Confirm pickup'),
        (
          'Drop-off',
          'https://www.google.com/maps/place/25.258,87.014',
          'Confirm drop-off',
        ),
      ]) {
        await tester.tap(find.text(endpoint));
        await tester.pumpAndSettle();
        final field = find.byType(TextField).hitTestable();
        await tester.enterText(field, input);
        await tester.pump(const Duration(milliseconds: 200));
        await tester.pumpAndSettle();
        expect(
          tester.widget<TextField>(field).controller?.text,
          'Selected demo location, Bhagalpur',
        );
        await tester.tap(find.text(confirmation));
        await tester.pumpAndSettle();
        expect(find.text(confirmation), findsNothing);
      }
    },
  );
  testWidgets(
    'demo hosts the production pages and stage controls without a second flow UI',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      var mapTaps = 0;
      await tester.pumpWidget(
        ScreenUtilInit(
          designSize: const Size(390, 844),
          builder: (_, _) => MaterialApp(
            home: RideDemoHost(
              mapBuilder: (_) => GestureDetector(
                key: ValueKey('persistent-rider-map'),
                behavior: HitTestBehavior.opaque,
                onTap: () => mapTaps++,
                child: const ColoredBox(color: Colors.grey),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(HomePage), findsOneWidget);
      final banner = find.byKey(const ValueKey('home-banner-carousel'));
      expect(tester.getSize(banner).width, closeTo(370, 0.1));
      expect(tester.getSize(banner).height, closeTo(370 * 292 / 764, 0.1));
      expect(
        tester.getRect(banner).bottom,
        lessThanOrEqualTo(
          tester.getRect(find.byKey(const ValueKey('home-route-panel'))).top,
        ),
      );
      expect(tester.takeException(), isNull, reason: 'Home layout');
      final map = find.byKey(const ValueKey('persistent-rider-map'));
      final mountedMap = tester.element(map);
      await tester.tap(find.text('Drop-off'));
      await tester.pumpAndSettle();
      expect(tester.element(map), same(mountedMap));
      expect(find.text('Choose drop-off'), findsOneWidget);
      await tester.tap(find.byTooltip('Back to ride planning'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Choose demo stage'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Vehicles').last);
      await tester.pumpAndSettle();
      expect(find.byType(VehicleSelectionPage), findsOneWidget);
      expect(tester.element(map), same(mountedMap));
      await tester.tapAt(const Offset(170, 120));
      expect(mapTaps, 1);
      expect(find.text('Comfort'), findsOneWidget);
      expect(tester.takeException(), isNull, reason: 'Vehicle layout');
      expect(find.text('Passengers'), findsNothing);
      expect(find.text('Pay the driver after your ride'), findsNothing);
      expect(find.text('Pickup note (optional)'), findsNothing);
      final panel = find.byKey(const ValueKey('ride-stage-panel'));
      final panelContent = find.byKey(
        const ValueKey('vehicle-selection-content'),
      );
      final naturalContentHeight = tester.getSize(panelContent).height;
      final initialPanelHeight = tester.getSize(panel).height;
      expect(
        initialPanelHeight,
        inInclusiveRange(naturalContentHeight, naturalContentHeight + 110),
      );
      expect(find.text('Continue').hitTestable(), findsOneWidget);
      expect(find.text('620 m away'), findsOneWidget);
      final bookingAction = find.text('Continue');
      await tester.ensureVisible(bookingAction);
      await tester.pumpAndSettle();
      final button = find.ancestor(
        of: bookingAction,
        matching: find.byType(FilledButton),
      );
      expect(tester.getSize(button).height, greaterThanOrEqualTo(60));
      await tester.tap(bookingAction);
      await tester.pumpAndSettle();
      expect(find.byType(RideDetailPage), findsOneWidget);
      expect(tester.element(map), same(mountedMap));
      expect(find.text('Finding your driver'), findsOneWidget);
      expect(find.text('Searching nearby driver'), findsOneWidget);
      expect(find.text('Search area · 2 km'), findsOneWidget);
      expect(find.text('Cancel').hitTestable(), findsOneWidget);
      expect(find.textContaining('We expand the search'), findsNothing);
      expect(find.byType(RideEndpoints), findsNothing);
      final cancelButton = find.ancestor(
        of: find.text('Cancel'),
        matching: find.byType(OutlinedButton),
      );
      expect(tester.getSize(cancelButton).height, 60);
      expect(tester.takeException(), isNull, reason: 'Searching layout');
      await tester.tap(find.byTooltip('Choose demo stage'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Driver assigned').last);
      await tester.pumpAndSettle();
      expect(find.byType(RideDetailPage), findsOneWidget);
      expect(tester.element(map), same(mountedMap));
      expect(find.text('The driver will arrive in'), findsOneWidget);
      expect(find.text('Your driver'), findsOneWidget);
      final driverName = tester.widget<Text>(find.text('Rohan Kumar'));
      expect(driverName.style?.fontWeight, FontWeight.w500);
      expect(
        tester.getSize(find.byType(RideVehicleDriverCard)).width,
        greaterThan(300),
      );
      expect(tester.takeException(), isNull);
      await tester.tap(find.byTooltip('Choose demo stage'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Completed').last);
      await tester.pumpAndSettle();
      expect(find.byType(DraggableScrollableSheet), findsOneWidget);
      expect(find.text("You've arrived").hitTestable(), findsOneWidget);
      expect(tester.element(map), same(mountedMap));
      expect(find.text('Trip Details'), findsWidgets);
      expect(find.text('Download bill').hitTestable(), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox.shrink());
    },
  );
  testWidgets(
    'rider demo moves from the ride through each payment method to the receipt',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        ScreenUtilInit(
          designSize: const Size(390, 844),
          builder: (_, _) => MaterialApp(
            home: RideDemoHost(mapBuilder: (_) => const SizedBox.expand()),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final stages = find.byType(PopupMenuButton<RideDemoStep>);
      for (final (method, simulate) in [
        ('Cash', 'Confirm cash'),
        ('UPI', 'Simulate UPI payment'),
        ('Wallet', null),
      ]) {
        tester.widget<PopupMenuButton<RideDemoStep>>(stages).onSelected!(
          RideDemoStep.inProgress,
        );
        await tester.pumpAndSettle();
        await tester.tap(find.text('Next'));
        await tester.pumpAndSettle();
        expect(find.text('Ride payment'), findsOneWidget);
        expect(find.text('Balance ₹500.00'), findsOneWidget);
        expect(find.text("You've arrived"), findsNothing);
        final coupon = find.widgetWithText(SwitchListTile, 'Apply coupon');
        await tester.ensureVisible(coupon);
        await tester.enterText(find.byType(TextFormField).first, 'ride25');
        await tester.tap(coupon);
        await tester.pumpAndSettle();
        expect(find.textContaining('Amount to pay:'), findsOneWidget);
        expect(find.text('Code RIDE25 applied'), findsOneWidget);
        await tester.tap(coupon);
        await tester.pumpAndSettle();
        expect(find.textContaining('Amount to pay:'), findsNothing);
        await tester.enterText(find.byType(TextFormField).first, '');
        await tester.tap(coupon);
        await tester.pumpAndSettle();
        expect(find.text('Code RIDE25 applied'), findsOneWidget);
        await tester.tap(coupon);
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text(method));
        await tester.tap(find.text(method).hitTestable());
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 400));
        if (simulate != null) {
          expect(find.text('Payment progress'), findsOneWidget);
          expect(find.text('Continue to receipt'), findsNothing);
          await tester.tap(find.text(simulate));
        }
        await tester.pumpAndSettle();
        expect(find.text('Payment successful'), findsOneWidget);
        await tester.tap(find.text('Continue to receipt'));
        await tester.pumpAndSettle();
        expect(find.text("You've arrived").hitTestable(), findsOneWidget);
      }
      await tester.pumpWidget(const SizedBox.shrink());
    },
  );
  testWidgets(
    'home demo launcher opens registry, starts production flow and closes cleanly',
    (tester) async {
      await tester.pumpWidget(
        ScreenUtilInit(
          designSize: const Size(390, 844),
          builder: (_, _) => MaterialApp(
            home: Scaffold(
              body: DemoLauncher(mapBuilder: (_) => const SizedBox()),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Demo'));
      await tester.pumpAndSettle();
      expect(find.text('UI demo flows'), findsOneWidget);
      await tester.tap(find.text('Ride booking flow'));
      await tester.pumpAndSettle();
      expect(find.byType(HomePage), findsOneWidget);
      await tester.tap(find.byTooltip('Close demo'));
      await tester.pumpAndSettle();
      expect(find.byType(RideDemoHost), findsNothing);
      expect(find.text('Demo'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox.shrink());
    },
  );
}
