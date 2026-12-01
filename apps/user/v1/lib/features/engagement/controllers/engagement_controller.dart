import 'package:geolocator/geolocator.dart';
import 'package:user/core/state/feature_controller.dart';
import 'package:user/features/engagement/models/engagement.dart';
import 'package:user/features/engagement/repositories/engagement_repository.dart';

class HomeEngagementController extends FeatureController {
  final EngagementRepository repository;
  HomeEngagementController(this.repository);

  StreakStats? stats;
  List<PromotionalOffer> offers = const [];
  OfferLocation? _location;
  DateTime? _lastRequest;
  bool get needsRefresh =>
      _lastRequest == null ||
      DateTime.now().difference(_lastRequest!) >= const Duration(minutes: 1);
  int _request = 0;
  Future<void>? _deviceRefresh;

  Future<void> refreshFromDevice({bool force = false}) => _deviceRefresh ??=
      _refreshFromDevice(force).whenComplete(() => _deviceRefresh = null);

  Future<void> _refreshFromDevice(bool force) async {
    OfferLocation? location;
    try {
      final permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.always ||
          permission == LocationPermission.whileInUse) {
        final position = await Geolocator.getCurrentPosition(
          locationSettings: const LocationSettings(
            timeLimit: Duration(seconds: 6),
          ),
        );
        location = (latitude: position.latitude, longitude: position.longitude);
      }
    } catch (_) {
      // Unrestricted offers remain available without a current location fix.
    }
    await refresh(location: location, force: force);
  }

  Future<void> refresh({OfferLocation? location, bool force = false}) async {
    if (isDisposed) return;
    final now = DateTime.now();
    final last = _location;
    final changedLocation = (last == null) != (location == null);
    final moved =
        last != null &&
        location != null &&
        ((last.latitude - location.latitude).abs() >= .0005 ||
            (last.longitude - location.longitude).abs() >= .0005);
    if (!force &&
        _lastRequest != null &&
        !changedLocation &&
        (!moved ||
            now.difference(_lastRequest!) < const Duration(seconds: 10))) {
      return;
    }
    _location = location;
    _lastRequest = now;
    final request = ++_request;
    if (changedLocation || moved) {
      update(
        () => offers = offers.where((offer) => !offer.locationBased).toList(),
      );
    }
    try {
      final data = await repository.home(location);
      if (request != _request) return;
      update(() {
        stats = data.stats;
        offers = data.offers;
      });
    } catch (_) {
      if (request != _request) return;
      update(() {
        offers = const [];
      });
    }
  }
}

class LeaderboardController extends FeatureController {
  final EngagementRepository repository;
  LeaderboardController(this.repository);

  StreakPeriod period = StreakPeriod.weekly;
  Leaderboard? board;
  List<LeaderboardRow> rows = const [];
  Object? error;
  bool loading = false;
  bool retryMore = false;
  int _page = 0, _request = 0;
  final _firstPages =
      <StreakPeriod, ({Leaderboard board, DateTime loadedAt})>{};

  Future<void> load({StreakPeriod? filter, bool more = false}) async {
    if (isDisposed || (more && (loading || board?.hasMore != true))) return;
    final nextPeriod = filter ?? period;
    final page = more ? _page + 1 : 1;
    final request = ++_request;
    final cached = _firstPages[nextPeriod];
    if (nextPeriod != period &&
        cached != null &&
        DateTime.now().difference(cached.loadedAt) <
            const Duration(minutes: 1)) {
      update(() {
        period = nextPeriod;
        board = cached.board;
        rows = cached.board.rows;
        _page = 1;
        error = null;
        loading = false;
      });
      return;
    }
    update(() {
      if (nextPeriod != period) {
        period = nextPeriod;
        board = null;
        rows = const [];
      }
      loading = true;
      error = null;
    });
    try {
      final result = await repository.standings(nextPeriod, page);
      if (request != _request) return;
      update(() {
        if (!more) {
          _firstPages[nextPeriod] = (board: result, loadedAt: DateTime.now());
        }
        board = result;
        rows = more ? [...rows, ...result.rows] : result.rows;
        _page = page;
        loading = false;
      });
    } catch (failure) {
      if (request != _request) return;
      update(() {
        error = failure;
        retryMore = more;
        loading = false;
      });
    }
  }
}
