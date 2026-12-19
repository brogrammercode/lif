import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/widgets.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/core/network/dio_client.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/city_catalogue/catalogue_marker_icon.dart';
import 'package:user/features/city_catalogue/catalogue_place_sheet.dart';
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
  final _markerNames = <(String, String), String>{};
  final _categoryMarkers = <String>{};
  final _loadingMarkers = <(String, String), Future<void>>{};
  bool _detailsOpen = false;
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
    _categoryMarkers.clear();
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
          iconSize: .46,
          iconAnchor: 'bottom',
          iconOffset: [0, -9],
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
      await _registerCategoryMarkers(map, _styleGeneration);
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
          .map((feature) => _markerKey(rideMap(feature['properties'])))
          .nonNulls
          .where((key) => !_markerNames.containsKey(key))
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
      final category = properties['category'];
      final categoryKey = catalogueCategoryIcons.containsKey(category)
          ? category
          : 'other';
      final categoryMarker = 'catalogue-category-$categoryKey';
      final marker =
          _markerNames[_markerKey(properties)] ??
          (_categoryMarkers.contains(categoryMarker) ? categoryMarker : null);
      return marker == null
          ? feature
          : {
              ...feature,
              'properties': {...properties, 'marker_image': marker},
            };
    }).toList(),
  });

  (String, String)? _markerKey(Map<String, dynamic> properties) {
    final url = catalogueImageUri(properties['marker_icon_url']);
    if (url == null) return null;
    final category = properties['category'];
    return (
      url.toString(),
      category is String && catalogueCategoryIcons.containsKey(category)
          ? category
          : 'other',
    );
  }

  Future<void> _registerCategoryMarkers(MapLibreMapController map, int style) =>
      Future.wait(
        catalogueCategoryIcons.keys.map((category) async {
          try {
            final png = await catalogueMarkerSprite(category);
            if (png == null || _styleGeneration != style) return;
            final name = 'catalogue-category-$category';
            await map.addImage(name, png);
            if (_styleGeneration == style) _categoryMarkers.add(name);
          } catch (_) {
            // Keep the coordinate dot if the style cannot load the avatar.
          }
        }),
      );

  Future<void> _loadMarker((String, String) key) =>
      _loadingMarkers.putIfAbsent(key, () {
        final map = _map;
        final style = _styleGeneration;
        return _registerMarker(key, map, style).whenComplete(() {
          if (_styleGeneration == style) _loadingMarkers.remove(key);
        });
      });

  Future<void> _registerMarker(
    (String, String) key,
    MapLibreMapController? map,
    int style,
  ) async {
    if (map == null) return;
    final (url, category) = key;
    try {
      final png = await loadCatalogueMarkerSprite(Uri.parse(url), category);
      if (png == null || _styleGeneration != style) return;
      final name = 'catalogue-marker-${_nextMarker++}';
      await map.addImage(name, png);
      if (_styleGeneration == style) _markerNames[key] = name;
    } catch (_) {
      // Retain the category avatar if the custom image is unavailable.
    }
  }

  Future<Map<String, dynamic>?> placeAt(math.Point<double> point) async {
    final map = _map;
    if (map == null) return null;
    try {
      final features = await map.queryRenderedFeatures(point, [
        _icon,
        _dot,
        _label,
      ], null);
      if (_disposed || !identical(_map, map) || features.isEmpty) return null;
      final feature = rideMap(features.first);
      final properties = rideMap(feature['properties']);
      final id = properties['id'] ?? feature['id'];
      final coordinates = rideMap(feature['geometry'])['coordinates'];
      if (id is! String) return null;
      return {
        ...properties,
        'id': id,
        if (coordinates is List && coordinates.length >= 2) ...{
          'latitude': coordinates[1],
          'longitude': coordinates[0],
        },
      };
    } catch (_) {
      return null;
    }
  }

  Future<bool> showPlaceAt(
    BuildContext context,
    math.Point<double> point, {
    bool allowPinSelection = false,
    ValueChanged<Map<String, dynamic>>? onSelected,
    bool Function()? isCurrent,
  }) async {
    if (_detailsOpen) return true;
    final place = await placeAt(point);
    if (_detailsOpen) return true;
    if (place == null || !context.mounted || isCurrent?.call() == false) {
      return false;
    }
    _detailsOpen = true;
    try {
      final selection = await showCataloguePlaceSheet(
        context,
        repository: repository,
        place: place,
        loadDetails: true,
        allowPinSelection: allowPinSelection,
      );
      if (selection != null && context.mounted) onSelected?.call(selection);
      return true;
    } finally {
      _detailsOpen = false;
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
