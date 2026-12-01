import 'package:user/core/state/feature_controller.dart';
import 'package:user/features/driver_operations/driver_operations.repo.dart';
import 'package:user/features/rides/ride_display.dart';

class CheckoutCouponController extends FeatureController {
  final DriverOperationsRepository repository;
  final String rideId;
  CheckoutCouponController(this.repository, this.rideId);

  Map<String, dynamic> _data = const {};
  bool busy = false;
  bool _loading = false;
  bool _reloadPending = false;
  int _version = 0;
  Map<String, dynamic> get applied => rideMap(_data['applied']);
  List<Map<String, dynamic>> get offers => rideMaps(_data['offers']);
  bool get editable => _data['editable'] == true && !busy;
  double? get payable => rideNumber(_data['payable_amount']);

  Future<void> load() async {
    if (isDisposed) return;
    if (_loading || busy) {
      _reloadPending = true;
      return;
    }
    _loading = true;
    _reloadPending = false;
    try {
      do {
        _reloadPending = false;
        final version = _version;
        try {
          final snapshot = await repository.rideCoupons(rideId);
          if (version == _version && !_reloadPending) {
            update(() => _data = snapshot);
          }
        } catch (_) {
          // Trip payment remains available if the optional coupons cannot load.
        }
      } while (_reloadPending && !isDisposed && !busy);
    } finally {
      _loading = false;
    }
  }

  Future<void> choose({String? id, String? code}) async {
    if (!editable || isDisposed) return;
    _version++;
    update(() => busy = true);
    try {
      final snapshot = await repository.chooseRideCoupon(
        rideId,
        id,
        couponCode: code?.trim().toUpperCase(),
      );
      update(() => _data = snapshot);
    } catch (_) {
      _reloadPending = true;
      rethrow;
    } finally {
      update(() => busy = false);
      if (_reloadPending) await load();
    }
  }
}
