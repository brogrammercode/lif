import 'package:user/core/state/feature_controller.dart';

import 'package:user/core/network/api_result.dart';
import 'package:user/features/user_app/user_app.repo.dart';

/// Owns feature records, query state and asynchronous loading independently of its view.
class SupportTicketController extends FeatureController {
  SupportTicketController(this.repository);
  String? notice;
  final UserAppRepository repository;
  Map<String, dynamic>? ticket;
  Object? error;
  late String ticketId;
  bool loading = true;
  bool sending = false;
  Map<String, dynamic>? _optimisticMessage;
  bool _awaitingSentMessageSnapshot = false;
  int generation = 0;

  List<Map<String, dynamic>> get messages {
    final rows = (ticket?['messages'] as List? ?? const [])
        .whereType<Map>()
        .map((row) => Map<String, dynamic>.from(row))
        .toList();
    final pending = _optimisticMessage;
    if (pending != null && !rows.any((row) => row['id'] == pending['id'])) {
      rows.add(pending);
    }
    return rows;
  }

  bool get assistantActive =>
      ticket?['routing'] == 'ASSISTANT' &&
      !{'RESOLVED', 'CLOSED'}.contains(ticket?['status']);

  bool get assistantThinking =>
      assistantActive &&
      (sending ||
          _awaitingSentMessageSnapshot ||
          ticket?['assistant_pending'] == true);

  Future<void> sendMessage(String body, String? requestKey) async {
    update(() {
      sending = true;
      _optimisticMessage = {
        'id': 'pending-$requestKey',
        'sender_kind': 'USER',
        'body': body,
        'created_at': DateTime.now().toIso8601String(),
      };
    });
    try {
      final sent = await repository.sendSupportMessage(
        ticketId,
        body,
        requestKey: requestKey,
      );
      if (isDisposed) return;
      update(() {
        _awaitingSentMessageSnapshot = assistantActive;
        _optimisticMessage = {...sent, 'sender_kind': 'USER'};
      });
      await load(preserve: true);
    } catch (_) {
      if (!isDisposed) update(() => _optimisticMessage = null);
      rethrow;
    } finally {
      if (!isDisposed) update(() => sending = false);
    }
  }

  Future<void> rateAnswer(String messageId, bool helpful) async {
    await repository.rateSupportAnswer(ticketId, messageId, helpful);
    final previous = ticket;
    if (isDisposed || previous == null) return;
    final messages = previous['messages'] as List? ?? const [];
    update(() {
      ticket = {
        ...previous,
        'messages': [
          for (final message in messages)
            if (message is Map && message['id'] == messageId)
              {...message, 'helpful': helpful}
            else
              message,
        ],
      };
    });
  }

  Future<void> load({bool preserve = false}) async {
    final generation = ++this.generation;
    if (ticketId.isEmpty) {
      if (!isDisposed) {
        update(() {
          error = StateError('This support request is unavailable.');
          loading = false;
        });
      }
      return;
    }
    if (!preserve && !isDisposed) update(() => loading = true);
    try {
      final value = await repository.supportTicket(ticketId);
      if (isDisposed || generation != this.generation) return;
      update(() {
        ticket = value;
        if (_optimisticMessage != null &&
            (value['messages'] as List? ?? const []).any(
              (row) => row is Map && row['id'] == _optimisticMessage?['id'],
            )) {
          _optimisticMessage = null;
          _awaitingSentMessageSnapshot = false;
        }
        error = null;
        loading = false;
      });
    } catch (error) {
      if (isDisposed || generation != this.generation) return;
      if (preserve && ticket != null) {
        notice = ApiResult.errorMessage(error);
        return;
      }
      update(() {
        this.error = error;
        loading = false;
      });
    }
  }
}
