import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/components/ui/app_page.dart';
import 'package:user/components/ui/app_skeleton.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/settings/widgets/settings_secondary.dart';
import 'package:user/features/support/controllers/support_ticket_controller.dart';
import 'package:user/features/support/widgets/support_answer_cards.dart';
import 'package:user/features/user_app/user_app.repo.dart';

class SupportTicketPage extends StatefulWidget {
  final UserAppRepository? repository;
  final String? ticketId;
  const SupportTicketPage({super.key, this.repository, this.ticketId});

  @override
  State<SupportTicketPage> createState() => _SupportTicketPageState();
}

class _SupportTicketPageState extends State<SupportTicketPage> {
  late final _controller = SupportTicketController(
    widget.repository ??
        UserAppRepository(client: DataSourceScope.read(context)?.client),
  )..addListener(_controllerChanged);
  void _controllerChanged() {
    if (!mounted) return;
    final last = _controller.messages.lastOrNull;
    final latest = last?['id'];
    setState(() {
      if (latest != _latestMessage) {
        if (_nearLatest || _latestMessage == null) {
          _followLatest();
        } else if (last?['sender_kind'] != 'USER') {
          _preserveHistoryPosition();
          _newReply = true;
        }
        _latestMessage = latest;
      }
    });
    WidgetsBinding.instance.addPostFrameCallback((_) => _markAgentRead());
  }

  UserAppRepository get _repository => _controller.repository;
  final TextEditingController _message = TextEditingController();
  final FocusNode _messageFocus = FocusNode();
  final ScrollController _conversationScroll = ScrollController();
  Object? _latestMessage;
  bool _newReply = false;
  String? _lastSeenAgentMessage;
  bool _scrollScheduled = false;
  bool get _nearLatest =>
      !_conversationScroll.hasClients || _conversationScroll.offset <= 56;

  void _followLatest() {
    if (_newReply) setState(() => _newReply = false);
    if (_scrollScheduled) return;
    _scrollScheduled = true;
    final binding = WidgetsBinding.instance;
    binding.addPostFrameCallback((_) {
      if (!mounted || !_conversationScroll.hasClients) {
        _scrollScheduled = false;
        return;
      }
      final position = _conversationScroll.position;
      if (position.pixels == position.minScrollExtent) {
        _scrollScheduled = false;
        return;
      }
      position.jumpTo(position.minScrollExtent);
      // A reversed lazy list can correct its extent after laying out newly visible rows.
      binding.addPostFrameCallback((_) {
        _scrollScheduled = false;
        if (mounted &&
            _conversationScroll.hasClients &&
            position == _conversationScroll.position &&
            !position.isScrollingNotifier.value &&
            position.pixels != position.minScrollExtent) {
          position.jumpTo(position.minScrollExtent);
        }
      });
      binding.ensureVisualUpdate();
    });
  }

  void _onScroll() {
    if (_newReply && _nearLatest && mounted) setState(() => _newReply = false);
    _markAgentRead();
  }

  void _markAgentRead() {
    if (!mounted ||
        !_nearLatest ||
        _ticket?['routing'] != 'AGENT_ASSIGNED' ||
        (_ticket?['unread_count'] as num? ?? 0) <= 0 ||
        ModalRoute.of(context)?.isCurrent != true ||
        WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed) {
      return;
    }
    final id =
        _controller.messages.reversed
                .where((message) => message['sender_kind'] == 'AGENT')
                .firstOrNull?['id']
            as String?;
    if (id == null || _lastSeenAgentMessage == id) return;
    _lastSeenAgentMessage = id;
    unawaited(
      _repository
          .updateSupportState(_ticketId, 'READ', messageId: id)
          .catchError((Object _) {
            if (_lastSeenAgentMessage == id) _lastSeenAgentMessage = null;
          }),
    );
  }

  Future<void> _closeTicket({required bool confirm}) async {
    if (_handingOff || _sending) return;
    final body = _message.text.trim();
    final approved = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(confirm ? 'Close this ticket?' : 'Request closure?'),
        content: Text(
          confirm
              ? 'Your conversation will remain available to read.'
              : body.isEmpty
              ? 'Your closure request will appear in the conversation.'
              : 'Send your draft as the final message and request closure?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Keep open'),
          ),
          SolidButton(
            text: confirm ? 'Close ticket' : 'Send request',
            minHeight: 40,
            onPressed: () => Navigator.pop(context, true),
          ),
        ],
      ),
    );
    if (!mounted || approved != true) return;
    setState(() => _handingOff = true);
    try {
      await _repository.updateSupportState(
        _ticketId,
        confirm ? 'CONFIRM_CLOSE' : 'REQUEST_CLOSE',
        body: !confirm && body.isNotEmpty ? body : null,
      );
      if (!mounted) return;
      _message.clear();
      await _load(preserve: true);
      if (mounted) _followLatest();
    } catch (error) {
      if (mounted) showAppError(context, ApiResult.errorMessage(error));
    } finally {
      if (mounted) setState(() => _handingOff = false);
    }
  }

  void _preserveHistoryPosition() {
    if (!_conversationScroll.hasClients) return;
    final position = _conversationScroll.position;
    final extent = position.maxScrollExtent;
    final offset = position.pixels;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted ||
          !_conversationScroll.hasClients ||
          _scrollScheduled ||
          position != _conversationScroll.position ||
          position.isScrollingNotifier.value) {
        return;
      }
      final delta = position.maxScrollExtent - extent;
      if (delta.abs() > 0.5 && position.pixels == offset) {
        position.jumpTo(
          (offset + delta).clamp(
            position.minScrollExtent,
            position.maxScrollExtent,
          ),
        );
      }
    });
  }

  void _onComposerFocus() {
    if (_messageFocus.hasFocus && _nearLatest) _followLatest();
  }

  Map<String, dynamic>? get _ticket => _controller.ticket;
  Object? get _error => _controller.error;
  String get _ticketId => _controller.ticketId;
  set _ticketId(String value) => _controller.ticketId = value;
  bool _initialized = false;
  int _reading = 0;
  bool _handingOff = false;
  final _rating = <String>{};
  Timer? _poll;
  String? _draftKey;
  String? _draftBody;
  final _failedMessages = <({String body, String key})>[];
  bool get _loading => _controller.loading;
  bool get _sending => _controller.sending;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_initialized) return;
    final argument = ModalRoute.of(context)?.settings.arguments;
    _ticketId = widget.ticketId ?? (argument is String ? argument : '');
    _initialized = true;
    _conversationScroll.addListener(_onScroll);
    _messageFocus.addListener(_onComposerFocus);
    unawaited(_load());
    var elapsed = 0;
    _poll = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted ||
          _reading > 0 ||
          _rating.isNotEmpty ||
          _sending ||
          _handingOff ||
          _ticket == null ||
          _ticket?['status'] == 'CLOSED' ||
          WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed ||
          ModalRoute.of(context)?.isCurrent != true) {
        elapsed = 0;
        return;
      }
      final interval = _controller.assistantThinking
          ? 2
          : _ticket?['routing'] == 'AGENT_ASSIGNED' ||
                _ticket?['routing'] == 'AGENT_QUEUE'
          ? 3
          : 5;
      if (++elapsed < interval) return;
      elapsed = 0;
      unawaited(_load(preserve: true, quiet: true));
    });
  }

  Future<void> _load({bool preserve = false, bool quiet = false}) async {
    if (quiet && _reading > 0) return;
    _reading++;
    try {
      await _controller.load(preserve: preserve);
      final notice = _controller.notice;
      _controller.notice = null;
      if (!quiet && mounted && notice != null) {
        showAppError(context, notice);
      }
    } finally {
      _reading--;
    }
  }

  Future<void> _requestAgent(String id) async {
    if (_handingOff || _sending) return;
    setState(() => _handingOff = true);
    try {
      await _repository.requestSupportAgent(_ticketId, messageId: id);
      if (mounted) await _load(preserve: true);
    } catch (error) {
      if (mounted) {
        showAppError(context, ApiResult.errorMessage(error));
        await _load(preserve: true, quiet: true);
      }
    } finally {
      if (mounted) setState(() => _handingOff = false);
    }
  }

  Future<void> _rateAnswer(String id, bool helpful) async {
    if (_rating.contains(id)) return;
    setState(() => _rating.add(id));
    try {
      await _controller.rateAnswer(id, helpful);
    } catch (error) {
      if (mounted) showAppError(context, ApiResult.errorMessage(error));
    } finally {
      if (mounted) setState(() => _rating.remove(id));
    }
  }

  @override
  void dispose() {
    _poll?.cancel();
    _controller.removeListener(_controllerChanged);
    _controller.dispose();
    _message.dispose();
    _messageFocus.dispose();
    _conversationScroll.dispose();
    super.dispose();
  }

  Future<void> _send({bool retry = false}) async {
    final failed = retry ? _failedMessages.firstOrNull : null;
    final body = failed?.body ?? _message.text.trim();
    if (_sending || _handingOff || body.isEmpty || body.length > 5000) return;
    _followLatest();
    final key =
        failed?.key ??
        (_draftBody == body ? _draftKey : null) ??
        '${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1 << 32)}';
    setState(() {
      if (!retry) _message.clear();
      if (retry && failed != null) _failedMessages.removeAt(0);
      _draftBody = null;
      _draftKey = null;
    });
    try {
      await _controller.sendMessage(body, key);
    } catch (error) {
      if (mounted) {
        setState(() {
          if (_message.text.trim().isEmpty && _failedMessages.isEmpty) {
            _message.value = TextEditingValue(
              text: body,
              selection: TextSelection.collapsed(offset: body.length),
            );
            _draftBody = body;
            _draftKey = key;
          } else {
            _failedMessages.insert(0, (body: body, key: key));
          }
        });
        showAppError(context, ApiResult.errorMessage(error));
      }
    }
  }

  @override
  Widget build(BuildContext context) => SolidPage(
    title: '${_ticket?['subject'] ?? 'Support conversation'}',
    child: _body(),
  );

  Widget _body() {
    if (_loading && _ticket == null) return const _ConversationSkeleton();
    if (_error != null && _ticket == null) {
      return AppLoadError(
        message: ApiResult.errorMessage(_error!),
        onRetry: _load,
      );
    }
    final ticket = _ticket!;
    final messages = _controller.messages;
    final status = '${ticket['status'] ?? 'OPEN'}';
    final thinking = _controller.assistantThinking;
    final requestedBy = ticket['close_requested_by'];
    final composerOpen = status != 'CLOSED' && requestedBy == null;
    final hasReceipts = ticket['routing'] == 'AGENT_ASSIGNED';
    final latestAnswer =
        ticket['latest_answer_id'] ??
        messages.reversed
            .where(
              (message) =>
                  message['can_rate'] == true ||
                  message['sender_kind'] == 'ASSISTANT',
            )
            .firstOrNull?['id'];
    final agent = messages.reversed
        .where((message) => message['sender_kind'] == 'AGENT')
        .firstOrNull;
    final agentName = agent?['agent_name'] as String?;
    final waiting =
        ticket['routing'] == 'AGENT_QUEUE' ||
        (ticket['routing'] == 'AGENT_ASSIGNED' && agent == null);
    final fallbackOwnId =
        ticket['user_id'] ??
        (messages.isEmpty ? null : messages.first['author_id']);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 7),
          child: Row(
            children: [
              if (agentName != null)
                _SupportAvatar(
                  name: agentName,
                  photo: agent?['agent_avatar_url'] as String?,
                )
              else
                const Icon(
                  Icons.support_agent_rounded,
                  size: 17,
                  color: RideTokens.muted,
                ),
              const SizedBox(width: 7),
              Expanded(
                child: Text(
                  waiting
                      ? 'Waiting for a support agent'
                      : agentName ??
                            (status != 'OPEN'
                                ? '1More Support · ${readableEnum(status)}'
                                : '1More Support'),
                  style: const TextStyle(fontSize: 12, color: RideTokens.muted),
                ),
              ),
              Text(
                settingsDateTime(ticket['created_at']),
                style: const TextStyle(fontSize: 11, color: RideTokens.muted),
              ),
            ],
          ),
        ),
        Expanded(
          child: Stack(
            fit: StackFit.expand,
            children: [
              RefreshIndicator(
                onRefresh: () => _load(preserve: true),
                color: RideTokens.accent,
                child: messages.isEmpty && !thinking
                    ? ListView(
                        physics: const AlwaysScrollableScrollPhysics(),
                        padding: const EdgeInsets.symmetric(horizontal: 16),
                        children: const [
                          SizedBox(height: 30),
                          Text(
                            'Your support conversation will appear here.',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: RideTokens.muted),
                          ),
                        ],
                      )
                    : ListView.builder(
                        controller: _conversationScroll,
                        reverse: true,
                        physics: const AlwaysScrollableScrollPhysics(),
                        padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                        itemCount: messages.length + (thinking ? 1 : 0),
                        itemBuilder: (context, index) {
                          if (thinking && index == 0) {
                            return const _SupportMessageBubble(
                              key: ValueKey('assistant-thinking'),
                              message: {'sender_kind': 'ASSISTANT'},
                              own: false,
                              thinking: true,
                            );
                          }
                          final message =
                              messages[messages.length -
                                  1 -
                                  index +
                                  (thinking ? 1 : 0)];
                          final kind = message['sender_kind'];
                          final own = kind == null
                              ? fallbackOwnId != null &&
                                    message['author_id'] == fallbackOwnId
                              : kind == 'USER';
                          final id = message['id'] as String?;
                          final hasActions =
                              id != null &&
                              id == latestAnswer &&
                              composerOpen &&
                              _controller.assistantActive;
                          return _SupportMessageBubble(
                            key: ValueKey(id),
                            message: message,
                            own: own,
                            receipt:
                                hasReceipts &&
                                    (own || kind == 'AGENT') &&
                                    id?.startsWith('pending-') != true
                                ? _receiptLabel(
                                    message['created_at'],
                                    ticket[own
                                        ? 'agent_read_at'
                                        : 'customer_read_at'],
                                  )
                                : null,
                            feedback: !hasActions
                                ? null
                                : _AnswerFeedback(
                                    helpful: message['helpful'] as bool?,
                                    onRate:
                                        _rating.contains(id) ||
                                            _handingOff ||
                                            message['helpful'] == true
                                        ? null
                                        : () => _rateAnswer(id, true),
                                    onHandoff: _handingOff || _sending
                                        ? null
                                        : () => _requestAgent(id),
                                  ),
                          );
                        },
                      ),
              ),
              if (_newReply)
                Positioned(
                  bottom: 8,
                  left: 0,
                  right: 0,
                  child: Center(
                    child: Semantics(
                      liveRegion: true,
                      child: ActionChip(
                        label: const Text('New reply'),
                        onPressed: _followLatest,
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
        if (requestedBy == 'AGENT')
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
            child: SolidButton(
              text: 'Close ticket',
              busy: _handingOff,
              onPressed: () => _closeTicket(confirm: true),
            ),
          ),
        if (requestedBy == 'USER')
          const Padding(
            padding: EdgeInsets.all(12),
            child: Text(
              'Waiting for support to close this ticket.',
              style: TextStyle(color: RideTokens.muted, fontSize: 12),
            ),
          ),
        if (composerOpen)
          Align(
            alignment: Alignment.centerRight,
            child: Padding(
              padding: const EdgeInsets.only(right: 16),
              child: ActionChip(
                label: const Text('Request closure'),
                onPressed: _sending || _handingOff
                    ? null
                    : () => _closeTicket(confirm: false),
              ),
            ),
          ),
        if (composerOpen && _failedMessages.isNotEmpty)
          ActionChip(
            label: const Text('Retry message'),
            onPressed: _sending || _handingOff
                ? null
                : () => _send(retry: true),
          ),
        if (composerOpen)
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(14, 6, 14, 10),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _message,
                      focusNode: _messageFocus,
                      minLines: 1,
                      maxLines: 4,
                      maxLength: 5000,
                      textCapitalization: TextCapitalization.sentences,
                      decoration: InputDecoration(
                        hintText: 'Write a message…',
                        counterText: '',
                        filled: true,
                        fillColor: const Color(0xFFF5F5F5),
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 12,
                        ),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(24),
                          borderSide: BorderSide.none,
                        ),
                      ),
                      onChanged: (_) => setState(() {}),
                      onSubmitted: (_) => _send(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  if (_sending || _message.text.trim().isNotEmpty)
                    Tooltip(
                      message: 'Send reply',
                      child: SizedBox(
                        width: 48,
                        height: 48,
                        child: FilledButton(
                          onPressed: _sending || _handingOff ? null : _send,
                          style: FilledButton.styleFrom(
                            backgroundColor: RideTokens.accent,
                            foregroundColor: Colors.white,
                            padding: EdgeInsets.zero,
                            shape: const CircleBorder(),
                          ),
                          child: _sending
                              ? const SizedBox.square(
                                  dimension: 19,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                    color: Colors.white,
                                  ),
                                )
                              : const Icon(Icons.send_rounded, size: 20),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _SupportMessageBubble extends StatelessWidget {
  final Map<String, dynamic> message;
  final bool own;
  final Widget? feedback;
  final bool thinking;
  final String? receipt;
  const _SupportMessageBubble({
    super.key,
    required this.message,
    required this.own,
    this.feedback,
    this.thinking = false,
    this.receipt,
  });

  @override
  Widget build(BuildContext context) {
    final assistant =
        message['sender_kind'] == 'ASSISTANT' ||
        (message['sender_kind'] == 'SYSTEM' && message['can_rate'] == true);
    final agent = message['sender_kind'] == 'AGENT';
    final agentName = message['agent_name'] as String?;
    return Align(
      alignment: own ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: MediaQuery.sizeOf(context).width * .78,
        ),
        child: Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Row(
            mainAxisAlignment: own
                ? MainAxisAlignment.end
                : MainAxisAlignment.start,
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              if (!own) ...[
                if (agent)
                  _SupportAvatar(
                    name: agentName,
                    photo: message['agent_avatar_url'] as String?,
                  )
                else
                  CircleAvatar(
                    radius: 11,
                    backgroundColor: assistant
                        ? const Color(0xFFECEFFF)
                        : const Color(0xFFF0F1F3),
                    child: Icon(
                      Icons.support_agent_rounded,
                      size: 14,
                      color: assistant ? RideTokens.accent : RideTokens.ink,
                    ),
                  ),
                const SizedBox(width: 7),
              ],
              Flexible(
                child: Container(
                  padding: const EdgeInsets.fromLTRB(13, 10, 13, 8),
                  decoration: BoxDecoration(
                    color: own
                        ? const Color(0xFF1688F8)
                        : const Color(0xFFF3F3F3),
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        own
                            ? 'You'
                            : assistant
                            ? '1More Assistant'
                            : agentName ?? '1More Support',
                        style: TextStyle(
                          color: own ? Colors.white70 : RideTokens.muted,
                          fontSize: 10,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      const SizedBox(height: 4),
                      if (thinking)
                        const _AssistantThinking()
                      else
                        Text(
                          '${message['body'] ?? ''}',
                          style: TextStyle(
                            color: own ? Colors.white : RideTokens.ink,
                            fontSize: 14,
                            height: 1.4,
                          ),
                        ),
                      if (message['answer_payload'] case final Map payload)
                        SupportAnswerCards(payload: payload),
                      if (feedback != null) ...[
                        const SizedBox(height: 4),
                        feedback!,
                      ],
                      if (!thinking) ...[
                        const SizedBox(height: 5),
                        Align(
                          alignment: Alignment.centerRight,
                          child: Text(
                            [
                              settingsDateTime(message['created_at']),
                              ?receipt,
                            ].join(' · '),
                            style: TextStyle(
                              color: own ? Colors.white70 : RideTokens.muted,
                              fontSize: 10,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

String? _receiptLabel(Object? sentAt, Object? readAt) {
  final sent = DateTime.tryParse('$sentAt');
  if (sent == null) return null;
  final read = DateTime.tryParse('$readAt');
  return read != null && !sent.isAfter(read) ? 'Read' : 'Unread';
}

class _AssistantThinking extends StatefulWidget {
  const _AssistantThinking();

  @override
  State<_AssistantThinking> createState() => _AssistantThinkingState();
}

class _AssistantThinkingState extends State<_AssistantThinking>
    with SingleTickerProviderStateMixin {
  late final _motion = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1200),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _motion.reset();
    } else if (!_motion.isAnimating) {
      _motion.repeat();
    }
  }

  @override
  void dispose() {
    _motion.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Wrap(
      spacing: 8,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        const Text(
          'Thinking',
          style: TextStyle(fontSize: 13, color: RideTokens.ink),
        ),
        ExcludeSemantics(
          child: AnimatedBuilder(
            animation: _motion,
            builder: (context, child) => Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                for (var i = 0; i < 3; i++)
                  Container(
                    width: 5,
                    height: 5,
                    margin: const EdgeInsets.symmetric(horizontal: 2),
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: RideTokens.accent.withValues(
                        alpha:
                            .45 +
                            .55 *
                                (1 + cos(2 * pi * (_motion.value - i / 3))) /
                                2,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
    ),
  );
}

class _AnswerFeedback extends StatelessWidget {
  final bool? helpful;
  final VoidCallback? onRate;
  final VoidCallback? onHandoff;

  const _AnswerFeedback({
    required this.helpful,
    required this.onRate,
    required this.onHandoff,
  });

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: 6,
    children: [
      ChoiceChip(
        label: const Text('This helped'),
        labelStyle: const TextStyle(fontSize: 12),
        visualDensity: VisualDensity.compact,
        selected: helpful == true,
        onSelected: onRate == null ? null : (_) => onRate!(),
      ),
      ActionChip(
        label: const Text('Talk to an agent'),
        labelStyle: const TextStyle(fontSize: 12),
        visualDensity: VisualDensity.compact,
        onPressed: onHandoff,
      ),
    ],
  );
}

class _SupportAvatar extends StatelessWidget {
  const _SupportAvatar({required this.name, required this.photo});

  final String? name;
  final String? photo;

  @override
  Widget build(BuildContext context) {
    final uri = Uri.tryParse(photo ?? '');
    final initials = (name ?? '')
        .trim()
        .split(RegExp(r'\s+'))
        .where((part) => part.isNotEmpty)
        .take(2)
        .map((part) => part.characters.first)
        .join()
        .toUpperCase();
    return CircleAvatar(
      radius: 12,
      backgroundColor: const Color(0xFFF0F1F3),
      foregroundImage: uri?.scheme == 'https' && uri?.hasAuthority == true
          ? NetworkImage(uri.toString())
          : null,
      child: initials.isEmpty
          ? const Icon(Icons.support_agent_rounded, size: 14)
          : Text(
              initials,
              style: const TextStyle(
                fontSize: 9,
                fontWeight: FontWeight.w500,
                color: RideTokens.ink,
              ),
            ),
    );
  }
}

class _ConversationSkeleton extends StatelessWidget {
  const _ConversationSkeleton();

  @override
  Widget build(BuildContext context) => AppSkeleton(
    label: 'Loading support conversation',
    child: Padding(
      padding: const EdgeInsets.all(18),
      child: Column(
        children: [
          const SkeletonBox(width: 140, height: 15),
          const SizedBox(height: 24),
          const Align(
            alignment: Alignment.centerLeft,
            child: SkeletonBox(width: 230, height: 76),
          ),
          const SizedBox(height: 14),
          const Align(
            alignment: Alignment.centerRight,
            child: SkeletonBox(width: 220, height: 66),
          ),
        ],
      ),
    ),
  );
}
