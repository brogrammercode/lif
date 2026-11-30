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
    if (mounted) setState(() {});
  }

  UserAppRepository get _repository => _controller.repository;
  final TextEditingController _message = TextEditingController();
  final FocusNode _messageFocus = FocusNode();
  final ScrollController _conversationScroll = ScrollController();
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
  bool get _loading => _controller.loading;
  bool get _sending => _controller.sending;
  set _sending(bool value) => _controller.sending = value;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_initialized) return;
    final argument = ModalRoute.of(context)?.settings.arguments;
    _ticketId = widget.ticketId ?? (argument is String ? argument : '');
    _initialized = true;
    unawaited(_load());
    _poll = Timer.periodic(const Duration(seconds: 5), (_) {
      if (!mounted ||
          _reading > 0 ||
          _rating.isNotEmpty ||
          _sending ||
          _handingOff ||
          _ticket == null ||
          {'RESOLVED', 'CLOSED'}.contains(_ticket?['status']) ||
          WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed ||
          ModalRoute.of(context)?.isCurrent != true) {
        return;
      }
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

  Future<void> _requestAgent() async {
    if (_handingOff || _sending) return;
    setState(() => _handingOff = true);
    try {
      await _repository.requestSupportAgent(_ticketId);
      if (mounted) await _load(preserve: true);
    } catch (error) {
      if (mounted) showAppError(context, ApiResult.errorMessage(error));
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

  Future<void> _send() async {
    final body = _message.text.trim();
    if (_sending || _handingOff || body.isEmpty || body.length > 5000) return;
    setState(() => _sending = true);
    if (_conversationScroll.hasClients) _conversationScroll.jumpTo(0);
    try {
      if (_draftBody != body) {
        _draftBody = body;
        final nonce = Random.secure().nextInt(1 << 32);
        _draftKey = '${DateTime.now().microsecondsSinceEpoch}-$nonce';
      }
      await _repository.sendSupportMessage(
        _ticketId,
        body,
        requestKey: _draftKey,
      );
      _draftKey = null;
      _draftBody = null;
      if (!mounted) return;
      setState(() {
        _controller.awaitingSentMessageSnapshot = _controller.assistantActive;
        _message.clear();
      });
      _messageFocus.unfocus();
      await _load(preserve: true);
    } catch (error) {
      if (mounted) {
        showAppError(context, ApiResult.errorMessage(error));
      }
    } finally {
      if (mounted) setState(() => _sending = false);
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
    final messages = (ticket['messages'] as List? ?? const [])
        .whereType<Map>()
        .map((value) => Map<String, dynamic>.from(value))
        .toList();
    final status = '${ticket['status'] ?? 'OPEN'}';
    final thinking = _controller.assistantThinking;
    final fallbackOwnId =
        ticket['user_id'] ??
        (messages.isEmpty ? null : messages.first['author_id']);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 7),
          child: Row(
            children: [
              const Icon(
                Icons.support_agent_rounded,
                size: 17,
                color: RideTokens.muted,
              ),
              const SizedBox(width: 7),
              Expanded(
                child: Text(
                  status != 'OPEN'
                      ? '1More Support · ${readableEnum(status)}'
                      : '1More Support',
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
          child: RefreshIndicator(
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
                      final canRate =
                          id != null &&
                          (message['can_rate'] == true || kind == 'ASSISTANT');
                      return _SupportMessageBubble(
                        key: ValueKey(id),
                        message: message,
                        own: own,
                        feedback: !canRate
                            ? null
                            : _AnswerFeedback(
                                helpful: message['helpful'] as bool?,
                                onRate: _rating.contains(id) || _handingOff
                                    ? null
                                    : (helpful) => _rateAnswer(id, helpful),
                                onHandoff:
                                    ticket['routing'] == 'ASSISTANT' &&
                                        !{
                                          'RESOLVED',
                                          'CLOSED',
                                        }.contains(status) &&
                                        !_handingOff &&
                                        !_sending
                                    ? _requestAgent
                                    : null,
                                showHandoff:
                                    ticket['routing'] == 'ASSISTANT' &&
                                    !{'RESOLVED', 'CLOSED'}.contains(status),
                              ),
                      );
                    },
                  ),
          ),
        ),
        if (status != 'CLOSED')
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
                      enabled: !_sending && !_handingOff,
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
                  if (_message.text.trim().isNotEmpty)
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
  const _SupportMessageBubble({
    super.key,
    required this.message,
    required this.own,
    this.feedback,
    this.thinking = false,
  });

  @override
  Widget build(BuildContext context) {
    final assistant =
        message['sender_kind'] == 'ASSISTANT' ||
        (message['sender_kind'] == 'SYSTEM' && feedback != null);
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
                            : '1More Support',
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
                      if (feedback != null) ...[
                        const SizedBox(height: 4),
                        feedback!,
                      ],
                      if (!thinking) ...[
                        const SizedBox(height: 5),
                        Align(
                          alignment: Alignment.centerRight,
                          child: Text(
                            settingsDateTime(message['created_at']),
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
  final ValueChanged<bool>? onRate;
  final VoidCallback? onHandoff;
  final bool showHandoff;

  const _AnswerFeedback({
    required this.helpful,
    required this.onRate,
    required this.onHandoff,
    required this.showHandoff,
  });

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Wrap(
        spacing: 6,
        children: [
          for (final answer in [true, false])
            ChoiceChip(
              label: Text(answer ? 'Useful' : 'Not useful'),
              labelStyle: const TextStyle(fontSize: 12),
              visualDensity: VisualDensity.compact,
              selected: helpful == answer,
              onSelected: onRate == null ? null : (_) => onRate!(answer),
            ),
        ],
      ),
      if (helpful == false && showHandoff)
        ActionChip(
          avatar: const Icon(Icons.support_agent_rounded, size: 15),
          label: const Text('Talk to an agent'),
          labelStyle: const TextStyle(fontSize: 12),
          visualDensity: VisualDensity.compact,
          onPressed: onHandoff,
        ),
    ],
  );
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
