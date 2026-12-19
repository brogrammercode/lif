import 'package:user/core/network/api.constant.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/core/network/dio_client.dart';
import 'package:user/features/user_app/location_search.dart';

class UserAppRepository {
  final DioClient _client;
  UserAppRepository({DioClient? client}) : _client = client ?? DioClient();

  dynamic _data(dynamic response) => ApiResult.unwrap(response);

  Future<Map<String, dynamic>> travelContext() async =>
      Map<String, dynamic>.from(
        _data(await _client.getData('/me/travel-context')) as Map,
      );
  Future<void> goOffline() async {
    await _client.patchData(
      '/driver/availability',
      data: {'availability': 'OFFLINE'},
    );
  }

  Future<Map<String, dynamic>> driverRides({int page = 1}) async =>
      Map<String, dynamic>.from(
        _data(
              await _client.getData(
                '/driver/rides',
                queryParameters: {'page': page, 'page_size': 20},
              ),
            )
            as Map,
      );
  Future<Map<String, dynamic>> driverRide(String id) async =>
      Map<String, dynamic>.from(
        _data(await _client.getData('/driver/rides/${Uri.encodeComponent(id)}'))
            as Map,
      );
  Future<Map<String, dynamic>> supportContacts() async =>
      Map<String, dynamic>.from(
        _data(await _client.getData('/support/configuration')) as Map,
      );

  Future<List<Map<String, dynamic>>> vehicleCategories() async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData(ApiConstants.VEHICLE_CATEGORIES)) as List)
            .map((value) => Map<String, dynamic>.from(value as Map)),
      );

  Future<Map<String, dynamic>> driverProfile() async =>
      Map<String, dynamic>.from(
        _data(await _client.getData(ApiConstants.DRIVER_PROFILE)) as Map,
      );

  Future<void> registerVehicle(Map<String, dynamic> input) async =>
      _client.postData(ApiConstants.DRIVER_VEHICLES, data: input);

  Future<void> changeVehicleCategory(
    String vehicleId,
    String categoryId,
  ) async => _client.patchData(
    '${ApiConstants.DRIVER_VEHICLES}/$vehicleId${ApiConstants.VEHICLE_CATEGORY_SUFFIX}',
    data: {'vehicle_category_id': categoryId},
  );

  Future<void> selectActiveVehicle(String vehicleId) async => _client.patchData(
    '${ApiConstants.DRIVER_VEHICLES}/$vehicleId${ApiConstants.ACTIVE_VEHICLE_SUFFIX}',
  );

  Future<Map<String, dynamic>> profile() async => Map<String, dynamic>.from(
    _data(await _client.getData(ApiConstants.USER_ME)) as Map,
  );
  Future<Map<String, dynamic>> updateProfile(
    Map<String, dynamic> input,
  ) async => Map<String, dynamic>.from(
    _data(await _client.patchData(ApiConstants.USER_ME, data: input)) as Map,
  );
  Future<void> updateLastKnownLocation({
    required double latitude,
    required double longitude,
  }) async {
    await _client.patchData(
      ApiConstants.USER_LOCATION,
      data: {'latitude': latitude, 'longitude': longitude},
    );
  }

  Future<List<Map<String, dynamic>>> rides() async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData(ApiConstants.RIDES)) as List).map(
          (value) => Map<String, dynamic>.from(value as Map),
        ),
      );
  Future<Map<String, dynamic>> riderHistory({
    int page = 1,
    String section = 'all',
    String query = '',
    String? categoryId,
    String? month,
  }) async => Map<String, dynamic>.from(
    _data(
          await _client.getData(
            '/me/rides',
            queryParameters: {
              'page': page,
              'page_size': 20,
              'section': section,
              if (query.trim().isNotEmpty) 'query': query.trim(),
              'category_id': ?categoryId,
              'month': ?month,
            },
          ),
        )
        as Map,
  );
  Future<Map<String, dynamic>> ride(String id) async =>
      Map<String, dynamic>.from(
        _data(await _client.getData('${ApiConstants.RIDES}/$id')) as Map,
      );
  Future<Map<String, dynamic>> requestQuote(Map<String, dynamic> input) async =>
      Map<String, dynamic>.from(
        _data(await _client.postData(ApiConstants.QUOTE, data: input)) as Map,
      );
  Future<Map<String, dynamic>> rideAvailability(
    String draftId,
    String quoteId,
    String method,
    int passengers,
  ) async => Map<String, dynamic>.from(
    _data(
          await _client.getData(
            '/rides/availability',
            queryParameters: {
              'draft_ride_id': draftId,
              'quote_id': quoteId,
              'payment_preference': method,
              'passenger_count': passengers,
            },
          ),
        )
        as Map,
  );
  Future<Map<String, dynamic>> requestRide(
    String draftId,
    String quoteId, {
    String method = 'CASH',
    String? note,
    String? requestKey,
    int passengerCount = 1,
  }) async => Map<String, dynamic>.from(
    _data(
          await _client.postData(
            ApiConstants.RIDES,
            data: {
              'draft_ride_id': draftId,
              'quote_id': quoteId,
              'payment_preference': method,
              'passenger_count': passengerCount,
              'rider_note': ?note,
            },
            headers: {
              ApiConstants.IDP_HEADER:
                  requestKey ?? 'ride-request-$draftId-$quoteId-$method',
            },
          ),
        )
        as Map,
  );
  Future<void> cancelRide(String id, String reason) async => _client.postData(
    '${ApiConstants.RIDES}/$id${ApiConstants.CANCEL_SUFFIX}',
    data: {'cancel_reason': reason},
    headers: {
      ApiConstants.IDP_HEADER: DateTime.now().microsecondsSinceEpoch.toString(),
    },
  );
  Future<Map<String, dynamic>> checkout(
    String rideId, {
    String? paymentMethodId,
  }) async => Map<String, dynamic>.from(
    ApiResult.unwrap(
          await _client.postData(
            ApiConstants.CHECKOUT,
            data: {'ride_id': rideId, 'payment_method_id': ?paymentMethodId},
            headers: {
              ApiConstants.IDP_HEADER: DateTime.now().microsecondsSinceEpoch
                  .toString(),
            },
          ),
        )
        as Map,
  );
  Future<void> confirmRideStart(String id) async => _client.postData(
    '${ApiConstants.RIDES}/$id/confirm-start',
    headers: {
      ApiConstants.IDP_HEADER: DateTime.now().microsecondsSinceEpoch.toString(),
    },
  );
  Future<Map<String, dynamic>> receipt(String id) async =>
      Map<String, dynamic>.from(
        _data(
              await _client.getData(
                '${ApiConstants.RIDES}/$id${ApiConstants.RECEIPT_SUFFIX}',
              ),
            )
            as Map,
      );
  Future<void> review(
    String rideId,
    String revieweeId,
    int score,
    String? comment,
  ) async => _client.postData(
    '${ApiConstants.RIDES}/$rideId${ApiConstants.REVIEW_SUFFIX}',
    data: {'reviewee_id': revieweeId, 'score': score, 'comment': comment},
  );
  Future<List<Map<String, dynamic>>> savedPlaces() async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData(ApiConstants.SAVED_PLACES)) as List).map(
          (value) => Map<String, dynamic>.from(value as Map),
        ),
      );
  Future<void> addSavedPlace(Map<String, dynamic> input) async =>
      _client.postData(ApiConstants.SAVED_PLACES, data: input);
  Future<void> updateSavedPlace(String id, Map<String, dynamic> input) async =>
      _client.patchData('${ApiConstants.SAVED_PLACES}/$id', data: input);
  Future<void> deleteSavedPlace(String id) async =>
      _client.deleteData('${ApiConstants.SAVED_PLACES}/$id');
  Future<List<Map<String, dynamic>>> notifications() async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData(ApiConstants.NOTIFICATIONS)) as List).map(
          (value) => Map<String, dynamic>.from(value as Map),
        ),
      );
  Future<void> readNotification(String id) async =>
      _client.postData('${ApiConstants.NOTIFICATIONS}/$id/read');
  Future<List<Map<String, dynamic>>> paymentMethods() async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData(ApiConstants.PAYMENT_METHODS)) as List)
            .map((value) => Map<String, dynamic>.from(value as Map)),
      );
  Future<void> addPaymentMethod(Map<String, dynamic> input) async =>
      _client.postData('${ApiConstants.PAYMENT_METHODS}/setup', data: input);
  Future<void> deletePaymentMethod(String id) async =>
      _client.deleteData('${ApiConstants.PAYMENT_METHODS}/$id');
  Future<List<Map<String, dynamic>>> emergencyContacts() async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData(ApiConstants.EMERGENCY_CONTACTS)) as List)
            .map((value) => Map<String, dynamic>.from(value as Map)),
      );
  Future<void> addEmergencyContact(Map<String, dynamic> input) async =>
      _client.postData(ApiConstants.EMERGENCY_CONTACTS, data: input);
  Future<void> updateEmergencyContact(
    String id,
    Map<String, dynamic> input,
  ) async =>
      _client.patchData('${ApiConstants.EMERGENCY_CONTACTS}/$id', data: input);
  Future<void> deleteEmergencyContact(String id) async =>
      _client.deleteData('${ApiConstants.EMERGENCY_CONTACTS}/$id');
  Future<List<Map<String, dynamic>>> supportTickets({int page = 1}) async =>
      List<Map<String, dynamic>>.from(
        (_data(
                  await _client.getData(
                    ApiConstants.SUPPORT_TICKETS,
                    queryParameters: {'view': 'OPEN', 'page': page},
                  ),
                )
                as List)
            .map((value) => Map<String, dynamic>.from(value as Map)),
      );
  Future<List<Map<String, dynamic>>> publishedSupportFaqs(
    String locale, {
    int page = 1,
  }) async {
    final rows =
        _data(
              await _client.getData(
                '/support/faqs',
                queryParameters: {'locale': locale, 'page': page},
              ),
            )
            as List;
    return rows.map((row) => Map<String, dynamic>.from(row as Map)).toList();
  }

  Future<void> requestSupportAgent(String id, {String? messageId}) async {
    await _client.postData(
      '${ApiConstants.SUPPORT_TICKETS}/${Uri.encodeComponent(id)}/handoff',
      data: {'message_id': ?messageId},
    );
  }

  Future<void> updateSupportState(
    String id,
    String action, {
    String? body,
    String? messageId,
  }) async {
    await _client.patchData(
      '${ApiConstants.SUPPORT_TICKETS}/${Uri.encodeComponent(id)}/state',
      data: {'action': action, 'body': ?body, 'message_id': ?messageId},
    );
  }

  Future<void> rateSupportAnswer(
    String ticketId,
    String messageId,
    bool helpful,
  ) async {
    await _client.patchData(
      '${ApiConstants.SUPPORT_TICKETS}/${Uri.encodeComponent(ticketId)}/messages/${Uri.encodeComponent(messageId)}/feedback',
      data: {'helpful': helpful},
    );
  }

  Future<void> acknowledgeSupportAnswer(String id) async {
    await _client.postData(
      '${ApiConstants.SUPPORT_TICKETS}/${Uri.encodeComponent(id)}/answer-helped',
    );
  }

  Future<Map<String, dynamic>> createSupportTicket(
    Map<String, dynamic> input, {
    String? requestKey,
  }) async => Map<String, dynamic>.from(
    _data(
          await _client.postData(
            ApiConstants.SUPPORT_TICKETS,
            data: input,
            headers: {
              ApiConstants.IDP_HEADER:
                  requestKey ??
                  DateTime.now().microsecondsSinceEpoch.toString(),
            },
          ),
        )
        as Map,
  );
  Future<Map<String, dynamic>> supportTicket(String id) async =>
      Map<String, dynamic>.from(
        _data(await _client.getData('${ApiConstants.SUPPORT_TICKETS}/$id'))
            as Map,
      );
  Future<Map<String, dynamic>> sendSupportMessage(
    String id,
    String body, {
    String? requestKey,
  }) async => Map<String, dynamic>.from(
    _data(
          await _client.postData(
            '${ApiConstants.SUPPORT_TICKETS}/${Uri.encodeComponent(id)}/messages',
            data: {'body': body, 'client_message_key': ?requestKey},
          ),
        )
        as Map,
  );
  Future<LocationSearchResult?> resolveLocation(
    String text, {
    bool pickup = false,
    bool expandShortLinks = true,
  }) => LocationSearch(redirect: expandShortLinks ? null : (_) async => null)
      .resolve(
        text,
        reverse: reversePlace,
        decodeDigipin: decodeDigipin,
        pickup: pickup,
      );

  Future<Map<String, dynamic>?> decodeDigipin(String code) async {
    final results = await searchMapPlaces(code, suggest: false);
    return results
        .where((place) => place['address_level'] == 'digipin')
        .firstOrNull;
  }

  Future<List<Map<String, dynamic>>> searchPlaces(String query) =>
      searchMapPlaces(query);

  Future<List<Map<String, dynamic>>> searchMapPlaces(
    String query, {
    double? latitude,
    double? longitude,
    bool suggest = true,
  }) async => List<Map<String, dynamic>>.from(
    (_data(
              await _client.getData(
                '/geocode/search',
                queryParameters: {
                  'q': query.trim(),
                  'suggest': '$suggest',
                  if (latitude != null && longitude != null) ...{
                    'latitude': latitude,
                    'longitude': longitude,
                  },
                },
              ),
            )
            as List)
        .map((value) => Map<String, dynamic>.from(value as Map)),
  );

  Future<Map<String, dynamic>> drivingRoute({
    required double fromLatitude,
    required double fromLongitude,
    required double toLatitude,
    required double toLongitude,
  }) async => Map<String, dynamic>.from(
    _data(
          await _client.getData(
            '/geocode/route',
            queryParameters: {
              'from_latitude': fromLatitude,
              'from_longitude': fromLongitude,
              'to_latitude': toLatitude,
              'to_longitude': toLongitude,
            },
          ),
        )
        as Map,
  );

  Future<Map<String, dynamic>> reversePlace(
    double latitude,
    double longitude,
  ) async => Map<String, dynamic>.from(
    _data(
          await _client.getData(
            '/geocode/reverse',
            queryParameters: {
              'latitude': latitude,
              'longitude': longitude,
              'pin': 'true',
            },
          ),
        )
        as Map,
  );

  Future<List<Map<String, dynamic>>> rideLocations(String rideId) async =>
      List<Map<String, dynamic>>.from(
        (_data(await _client.getData('/rides/$rideId/locations')) as List).map(
          (value) => Map<String, dynamic>.from(value as Map),
        ),
      );
}
