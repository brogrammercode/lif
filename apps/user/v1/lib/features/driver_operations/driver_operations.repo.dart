import 'package:user/core/network/dio_client.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/core/network/checkout_phone.dart' as checkout;

class DriverOperationsRepository {
  final DioClient _client;
  DriverOperationsRepository({DioClient? client})
    : _client = client ?? DioClient();
  Map<String, dynamic> _map(dynamic value) {
    final unwrapped = ApiResult.unwrap(value);
    if (unwrapped is! Map) {
      throw const FormatException('The server returned invalid driver data.');
    }
    return Map<String, dynamic>.from(unwrapped);
  }

  List<Map<String, dynamic>> _maps(dynamic value) {
    final unwrapped = ApiResult.unwrap(value);
    if (unwrapped is! List) {
      throw const FormatException('The server returned an invalid list.');
    }
    return unwrapped
        .whereType<Map>()
        .map((entry) => Map<String, dynamic>.from(entry))
        .toList();
  }

  String _trip(String id) => '/trips/${Uri.encodeComponent(id)}';
  String _driverTrip(String id) => '/driver/rides/${Uri.encodeComponent(id)}';
  Future<Map<String, dynamic>> dashboard() async =>
      _map(await _client.getData('/driver/operations'));
  Future<Map<String, dynamic>> context(String id) async =>
      _map(await _client.getData('${_trip(id)}/context'));
  Future<Map<String, dynamic>> rideCoupons(String id) async =>
      _map(await _client.getData('/rides/${Uri.encodeComponent(id)}/coupons'));
  Future<Map<String, dynamic>> chooseRideCoupon(
    String id,
    String? couponId, {
    String? couponCode,
  }) async => _map(
    await _client.patchData(
      '/rides/${Uri.encodeComponent(id)}/coupon',
      data: couponCode == null
          ? {'coupon_id': couponId}
          : {'coupon_code': couponCode},
    ),
  );
  Future<String?> checkoutPhone() => checkout.checkoutPhone(_client);
  Future<Map<String, dynamic>> riderRoute(String id) async =>
      _map(await _client.getData('${_trip(id)}/rider-route'));
  Future<void> availability(bool online) async {
    await _client.patchData(
      '/driver/availability',
      data: {'availability': online ? 'AVAILABLE' : 'OFFLINE'},
    );
  }

  Future<void> selectActiveVehicle(String vehicleId) async {
    await _client.patchData(
      '/driver/vehicles/${Uri.encodeComponent(vehicleId)}/active',
    );
  }

  Future<void> location(Map<String, dynamic> data) async {
    await _client.postData('/driver/location', data: data);
  }

  Future<String> accept(String id) async =>
      '${_map(await _client.postData('/driver/offers/${Uri.encodeComponent(id)}/accept'))['ride_id']}';
  Future<void> reject(String id) async {
    await _client.postData('/driver/offers/${Uri.encodeComponent(id)}/reject');
  }

  Future<void> arrive(String id) async {
    await _client.postData('${_driverTrip(id)}/arrive');
  }

  Future<void> start(String id, String code) async {
    await _client.postData('${_driverTrip(id)}/start', data: {'code': code});
  }

  Future<void> complete(String id) async {
    await _client.postData('${_driverTrip(id)}/complete');
  }

  Future<void> refreshCode(String id) async {
    await _client.postData('${_trip(id)}/start-code/refresh');
  }

  Future<void> collection(
    String id,
    String method,
    bool received,
    String? reason,
  ) async {
    await _client.postData(
      '${_driverTrip(id)}/collection',
      data: {'method': method, 'received': received, 'reason': ?reason},
    );
  }

  Future<Map<String, dynamic>> payment(String id, String method) async => _map(
    await _client.postData('${_trip(id)}/payment', data: {'method': method}),
  );
  Future<void> payWithWallet(String id) async {
    ApiResult.unwrap(
      await _client.postData(
        '/rides/${Uri.encodeComponent(id)}/payments/wallet',
      ),
    );
  }

  Future<Map<String, dynamic>> rideUpi(String id, {bool open = false}) async {
    final path = '/rides/${Uri.encodeComponent(id)}/payments/upi';
    return _map(await _client.postData(open ? path : '$path/check'));
  }

  Future<Map<String, dynamic>> navigation(
    String id,
    double latitude,
    double longitude,
  ) async => _map(
    await _client.getData(
      '${_driverTrip(id)}/navigation',
      queryParameters: {'latitude': latitude, 'longitude': longitude},
    ),
  );
  Future<List<Map<String, dynamic>>> messages(String id) async =>
      _maps(await _client.getData('${_trip(id)}/messages'));
  Future<void> sendMessage(String id, String text, String key) async {
    await _client.postData(
      '${_trip(id)}/messages',
      data: {'body': text, 'client_key': key},
    );
  }

  Future<String> contact(String id) async =>
      '${_map(await _client.postData('${_trip(id)}/contact-attempt'))['phone']}';
  Future<void> issue(
    String id,
    String kind,
    String reason, {
    String? reasonCode,
  }) async {
    await _client.postData(
      '${_trip(id)}/issues',
      data: {'kind': kind, 'reason': reason, 'reason_code': ?reasonCode},
    );
  }

  Future<void> dispute(String id, String reason) async {
    await _client.postData('${_trip(id)}/dispute', data: {'reason': reason});
  }
}
