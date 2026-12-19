import 'dart:ui' as ui;
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/network/dio_client.dart';
import 'package:user/features/city_catalogue/catalogue_marker_icon.dart';
import 'package:user/features/city_catalogue/catalogue_location_widgets.dart';
import 'package:user/features/city_catalogue/catalogue_place_sheet.dart';
import 'package:user/features/city_catalogue/city_catalogue_repository.dart';

void main() {
  testWidgets(
    'pin details label approximate locality and keep plain coordinates readable',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: MapPinDetails(
              point: LatLng(25.245, 86.984),
              title: 'Barari',
              address: 'Bhagalpur, Bihar',
              addressLevel: 'locality',
              attribution: 'GeoNames',
            ),
          ),
        ),
      );
      expect(
        find.text('Approximate area · Bhagalpur, Bihar · GeoNames'),
        findsOneWidget,
      );
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: MapPinDetails(
              point: LatLng(0, 0),
              title: '0.000000, 0.000000',
              address: '0.000000, 0.000000',
              addressLevel: 'coordinates',
            ),
          ),
        ),
      );
      expect(find.text('Pinned location'), findsOneWidget);
      expect(find.text('0.000000, 0.000000'), findsOneWidget);
    },
  );
  testWidgets(
    'pin details show the selected address and exact displayed coordinates',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: MapPinDetails(
              title: 'Pilot Clinic',
              address: 'Main Road, Bhagalpur',
              point: LatLng(25.25, 87.01),
              category: 'hospital',
            ),
          ),
        ),
      );
      expect(find.text('Main Road, Bhagalpur'), findsOneWidget);
      expect(find.text('25.250000, 87.010000'), findsOneWidget);
      expect(
        tester.widget<Text>(find.text('Pilot Clinic')).style?.fontSize,
        16,
      );
      expect(
        tester.widget<Text>(find.text('Main Road, Bhagalpur')).style?.fontSize,
        13,
      );
    },
  );
  testWidgets('a catalogue place without an upload shows its category icon', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    try {
      await tester.pumpWidget(
        const MaterialApp(
          home: CatalogueMarkerIcon(url: null, category: 'hospital', size: 24),
        ),
      );
      expect(find.bySemanticsLabel('Hospital'), findsOneWidget);
      expect(find.byType(Image), findsNothing);
    } finally {
      semantics.dispose();
    }
  });

  test(
    'the map avatar sprite has a transparent corner, white stroke and category badge',
    () async {
      final png = (await catalogueMarkerSprite('hospital'))!;
      final codec = await ui.instantiateImageCodec(png);
      final frame = await codec.getNextFrame();
      try {
        final bytes = (await frame.image.toByteData(
          format: ui.ImageByteFormat.rawRgba,
        ))!;
        int pixel(int x, int y) => bytes.getUint32((y * 64 + x) * 4);
        expect(pixel(0, 0) & 0xff, 0);
        expect(pixel(29, 4), 0xffffffff);
        expect(pixel(55, 53), 0x101010ff);
      } finally {
        frame.image.dispose();
        codec.dispose();
      }
    },
  );

  testWidgets(
    'a marker opens browse details, loads verified gates and keeps selection read only',
    (tester) async {
      final dio = Dio()
        ..interceptors.add(
          InterceptorsWrapper(
            onRequest: (options, handler) => handler.resolve(
              Response(
                requestOptions: options,
                data: {
                  'status': 'success',
                  'data': {
                    'id': '1797000000001',
                    'name': 'Pilot Clinic',
                    'display_address': 'Market Road, Bhagalpur',
                    'category': 'hospital',
                    'latitude': 25.25,
                    'longitude': 87.01,
                    'meeting_points': [
                      {
                        'name': 'North gate',
                        'use': 'BOTH',
                        'note': 'Main entrance',
                      },
                    ],
                  },
                },
              ),
            ),
          ),
        );
      addTearDown(dio.close);
      final repository = CityCatalogueRepository(
        DioClient.forTesting(client: dio, createRefreshClient: Dio.new),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Builder(
              builder: (context) => TextButton(
                onPressed: () => showCataloguePlaceSheet(
                  context,
                  place: const {
                    'id': '1797000000001',
                    'name': 'Pilot Clinic',
                    'category': 'hospital',
                  },
                  repository: repository,
                  loadDetails: true,
                ),
                child: const Text('Open marker'),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Open marker'));
      await tester.pumpAndSettle();
      expect(find.text('Place details'), findsOneWidget);
      expect(find.text('Market Road, Bhagalpur'), findsOneWidget);
      expect(find.text('North gate'), findsOneWidget);
      expect(find.text('Pickup and drop-off · Main entrance'), findsOneWidget);
      expect(find.text('25.250000, 87.010000'), findsOneWidget);
      expect(find.text('Use the place pin'), findsNothing);
    },
  );

  testWidgets('a pickup only offers applicable gates and keeps the reference', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(320, 500);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetViewInsets);
    final dio = Dio();
    addTearDown(() => dio.close());
    final repository = CityCatalogueRepository(
      DioClient.forTesting(client: dio, createRefreshClient: Dio.new),
    );
    Map<String, dynamic>? selected;
    await tester.pumpWidget(
      MaterialApp(
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(
            context,
          ).copyWith(textScaler: const TextScaler.linear(1.5)),
          child: child!,
        ),
        home: Scaffold(
          body: Builder(
            builder: (context) => TextButton(
              onPressed: () async {
                selected = await showCataloguePlaceSheet(
                  context,
                  repository: repository,
                  pickup: true,
                  place: {
                    'id': '1797000000001',
                    'release_id': '1797000000002',
                    'name': 'Railway station',
                    'address': 'Station Road',
                    'marker_icon_url':
                        'https://assets.example.test/railway.webp',
                    'category': 'station',
                    'latitude': 25.21,
                    'longitude': 86.91,
                    'meeting_points': [
                      {
                        'id': '1797000000003',
                        'name': 'East Gate',
                        'use': 'PICKUP',
                        'latitude': 25.211,
                        'longitude': 86.911,
                        'note': 'Passenger bay',
                      },
                      {'name': 'West Gate', 'use': 'DROPOFF'},
                    ],
                  },
                );
              },
              child: const Text('Choose location'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Choose location'));
    await tester.pumpAndSettle();
    expect(find.text('Use the place pin'), findsOneWidget);
    expect(find.text('West Gate'), findsNothing);
    expect(find.text('Passenger bay'), findsOneWidget);
    final marker = tester.widget<CatalogueMarkerIcon>(
      find.byType(CatalogueMarkerIcon),
    );
    expect(marker.url, contains('railway.webp'));
    expect(marker.category, 'station');
    await tester.ensureVisible(find.text('Report a correction'));
    await tester.tap(find.text('Report a correction'));
    await tester.pumpAndSettle();
    final reportField = find.byType(SolidTextFormField);
    expect(reportField, findsOneWidget);
    expect(find.text('East Gate'), findsNothing);
    expect(
      tester.widget<SolidButton>(find.byType(SolidButton)).onPressed,
      isNull,
    );
    await tester.enterText(
      find.descendant(of: reportField, matching: find.byType(TextFormField)),
      'The gate has moved.',
    );
    tester.view.viewInsets = const FakeViewPadding(bottom: 180);
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(
      tester.widget<SolidButton>(find.byType(SolidButton)).onPressed,
      isNotNull,
    );
    await tester.ensureVisible(find.text('Cancel'));
    await tester.tap(find.text('Cancel'));
    tester.view.resetViewInsets();
    await tester.pumpAndSettle();
    await tester.tap(find.text('East Gate'));
    await tester.pumpAndSettle();
    expect(selected?['lat'], 25.211);
    expect(selected?['lon'], 86.911);
    expect(selected?['catalogue'], {
      'place_id': '1797000000001',
      'release_id': '1797000000002',
      'meeting_point_id': '1797000000003',
    });
    expect(tester.takeException(), isNull);
  });
}
