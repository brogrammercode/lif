import 'dart:convert';

import 'package:user/core/state/feature_controller.dart';

/// Owns feature records, query state and asynchronous loading independently of its view.
class SupportRequestController extends FeatureController {
  final _formKey = DateTime.now().microsecondsSinceEpoch;
  String? _lastPayload;
  int _attempt = 0;

  String requestKeyFor(Map<String, dynamic> payload) {
    final snapshot = jsonEncode(payload);
    if (_lastPayload != snapshot) {
      _lastPayload = snapshot;
      _attempt++;
    }
    return 'support-mobile-$_formKey-$_attempt';
  }

  String priority = 'NORMAL';
  bool sending = false;
  String? error;
}
