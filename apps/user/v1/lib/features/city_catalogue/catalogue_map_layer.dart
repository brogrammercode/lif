import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/widgets.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/core/network/dio_client.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/city_catalogue/city_catalogue_repository.dart';
import 'package:user/features/rides/ride_display.dart';

class CatalogueMapLayer {
  static const _source = 'city-catalogue-source';
  static const _dot = 'city-catalogue-dots';
  static const _label = 'city-catalogue-names';
  static const _empty = <String, dynamic>{
    'type': 'FeatureCollection',
    'features': [],
  };
  final CityCatalogueRepository repository;
  final attributions = ValueNotifier<List<String>>([]);
  MapLibreMapController? _map;
  int _generation = 0;
  bool _disposed = false;
  String? _viewport;
  DateTime? _fetchedAt;
  Timer? _refreshTimer;
  CatalogueMapLayer(this.repository);

  static CatalogueMapLayer? forContext(BuildContext context) {
    final scope = DataSourceScope.read(context);
    if (scope?.isDemo == true) return null;
    return CatalogueMapLayer(
      CityCatalogueRepository(scope?.client ?? DioClient()),
    );
  }

  Future<void> attach(MapLibreMapController map, {bool load = true}) async {
    if (_disposed) return;
    final generation = ++_generation;
    bool current() => !_disposed && generation == _generation;
    _map = null;
    _viewport = null;
    _refreshTimer?.cancel();
    try {
      await map.addGeoJsonSource(_source, _empty);
      if (!current()) return;
      await map.addCircleLayer(
        _source,
        _dot,
        const CircleLayerProperties(
          circleColor: '#3344CC',
          circleRadius: 4,
          circleStrokeColor: '#FFFFFF',
          circleStrokeWidth: 1.5,
        ),
      );
      if (!current()) return;
      await map.addSymbolLayer(
        _source,
        _label,
        const SymbolLayerProperties(
          textField: ['get', 'name'],
          textSize: 12,
          textOffset: [0, .8],
          textAnchor: 'top',
          textColor: '#171B2B',
          textHaloColor: '#FFFFFF',
          textHaloWidth: 1.2,
        ),
      );
      if (!current()) return;
      _map = map;
      _refreshTimer = Timer.periodic(const Duration(seconds: 30), (_) {
        if (WidgetsBinding.instance.lifecycleState ==
            AppLifecycleState.resumed) {
          unawaited(refresh(force: true));
        }
      });
      if (load) await refresh();
    } catch (_) {
      // Optional places should not affect pins, routes or the basemap.
    }
  }

  Future<void> refresh({bool force = false}) async {
    final map = _map;
    if (_disposed || map == null) return;
    final generation = ++_generation;
    bool current() =>
        !_disposed && identical(map, _map) && generation == _generation;
    try {
      final zoom = map.cameraPosition?.zoom ?? 16.0;
      final bounds = await map.getVisibleRegion();
      if (!current()) return;
      final sw = bounds.southwest;
      final ne = bounds.northeast;
      if (zoom < 12 ||
          sw.longitude >= ne.longitude ||
          ne.longitude - sw.longitude > 1 ||
          ne.latitude - sw.latitude > 1) {
        _viewport = null;
        await map.setGeoJsonSource(_source, _empty);
        if (current()) attributions.value = [];
        return;
      }
      final key = [
        zoom.floor(),
        ...[
          sw.latitude,
          sw.longitude,
          ne.latitude,
          ne.longitude,
        ].map((v) => v.toStringAsFixed(4)),
      ].join('/');
      final last = _fetchedAt;
      if (!force &&
          _viewport == key &&
          last != null &&
          DateTime.now().difference(last) < const Duration(seconds: 30)) {
        return;
      }
      final result = await repository.viewport(
        bounds,
        zoom.clamp(12, 24).toDouble(),
      );
      if (!current()) return;
      await map.setGeoJsonSource(_source, {
        'type': 'FeatureCollection',
        'features': result['features'] ?? const [],
      });
      if (!current()) return;
      attributions.value = (result['attributions'] as List? ?? const [])
          .whereType<String>()
          .toList();
      _viewport = key;
      _fetchedAt = DateTime.now();
    } catch (_) {
      if (current()) {
        try {
          await map.setGeoJsonSource(_source, _empty);
        } catch (_) {}
        if (current()) attributions.value = [];
      }
    }
  }

  Future<String?> placeAt(math.Point<double> point) async {
    try {
      final features = await _map?.queryRenderedFeatures(point, [
        _dot,
        _label,
      ], null);
      if (_disposed || features == null || features.isEmpty) return null;
      final id = rideMap(rideMap(features.first)['properties'])['id'];
      return id is String ? id : null;
    } catch (_) {
      return null;
    }
  }

  void detach() {
    _refreshTimer?.cancel();
    _generation++;
    _map = null;
    _viewport = null;
    if (!_disposed) attributions.value = [];
  }

  void dispose() {
    _disposed = true;
    detach();
    attributions.dispose();
  }
}
