import 'package:user/core/state/feature_controller.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/features/user_app/user_app.repo.dart';

/// Owns feature records, query state and asynchronous loading independently of its view.
class SupportController extends FeatureController {
  SupportController(this.repository);
  String? notice;
  final UserAppRepository repository;
  List<Map<String, dynamic>> tickets = const [];
  Object? error;
  bool loading = true;
  bool loadingMore = false;
  bool hasMore = false;
  bool _refreshing = false;
  int _page = 1;
  int _generation = 0;

  Future<void> load({bool preserve = false, bool more = false}) async {
    if (isDisposed ||
        (more && (loading || _refreshing || loadingMore || !hasMore))) {
      return;
    }
    final generation = ++_generation;
    final page = more ? _page + 1 : 1;
    _refreshing = !more;
    update(() {
      loadingMore = more;
      if (!preserve && !more) loading = true;
    });
    try {
      final rows = await repository.supportTickets(page: page);
      if (isDisposed || generation != _generation) return;
      final seen = more
          ? tickets.map((ticket) => ticket['id']).toSet()
          : <Object?>{};
      final active = rows
          .where((ticket) {
            final status = ticket['status'];
            return status != 'RESOLVED' &&
                status != 'CLOSED' &&
                seen.add(ticket['id']);
          })
          .toList(growable: false);
      update(() {
        tickets = more ? [...tickets, ...active] : active;
        _page = page;
        hasMore =
            rows.length == 50 && page < 1000 && (!more || active.isNotEmpty);
        error = null;
      });
    } catch (error) {
      if (isDisposed || generation != _generation) return;
      if ((preserve || more) && tickets.isNotEmpty) {
        notice = ApiResult.errorMessage(error);
      } else {
        update(() => this.error = error);
      }
    } finally {
      if (!isDisposed && generation == _generation) {
        update(() {
          _refreshing = false;
          loading = false;
          loadingMore = false;
        });
      }
    }
  }
}
