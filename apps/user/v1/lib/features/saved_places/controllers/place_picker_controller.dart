import 'dart:async';
import 'package:user/core/network/api_result.dart';
import 'package:user/features/saved_places/places.repo.dart';
import 'package:user/core/state/feature_controller.dart';
import 'package:image_picker/image_picker.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/features/rides/ride_display.dart';
import 'package:user/features/user_app/location_search.dart';
import 'package:user/features/home/constants/home.constant.dart';

/// Owns feature records, query state and asynchronous loading independently of its view.
class PlacePickerController extends FeatureController {
  final Map<String, dynamic>? initial;
  PlacePickerController(this.initial, this.repository);
  final PlacesRepository repository;
  Timer? _searchTimer, _reverseTimer;
  late LatLng? point = ridePoint(initial?['latitude'], initial?['longitude']);
  late Map<String, dynamic> selected = {...?initial};
  final photos = <XFile>[];
  List<Map<String, dynamic>> results = [];
  int searchGeneration = 0, reverseGeneration = 0;
  bool searching = false, resolving = false, picking = false;
  String? error, userId, searchAddress;

  Future<void> loadProfile() async {
    try {
      final profile = await repository.profile();
      if (!isDisposed) update(() => userId = '${profile['id']}');
    } catch (_) {}
  }

  void find(String value, {bool submit = false}) {
    _searchTimer?.cancel();
    final generation = ++searchGeneration;
    final resolvingInput = LocationSearch.recognizes(value);
    update(() {
      results = [];
      searching = resolvingInput;
      searchAddress = null;
      error = null;
    });
    if (value.trim().length < 3) return;
    _searchTimer = Timer(
      resolvingInput
          ? const Duration(milliseconds: 180)
          : submit
          ? Duration.zero
          : LocationSearch.typingDelay,
      () async {
        if (isDisposed) return;
        update(() => searching = true);
        try {
          final pasted = await repository.resolveLocation(value);
          if (isDisposed || generation != searchGeneration) return;
          if (pasted?.place case final place?) {
            choose(place);
            return;
          }
          final rows = await repository.searchNearby(
            pasted?.query ?? value.trim(),
            anchor: point ?? HomeConstants.DEFAULT_LOCATION,
            suggest: !submit,
          );
          if (!isDisposed && generation == searchGeneration) {
            update(
              () => results = rows
                  .where((p) => ridePoint(p['lat'], p['lon']) != null)
                  .toList(),
            );
          }
        } catch (error) {
          if (!isDisposed && generation == searchGeneration) {
            update(() => this.error = ApiResult.errorMessage(error));
          }
        } finally {
          if (!isDisposed && generation == searchGeneration) {
            update(() => searching = false);
          }
        }
      },
    );
  }

  void choose(Map<String, dynamic> place) {
    final point = ridePoint(place['lat'], place['lon']);
    if (point == null) return;
    _searchTimer?.cancel();
    _reverseTimer?.cancel();
    searchGeneration++;
    reverseGeneration++;
    final address = '${place['display_name'] ?? ''}';
    update(() {
      this.point = point;
      selected = {
        ...selected,
        'name': '${place['name'] ?? address.split(',').first}',
        'address': address,
        'marker_icon_url': place['marker_icon_url'],
        'category': place['category'],
        'address_level': place['address_level'],
        'attribution': place['attribution'],
        'digipin': place['digipin'],
        'place_type': selected['place_type'] ?? 'OTHER',
      };
      results = [];
      searchAddress = address;
      searching = false;
      resolving = false;
      error = null;
    });
  }

  void picked(LatLng point) {
    if (this.point != null &&
        (point.latitude - this.point!.latitude).abs() < .00001 &&
        (point.longitude - this.point!.longitude).abs() < .00001) {
      return;
    }
    _searchTimer?.cancel();
    searchGeneration++;
    _reverseTimer?.cancel();
    final generation = ++reverseGeneration;
    update(() {
      this.point = point;
      searching = false;
      searchAddress = null;
      results = [];
      selected = {
        ...selected,
        'name': 'Selected location',
        'address': '',
        'marker_icon_url': null,
        'category': null,
        'address_level': null,
        'attribution': null,
        'digipin': null,
        'place_type': selected['place_type'] ?? 'OTHER',
      };
      resolving = true;
      error = null;
    });
    _reverseTimer = Timer(const Duration(milliseconds: 1000), () async {
      try {
        final result = await repository.reverse(
          point.latitude,
          point.longitude,
        );
        if (isDisposed || generation != reverseGeneration) return;
        final address = '${result['display_name'] ?? ''}';
        update(
          () => selected = {
            ...selected,
            'name': '${result['name'] ?? address.split(',').first}',
            'address': address,
            'marker_icon_url': result['marker_icon_url'],
            'category': result['category'],
            'address_level': result['address_level'],
            'attribution': result['attribution'],
            'digipin': result['digipin'],
          },
        );
      } catch (_) {
        if (!isDisposed && generation == reverseGeneration) {
          update(
            () => selected = {
              ...selected,
              'address':
                  '${point.latitude.toStringAsFixed(6)}, ${point.longitude.toStringAsFixed(6)}',
              'address_level': 'coordinates',
            },
          );
        }
      } finally {
        if (!isDisposed && generation == reverseGeneration) {
          update(() => resolving = false);
        }
      }
    });
  }

  @override
  void dispose() {
    _searchTimer?.cancel();
    _reverseTimer?.cancel();
    super.dispose();
  }
}
