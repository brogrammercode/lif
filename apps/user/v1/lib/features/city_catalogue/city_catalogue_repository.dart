import 'dart:math';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/core/network/dio_client.dart';
import 'package:user/features/rides/ride_display.dart';

class CityCatalogueRepository {
  final DioClient _client;
  CityCatalogueRepository(this._client);

  Future<List<Map<String, dynamic>>> search(String text, LatLng anchor) async {
    if (text.trim().length < 2) return [];
    final result = await _client
        .getData(
          '/city-catalogue/search',
          queryParameters: {
            'q': text,
            'latitude': anchor.latitude,
            'longitude': anchor.longitude,
          },
        )
        .timeout(const Duration(seconds: 2));
    return rideMaps(ApiResult.unwrap(result))
        .map(
          (place) => <String, dynamic>{
            ...place,
            'catalogue_place_id': place['id'],
            'lat': place['latitude'],
            'lon': place['longitude'],
            'display_name':
                place['display_address'] ??
                [
                  place['name'],
                  place['address'],
                ].whereType<String>().join(', '),
          },
        )
        .toList();
  }

  Future<Map<String, dynamic>> detail(String id) async => rideMap(
    ApiResult.unwrap(
      await _client.getData(
        '/city-catalogue/places/${Uri.encodeComponent(id)}',
      ),
    ),
  );

  Future<Map<String, dynamic>> viewport(
    LatLngBounds bounds,
    double zoom,
  ) async {
    final west = bounds.southwest.longitude;
    final east = bounds.northeast.longitude;
    return rideMap(
      ApiResult.unwrap(
        await _client.getData(
          '/city-catalogue/viewport',
          queryParameters: {
            'west': west == east ? -180 : west,
            'south': bounds.southwest.latitude,
            'east': west == east ? 180 : east,
            'north': bounds.northeast.latitude,
            'zoom': zoom,
          },
        ),
      ),
    );
  }

  static String correctionKey() {
    final random = Random.secure();
    final bytes = List.generate(16, (_) => random.nextInt(256));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    final hex = bytes
        .map((byte) => byte.toRadixString(16).padLeft(2, '0'))
        .join();
    return '${hex.substring(0, 8)}-${hex.substring(8, 12)}-${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20)}';
  }

  Future<void> report(String id, String message, String requestKey) async {
    ApiResult.unwrap(
      await _client.postData(
        '/city-catalogue/corrections',
        data: {'place_id': id, 'message': message, 'request_key': requestKey},
      ),
    );
  }
}
