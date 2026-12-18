import 'dart:async';
import 'dart:math' as math;
import 'dart:ui' as ui;
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/core/network/dio_client.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/city_catalogue/city_catalogue_repository.dart';
import 'package:user/features/rides/ride_display.dart';

class CatalogueMapLayer {
  static const _source = 'city-catalogue-source';
  static const _dot = 'city-catalogue-dots';
  static const _icon = 'city-catalogue-icons';
  static const _label = 'city-catalogue-names';
  static const _empty = <String, dynamic>{
    'type': 'FeatureCollection',
    'features': [],
  };
  final CityCatalogueRepository repository;
  final attributions = ValueNotifier<List<String>>([]);
  MapLibreMapController? _map;
  final _markerNames = <String, String>{};
  final _loadingMarkers = <String, Future<void>>{};
  int _styleGeneration = 0;
  int _nextMarker = 0;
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
    _styleGeneration++;
    _markerNames.clear();
    _loadingMarkers.clear();
    _nextMarker = 0;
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
        _icon,
        const SymbolLayerProperties(
          iconImage: ['get', 'marker_image'],
          iconSize: .375,
          iconAllowOverlap: true,
          iconIgnorePlacement: true,
        ),
        filter: ['has', 'marker_image'],
      );
      if (!current()) return;
      await map.addSymbolLayer(
        _source,
        _label,
        const SymbolLayerProperties(
          textField: ['get', 'name'],
          textSize: 12,
          textOffset: [0, 1.1],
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
      if (sw.latitude >= ne.latitude) return;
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
        zoom.clamp(0, 24).toDouble(),
      );
      if (!current()) return;
      final features = rideMaps(result['features']);
      await _setFeatures(map, features);
      if (!current()) return;
      attributions.value = (result['attributions'] as List? ?? const [])
          .whereType<String>()
          .toList();
      final pending = features
          .map((feature) => rideMap(feature['properties'])['marker_icon_url'])
          .whereType<String>()
          .where((url) => !_markerNames.containsKey(url))
          .toSet()
          .toList();
      for (var start = 0; start < pending.length && current(); start += 8) {
        await Future.wait(pending.skip(start).take(8).map(_loadMarker));
        if (current()) await _setFeatures(map, features);
      }
      if (current()) {
        _viewport = key;
        _fetchedAt = DateTime.now();
      }
    } catch (_) {
      // Keep the last published viewport while a refresh is unavailable.
    }
  }

  Future<void> _setFeatures(
    MapLibreMapController map,
    List<Map<String, dynamic>> features,
  ) => map.setGeoJsonSource(_source, {
    'type': 'FeatureCollection',
    'features': features.map((feature) {
      final properties = rideMap(feature['properties']);
      final marker = _markerNames[properties['marker_icon_url']];
      return marker == null
          ? feature
          : {
              ...feature,
              'properties': {...properties, 'marker_image': marker},
            };
    }).toList(),
  });

  Future<void> _loadMarker(String url) => _loadingMarkers.putIfAbsent(url, () {
    final map = _map;
    final style = _styleGeneration;
    return _registerMarker(url, map, style).whenComplete(() {
      if (_styleGeneration == style) _loadingMarkers.remove(url);
    });
  });

  Future<void> _registerMarker(
    String url,
    MapLibreMapController? map,
    int style,
  ) async {
    final uri = Uri.tryParse(url);
    if (map == null ||
        uri == null ||
        uri.scheme != 'https' ||
        !uri.hasAuthority) {
      return;
    }
    try {
      final data = await NetworkAssetBundle(
        uri,
      ).load(url).timeout(const Duration(seconds: 4));
      if (_styleGeneration != style) return;
      final codec = await ui.instantiateImageCodec(
        data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes),
        targetWidth: 64,
        targetHeight: 64,
      );
      try {
        final frame = await codec.getNextFrame();
        try {
          final png = await frame.image.toByteData(
            format: ui.ImageByteFormat.png,
          );
          if (png == null || _styleGeneration != style) return;
          final name = 'catalogue-marker-${_nextMarker++}';
          await map.addImage(
            name,
            png.buffer.asUint8List(png.offsetInBytes, png.lengthInBytes),
          );
          if (_styleGeneration == style) _markerNames[url] = name;
        } finally {
          frame.image.dispose();
        }
      } finally {
        codec.dispose();
      }
    } catch (_) {
      // The place remains visible as a dot if the icon is unavailable.
    }
  }

  Future<String?> placeAt(math.Point<double> point) async {
    try {
      final features = await _map?.queryRenderedFeatures(point, [
        _icon,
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
    _styleGeneration++;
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
