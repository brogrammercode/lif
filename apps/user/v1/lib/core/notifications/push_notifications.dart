import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:user/core/network/dio_client.dart';

class PushNotifications with WidgetsBindingObserver {
  PushNotifications._();

  static final instance = PushNotifications._();
  static const _native = MethodChannel('onemore/notifications');
  static const _path = '/me/notifications/device';
  String? _token;
  bool _started = false;
  bool _syncing = false;
  bool _requestedPermission = false;
  bool _canRegister = false;
  String? _accountId;
  Future<void> _updates = Future.value();

  String? get _platform => kIsWeb
      ? null
      : switch (defaultTargetPlatform) {
          TargetPlatform.android => 'android',
          TargetPlatform.iOS => 'ios',
          _ => null,
        };

  bool get _available => _platform != null && Firebase.apps.isNotEmpty;

  void signedIn(String accountId) {
    if (!_available) return;
    _accountId = accountId;
    unawaited(_synchronize(accountId));
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final account = _accountId;
    if (state == AppLifecycleState.resumed && account != null) {
      unawaited(_synchronize(account));
    }
  }

  Future<void> _synchronize(String accountId) async {
    if (_syncing) return;
    _syncing = true;
    try {
      final messaging = FirebaseMessaging.instance;
      if (!_started) {
        _started = true;
        WidgetsBinding.instance.addObserver(this);
        FirebaseMessaging.onMessage.listen((message) {
          if (_platform == 'android') unawaited(_present(message));
        });
        messaging.onTokenRefresh.listen((token) {
          final account = _accountId;
          if (account != null && _canRegister) {
            unawaited(_register(account, token));
          }
        });
      }
      final permission = _requestedPermission
          ? await messaging.getNotificationSettings()
          : await messaging.requestPermission();
      _requestedPermission = true;
      _canRegister =
          permission.authorizationStatus == AuthorizationStatus.authorized ||
          permission.authorizationStatus == AuthorizationStatus.provisional;
      if (!_canRegister) return;
      if (_platform == 'ios') {
        await messaging.setForegroundNotificationPresentationOptions(
          alert: true,
          badge: true,
          sound: true,
        );
        if (await messaging.getAPNSToken() == null) return;
      }
      final token = await messaging.getToken();
      if (token != null) await _register(accountId, token);
    } catch (_) {
      // Push setup is independent from sign-in and the in-app inbox.
    } finally {
      _syncing = false;
      final account = _accountId;
      if (account != null && account != accountId) {
        unawaited(_synchronize(account));
      }
    }
  }

  Future<void> _register(String accountId, String token) {
    return _updates = _updates.then((_) async {
      if (_accountId != accountId) return;
      try {
        if (_token != null && _token != token) {
          await _update(_token!, enabled: false);
        }
        await _update(token, enabled: true);
        _token = token;
      } catch (_) {
        // A later resume or token change can retry the registration.
      }
    });
  }

  Future<void> signedOut() async {
    _accountId = null;
    _canRegister = false;
    if (!_available) return;
    await _updates;
    final token = _token;
    _token = null;
    try {
      if (token != null) await _update(token, enabled: false);
    } catch (_) {
      // Deleting the token also prevents further delivery to this install.
    }
    try {
      await FirebaseMessaging.instance.deleteToken();
    } catch (_) {
      // The previous registration is already revoked when the API is reachable.
    }
  }

  Future<void> _update(String token, {required bool enabled}) async {
    await DioClient().postData(
      _path,
      data: {'token': token, 'platform': _platform, 'enabled': enabled},
      connectTimeout: const Duration(seconds: 4),
      receiveTimeout: const Duration(seconds: 4),
      sendTimeout: const Duration(seconds: 4),
    );
  }

  Future<void> _present(RemoteMessage message) async {
    final notification = message.notification;
    final id = message.data['notification_id'];
    if (_accountId == null || notification == null || id is! String) return;
    try {
      await _native.invokeMethod<void>('present', {
        'id': id,
        'title': notification.title,
        'body': notification.body,
        'sound': message.data['sound'],
      });
    } on PlatformException {
      // The account inbox remains available.
    } on MissingPluginException {
      // The native channel is only available in compatible Android builds.
    }
  }
}
