import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/features/rides/ride_display.dart' show rideMoney;
import 'package:user/features/driver_operations/controllers/trip_actions_controller.dart';
import 'package:user/features/rides/widgets/rider_flow_components.dart';
import 'package:user/components/ui/glass_dropdown.dart';
import 'package:user/components/ui/liquid_glass.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:user/components/ui/app_page.dart';
import 'package:user/core/color.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/core/routes.dart';
import 'package:user/features/support/models/support_entry_point.dart';
import 'package:user/features/support/widgets/context_support_action.dart';
import 'package:user/features/support/widgets/support_mascot.dart';
import 'package:user/features/driver_operations/driver_operations.repo.dart';
import 'package:user/features/driver_operations/widgets/driver_glass.dart';
import 'package:user/features/driver_operations/pages/trip_start_qr_scanner_page.dart';
import 'package:user/features/settings/pages/wallet_add_money_page.dart';

class TripActionsPanel extends StatefulWidget {
  final String rideId;
  final Map<String, dynamic>? externalContext;
  final Future<void> Function() onChanged;
  final Future<void> Function()? confirmRider;
  final Future<void> Function()? cancelRide;
  final DriverOperationsRepository? repository;
  final bool contactsOnly, hideContacts;
  final bool showSupport;
  final bool hideCompletedPayment, compactRiderPayment;
  final bool driverCollectionSlider;
  const TripActionsPanel({
    super.key,
    required this.rideId,
    required this.onChanged,
    this.externalContext,
    this.confirmRider,
    this.cancelRide,
    this.repository,
    this.contactsOnly = false,
    this.showSupport = true,
    this.hideCompletedPayment = false,
    this.compactRiderPayment = false,
    this.driverCollectionSlider = false,
    this.hideContacts = false,
  });
  @override
  State<TripActionsPanel> createState() => _TripActionsPanelState();
}

class _TripActionsPanelState extends State<TripActionsPanel> {
  Future<void> _openSupport(bool driver) => openSupportRequest(
    context,
    entryPoint: driver
        ? SupportEntryPoint.driverTrip
        : SupportEntryPoint.riderTrip,
    rideId: widget.rideId,
  );

  late final _controller = TripActionsController(
    widget.repository ?? DriverOperationsRepository(),
    widget.rideId,
  )..addListener(_controllerChanged);
  void _controllerChanged() {
    if (mounted) setState(() {});
  }

  DriverOperationsRepository get _repo => _controller.repo;
  final _code = TextEditingController();
  Map<String, dynamic>? get _data => _controller.data;
  Timer? _poll;
  Completer<void>? get _readDone => _controller.readDone;
  String? get _error => _controller.error;
  bool get _busy => _controller.busy;
  set _busy(bool value) => _controller.busy = value;
  String? get _method => _controller.method;
  set _method(String? value) => _controller.method = value;
  @override
  void initState() {
    super.initState();
    if (widget.externalContext == null) {
      unawaited(_load());
      _poll = Timer.periodic(const Duration(seconds: 5), (_) {
        if (!_busy &&
            ModalRoute.of(context)?.isCurrent == true &&
            WidgetsBinding.instance.lifecycleState ==
                AppLifecycleState.resumed) {
          unawaited(_load());
        }
      });
    }
  }

  Future<void> _load() => _controller.load();

  Future<void> _addWalletMoney() async {
    await showWalletAddMoney(context);
    if (!mounted) return;
    if (widget.externalContext == null) await _load();
    if (mounted) await widget.onChanged();
  }

  Future<void> _scanAndStart() async {
    if (_busy) return;
    final code = await TripStartQrScannerPage.scan(context);
    if (!mounted || code == null) return;
    await _run(() => _repo.start(widget.rideId, code));
  }

  Future<void> _run(Future<void> Function() action) async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      await _readDone?.future;
      if (!mounted) return;
      await action();
      if (!mounted) return;
      if (widget.externalContext == null) await _load();
      await widget.onChanged();
    } catch (e) {
      if (mounted) {
        showAppError(context, ApiResult.errorMessage(e));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<String?> _reason(String title) async {
    final input = TextEditingController();
    final value = await showDialog<String>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => LiquidGlassDialog(
          title: Text(title),
          content: TextField(
            controller: input,
            minLines: 2,
            maxLines: 5,
            maxLength: 1000,
            onChanged: (_) => setDialogState(() {}),
            decoration: const InputDecoration(
              labelText: 'Reason (at least 5 characters)',
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Cancel'),
            ),
            if (input.text.trim().length >= 5)
              TextButton(
                onPressed: () => Navigator.pop(ctx, input.text.trim()),
                child: const Text('Submit'),
              ),
          ],
        ),
      ),
    );
    input.dispose();
    return value;
  }

  Future<void> _call() async {
    await _run(() async {
      final phone = await _repo.contact(widget.rideId);
      if (!mounted) return;
      if (!await launchUrl(Uri(scheme: 'tel', path: phone))) {
        throw StateError(
          'Calling could not be opened. Use trip chat or Support.',
        );
      }
    });
  }

  Future<void> _payUpi() async {
    await _run(() async {
      final data = await _repo.payment(widget.rideId, 'UPI');
      if (!mounted) return;
      final payment = data['payment'] as Map? ?? {};
      if (!['PENDING', 'FAILED'].contains(payment['status'])) {
        throw StateError(
          'This payment has already changed. Refresh the ride and check its receipt before paying.',
        );
      }
      final handle = payment['recipient_upi'];
      if (handle == null) {
        throw StateError('No approved driver UPI is available.');
      }
      final uri = Uri(
        scheme: 'upi',
        host: 'pay',
        queryParameters: {
          'pa': '$handle',
          'pn': '1More driver',
          'am': '${payment['amount']}',
          'cu': 'INR',
          'tn': 'Ride ${widget.rideId}',
        },
      );
      if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) {
        throw StateError(
          'No UPI app could be opened. Payment remains pending.',
        );
      }
    });
  }

  Future<void> _payReviewedCharge() async {
    await _run(() async {
      // Read the approved obligation again before opening a payment app.
      final data = await _repo.context(widget.rideId);
      if (!mounted) return;
      final review = data['review'] as Map?;
      final handle = data['review_payment_upi'];
      if (review?['status'] != 'APPROVED' || handle == null) {
        throw StateError(
          'This charge has changed. Refresh the trip before paying.',
        );
      }
      final uri = Uri(
        scheme: 'upi',
        host: 'pay',
        queryParameters: {
          'pa': '$handle',
          'pn': '1More driver',
          'am': '${review!['fee_amount']}',
          'cu': 'INR',
          'tn': 'Reviewed trip charge ${widget.rideId}',
        },
      );
      if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) {
        throw StateError(
          'No UPI app could be opened. The charge remains pending.',
        );
      }
    });
  }

  @override
  void dispose() {
    _controller.removeListener(_controllerChanged);
    _controller.dispose();
    _poll?.cancel();
    _code.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final data = widget.externalContext ?? _data;
    if (data == null) {
      return AppCard(
        child: _error != null
            ? AppErrorNotice(
                message: _error,
                child: TextButton(onPressed: _load, child: const Text('Retry')),
              )
            : const DriverListSkeleton(rows: 2),
      );
    }
    final status = '${data['status']}';
    final driver = data['is_driver'] == true;
    final compactPayment =
        widget.compactRiderPayment && !driver && status == 'COMPLETED';
    final active =
        (status == 'COMPLETED' &&
            [
              null,
              'PENDING',
              'FAILED',
            ].contains((data['payment'] as Map?)?['status'])) ||
        [
          'DRIVER_ASSIGNED',
          'DRIVER_ARRIVING',
          'DRIVER_WAITING',
          'IN_PROGRESS',
        ].contains(status);
    if (widget.contactsOnly) {
      return Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              SolidIconButton(
                dark: true,
                icon: Icons.phone_outlined,
                tooltip: driver ? 'Call passenger' : 'Call driver',
                onPressed: _busy || !active ? null : _call,
              ),
              const SizedBox(width: 6),
              SolidIconButton(
                dark: true,
                icon: Icons.chat_bubble_outline,
                tooltip: driver ? 'Chat with passenger' : 'Chat with driver',
                onPressed: !active
                    ? null
                    : () => Navigator.pushNamed(
                        context,
                        AppRoutes.tripChat,
                        arguments: widget.rideId,
                      ),
              ),
              if (widget.showSupport) ...[
                const SizedBox(width: 6),
                SolidIconButton(
                  dark: true,
                  icon: Icons.help_outline_rounded,
                  iconContent: const SupportMascot(size: 20),
                  tooltip: 'Ride support',
                  onPressed: () => _openSupport(driver),
                ),
              ],
            ],
          ),
          if (_error != null) AppErrorNotice(message: _error),
        ],
      );
    }
    final start = data['start'] as Map? ?? {};
    final payment = data['payment'] as Map? ?? {};
    final paymentStatus = payment['status'];
    final walletSelected = data['wallet_payment_selected'] == true;
    final collectionLocked =
        data['direct_collection_allowed'] == false ||
        ![null, 'PENDING', 'FAILED'].contains(paymentStatus);
    final options = data['payment_options'] as Map? ?? {};
    final availablePaise = int.tryParse('${options['wallet_available_paise']}');
    final fare = num.tryParse(
      '${payment['amount'] ?? (data['trip'] as Map?)?['final_fare']}',
    );
    final walletShort =
        availablePaise != null &&
        fare != null &&
        availablePaise < (fare * 100).round();
    final review = data['review'] as Map?;
    if (status == 'COMPLETED' &&
        widget.hideCompletedPayment &&
        review == null) {
      return const SizedBox.shrink();
    }
    final noShowAfter = DateTime.tryParse('${data['no_show_after']}');
    final canReportNoShow =
        noShowAfter != null &&
        !noShowAfter.isAfter(DateTime.now()) &&
        data['no_show_contact_attempted'] == true;
    final allowed = [
      if (options['cash'] == true) 'CASH',
      if (options['upi'] == true) 'UPI',
    ];
    final preferred =
        _method ?? payment['method'] ?? data['collection_preference'] ?? 'CASH';
    final selected = allowed.contains(preferred)
        ? '$preferred'
        : (allowed.isEmpty ? 'CASH' : allowed.first);
    if (widget.driverCollectionSlider && driver && status == 'COMPLETED') {
      return Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (_error != null)
            AppErrorNotice(
              message: _error,
              child: TextButton(onPressed: _load, child: const Text('Retry')),
            ),
          if (!collectionLocked && allowed.isNotEmpty) ...[
            Text(
              selected == 'UPI' ? 'Collect via direct UPI' : 'Collect cash',
              style: const TextStyle(color: RideTokens.muted),
            ),
            const SizedBox(height: 12),
            RideSwipeButton(
              enabled: !_busy,
              busy: _busy,
              label: 'Slide to confirm payment',
              onSwipe: () => _run(
                () => _repo.collection(widget.rideId, selected, true, null),
              ),
            ),
          ] else
            Text(
              walletSelected
                  ? 'Rider selected Wallet. Waiting for confirmation.'
                  : 'Waiting for payment confirmation.',
            ),
        ],
      );
    }
    return AppCard(
      padding: compactPayment ? const EdgeInsets.all(20) : null,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (_error != null)
            AppErrorNotice(
              message: _error,
              child: TextButton(onPressed: _load, child: const Text('Retry')),
            ),
          if (status == 'SEARCHING')
            Text(
              'Searching for drivers${data['search_radius_km'] == null ? '' : ' within ${data['search_radius_km']} km'}. The search expands while no driver accepts.',
            ),
          if (active &&
              !compactPayment &&
              data['driver_location_fresh'] == false)
            Text(
              driver
                  ? 'Your precise GPS has not reached the server recently. Refresh location and check permissions before continuing.'
                  : 'Driver location has not updated recently. Contact the driver or Support.',
            ),
          if (active && !compactPayment && !widget.hideContacts)
            Wrap(
              spacing: 8,
              children: [
                OutlinedButton.icon(
                  onPressed: _busy ? null : _call,
                  icon: const Icon(Icons.phone_outlined),
                  label: const Text('Call'),
                ),
                OutlinedButton.icon(
                  onPressed: () => Navigator.pushNamed(
                    context,
                    AppRoutes.tripChat,
                    arguments: widget.rideId,
                  ),
                  icon: const Icon(Icons.chat_bubble_outline),
                  label: const Text('Chat'),
                ),
                TextButton(
                  onPressed: () => _openSupport(driver),
                  child: const Text('Get help'),
                ),
              ],
            ),
          if (status == 'DRIVER_WAITING') ...[
            const SizedBox(height: 10),
            Text(
              driver ? 'Start verification' : 'Your trip start code',
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17),
            ),
            if (!driver && start['code'] != null)
              SelectableText(
                '${start['code']}',
                style: const TextStyle(
                  fontSize: 30,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 7,
                ),
              ),
            Text(
              driver
                  ? 'Ask the rider for the trip code after they confirm the driver and vehicle. Partner activation codes are separate.'
                  : 'Confirm the correct driver and vehicle before sharing this code. Both rider confirmation and driver code verification are required.',
            ),
            Text(
              'Rider confirmation: ${start['rider_confirmed'] == true ? 'Done' : 'Waiting'} · Driver code: ${start['driver_verified'] == true ? 'Done' : 'Waiting'}',
            ),
            if (driver && start['driver_verified'] != true) ...[
              OutlinedButton.icon(
                onPressed: _busy ? null : _scanAndStart,
                icon: const Icon(Icons.qr_code_scanner_rounded),
                label: const Text('Scan rider QR code'),
              ),
              TextField(
                controller: _code,
                keyboardType: TextInputType.number,
                inputFormatters: [
                  FilteringTextInputFormatter.digitsOnly,
                  LengthLimitingTextInputFormatter(6),
                ],
                decoration: const InputDecoration(
                  labelText: 'Six-digit code from rider',
                ),
              ),
              LiquidGlassButton(
                text: 'Verify trip code',
                icon: const Icon(Icons.password_rounded),
                busy: _busy,
                onPressed: _busy
                    ? null
                    : () => _run(() async {
                        if (_code.text.length != 6) {
                          throw StateError('Enter all six digits.');
                        }
                        await _repo.start(widget.rideId, _code.text);
                        _code.clear();
                      }),
              ),
            ],
            if (!driver &&
                start['code'] != null &&
                start['rider_confirmed'] != true)
              LiquidGlassButton(
                text: 'Confirm pickup and driver',
                icon: const Icon(Icons.verified_user_outlined),
                busy: _busy,
                onPressed: _busy
                    ? null
                    : () => _run(() async {
                        if (widget.confirmRider != null) {
                          await widget.confirmRider!();
                        }
                      }),
              ),
            if (!driver && start['code'] == null)
              OutlinedButton(
                onPressed: _busy
                    ? null
                    : () => _run(() => _repo.refreshCode(widget.rideId)),
                child: Text(
                  start['locked'] == true
                      ? 'Code locked · refresh after expiry'
                      : 'Request a fresh trip code',
                ),
              ),
          ],
          if (status == 'COMPLETED' && !widget.hideCompletedPayment) ...[
            Text(
              switch (paymentStatus) {
                'CAPTURED' => 'Payment received',
                'CANCELLED' => 'Fare waived',
                'REFUNDED' => 'Payment refunded',
                'PARTIALLY_REFUNDED' => 'Payment partially refunded',
                'AUTHORIZED' => 'Payment awaiting provider settlement',
                'REQUIRES_ACTION' => 'Payment requires action',
                _ => 'Payment pending',
              },
              style: TextStyle(
                fontWeight: compactPayment ? FontWeight.w600 : FontWeight.w800,
                fontSize: compactPayment ? 16 : 17,
                color: payment['status'] == 'CAPTURED'
                    ? AppColors.primaryGreen
                    : AppColors.textPrimary,
              ),
            ),
            if ([
                  'AUTHORIZED',
                  'REQUIRES_ACTION',
                  'REFUNDED',
                  'PARTIALLY_REFUNDED',
                ].contains(paymentStatus) ||
                (data['direct_collection_allowed'] == false &&
                    ['PENDING', 'FAILED'].contains(paymentStatus)))
              const Text(
                'This payment is already managed or resolved. Contact Support for any payment concern.',
              ),
            if (!collectionLocked) ...[
              if (compactPayment) ...[
                const SizedBox(height: 6),
                Text(
                  walletSelected
                      ? 'Confirm the Wallet payment or choose another method.'
                      : 'Select how you want to pay.',
                  style: const TextStyle(fontSize: 13, color: RideTokens.muted),
                ),
                if (allowed.isNotEmpty) const SizedBox(height: 14),
              ] else
                const Text(
                  'Pay the driver directly after the ride. Opening a UPI app does not confirm payment.',
                ),
              if (driver && allowed.isNotEmpty) ...[
                const SizedBox(height: 16),
                LiquidGlassDropdownFormField<String>(
                  key: ValueKey(selected),
                  initialValue: selected,
                  decoration: const InputDecoration(
                    labelText: 'Collection method',
                  ),
                  items: allowed
                      .map(
                        (m) => DropdownMenuItem(
                          value: m,
                          child: Text(m == 'UPI' ? 'Direct UPI' : 'Cash'),
                        ),
                      )
                      .toList(),
                  onChanged: _busy
                      ? null
                      : (v) => setState(() => _method = v ?? 'CASH'),
                ),
                const SizedBox(height: 16),
                LiquidGlassButton(
                  text: 'Confirm full fare received',
                  icon: const Icon(Icons.payments_outlined),
                  busy: _busy,
                  onPressed: _busy
                      ? null
                      : () => _run(() async {
                          final confirmed = await showDialog<bool>(
                            context: context,
                            builder: (ctx) => LiquidGlassDialog(
                              title: const Text('Confirm full fare received?'),
                              content: const Text(
                                'Confirm only after you have received the complete displayed fare. A rider screenshot alone is not proof of UPI receipt.',
                              ),
                              actions: [
                                TextButton(
                                  onPressed: () => Navigator.pop(ctx, false),
                                  child: const Text('Not yet'),
                                ),
                                TextButton(
                                  onPressed: () => Navigator.pop(ctx, true),
                                  child: const Text('Received'),
                                ),
                              ],
                            ),
                          );
                          if (confirmed == true) {
                            await _repo.collection(
                              widget.rideId,
                              selected,
                              true,
                              null,
                            );
                          }
                        }),
                ),
                OutlinedButton(
                  onPressed: _busy
                      ? null
                      : () => _run(() async {
                          final reason = await _reason('Report unpaid fare');
                          if (reason != null) {
                            await _repo.collection(
                              widget.rideId,
                              selected,
                              false,
                              reason,
                            );
                          }
                        }),
                  child: const Text('Report unpaid fare'),
                ),
              ],
              if (!driver) ...[
                if (options['wallet'] == true) ...[
                  if (availablePaise != null)
                    Text('Wallet balance · ${rideMoney(availablePaise / 100)}'),
                  const SizedBox(height: 8),
                  if (walletShort)
                    OutlinedButton(
                      onPressed: _busy ? null : _addWalletMoney,
                      child: const Text('Add money to Wallet'),
                    )
                  else
                    SolidButton(
                      text: walletSelected
                          ? 'Confirm Wallet payment'
                          : 'Pay with Wallet',
                      busy: _busy,
                      minHeight: 48,
                      onPressed: _busy
                          ? null
                          : () => _run(() async {
                              if (walletSelected) {
                                await _repo.payWithWallet(widget.rideId);
                              } else {
                                await _repo.payment(widget.rideId, 'WALLET');
                              }
                            }),
                    ),
                ],
                if (options['cash'] == true)
                  OutlinedButton(
                    style: compactPayment
                        ? OutlinedButton.styleFrom(
                            minimumSize: const Size.fromHeight(48),
                            shape: const StadiumBorder(),
                          )
                        : null,
                    onPressed: _busy
                        ? null
                        : () => _run(() async {
                            await _repo.payment(widget.rideId, 'CASH');
                          }),
                    child: const Text('Pay driver in cash'),
                  ),
                if (compactPayment &&
                    options['cash'] == true &&
                    options['upi'] == true)
                  const SizedBox(height: 8),
                if (options['upi'] == true)
                  if (compactPayment)
                    FilledButton.icon(
                      style: FilledButton.styleFrom(
                        backgroundColor: Colors.black,
                        foregroundColor: Colors.white,
                        minimumSize: const Size.fromHeight(48),
                        shape: const StadiumBorder(),
                      ),
                      onPressed: _busy ? null : _payUpi,
                      icon: const Icon(Icons.account_balance_wallet_outlined),
                      label: const Text('Pay driver via UPI'),
                    )
                  else
                    LiquidGlassButton(
                      text: 'Pay driver via UPI',
                      icon: const Icon(Icons.account_balance_wallet_outlined),
                      busy: _busy,
                      onPressed: _busy ? null : _payUpi,
                    ),
              ],
              if (allowed.isEmpty && (driver || options['wallet'] != true))
                const Text(
                  'No supported collection method is available. Contact Support.',
                ),
            ],
          ],
          if (active && status != 'IN_PROGRESS' && status != 'COMPLETED') ...[
            TextButton(
              onPressed: _busy
                  ? null
                  : () => _run(() async {
                      if (!driver && widget.cancelRide != null) {
                        await widget.cancelRide!();
                        return;
                      }
                      final reason = await _reason('Cancel this ride');
                      if (reason != null) {
                        await _repo.issue(
                          widget.rideId,
                          'CANCELLATION',
                          reason,
                        );
                      }
                    }),
              child: const Text('Cancel ride and provide reason'),
            ),
            if (driver && status == 'DRIVER_WAITING')
              TextButton(
                onPressed: _busy || !canReportNoShow
                    ? null
                    : () => _run(() async {
                        final reason = await _reason(
                          'Report passenger no-show',
                        );
                        if (reason != null) {
                          await _repo.issue(widget.rideId, 'NO_SHOW', reason);
                        }
                      }),
                child: const Text('Report passenger no-show'),
              ),
            if (driver && status == 'DRIVER_WAITING' && !canReportNoShow)
              const Text(
                'Wait for the free pickup period to end and try calling the passenger before reporting a no-show. Stay at pickup with precise GPS. If calling is unavailable, contact Support.',
              ),
          ],
          if (review != null) ...[
            const Divider(),
            Text(
              'Trip review · ${review['status']}',
              style: const TextStyle(fontWeight: FontWeight.w800),
            ),
            Text('${review['kind']} · ${rideMoney(review['fee_amount'])}'),
            Text('${review['reason']}'),
            const Text(
              'Proposed fees require review. They are never added to your next ride or collected by another driver.',
            ),
            if (review['resolution_note'] != null)
              Text('${review['resolution_note']}'),
            if (!driver &&
                review['status'] == 'APPROVED' &&
                data['review_payment_upi'] != null) ...[
              OutlinedButton(
                onPressed: _busy ? null : _payReviewedCharge,
                child: const Text('Pay reviewed charge to driver via UPI'),
              ),
              const Text(
                'Opening UPI does not confirm payment. Ask Support to verify receipt and record settlement.',
              ),
            ],
            if ([
              'REQUESTED',
              'APPROVED',
              'DISPUTED',
            ].contains(review['status']))
              TextButton(
                onPressed: _busy
                    ? null
                    : () => _run(() async {
                        final reason = await _reason('Dispute this review');
                        if (reason != null) {
                          await _repo.dispute(widget.rideId, reason);
                        }
                      }),
                child: const Text('Dispute charge'),
              ),
          ],
          if (_busy)
            const DriverNotice(
              icon: Icons.hourglass_top_rounded,
              message: 'Saving this trip update securely…',
            ),
        ],
      ),
    );
  }
}
