import 'package:flutter/material.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/routes.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/settings/controllers/settings_controller.dart';
import 'package:user/features/settings/pages/wallet_page.dart';
import 'package:user/features/settings/settings.repo.dart';
import 'package:user/features/settings/widgets/settings_secondary.dart';

class SupportAnswerCards extends StatelessWidget {
  const SupportAnswerCards({super.key, required this.payload});

  final Map<dynamic, dynamic> payload;

  @override
  Widget build(BuildContext context) {
    if (payload['version'] != 1 || payload['cards'] is! List) {
      return const SizedBox.shrink();
    }
    final cards = (payload['cards'] as List).whereType<Map>().toList();
    if (cards.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (final card in cards)
            SolidSurface(
              margin: const EdgeInsets.only(bottom: 6),
              padding: const EdgeInsets.all(10),
              radius: 12,
              child: _AccountCard(card: card),
            ),
          if (payload['as_of'] is String)
            Text(
              'As of ${settingsDateTime(payload['as_of'])}',
              style: const TextStyle(fontSize: 10, color: RideTokens.muted),
            ),
        ],
      ),
    );
  }
}

class _AccountCard extends StatelessWidget {
  const _AccountCard({required this.card});

  final Map<dynamic, dynamic> card;

  static const _routes = <String, (String, String)>{
    'ride': (AppRoutes.rideDetail, 'Ride details'),
    'driver_ride': (AppRoutes.driverRideDetail, 'Ride details'),
    'rides': (AppRoutes.rides, 'My Rides'),
    'driver_rides': (AppRoutes.driverRides, 'My Rides'),
    'profile': (AppRoutes.settings, 'Profile settings'),
    'vehicles': (AppRoutes.driverVehicles, 'My Vehicles'),
    'partner': (AppRoutes.partnerProgram, 'Partner Program'),
    'partner_exit': (AppRoutes.driverExit, 'Exit and Dues'),
    'places': (AppRoutes.savedPlaces, 'Saved Places'),
    'notifications': (AppRoutes.notifications, 'Notifications'),
    'support': (AppRoutes.support, 'Help & Support'),
    'emergency': (AppRoutes.emergencyContacts, 'Emergency Contacts'),
  };

  Future<void> _openWallet(BuildContext context, {required bool driver}) async {
    final controller = SettingsController(
      SettingsRepository(walletClient: DataSourceScope.read(context)?.client),
    );
    try {
      await Navigator.of(context).push<void>(
        MaterialPageRoute(
          builder: (_) => WalletPage(controller: controller, driver: driver),
        ),
      );
    } finally {
      controller.dispose();
    }
  }

  @override
  Widget build(BuildContext context) {
    final destination = card['destination'];
    final record = card['record_id'];
    final route = _routes[destination];
    final wallet = destination == 'wallet' || destination == 'driver_wallet';
    final needsRecord = destination == 'ride' || destination == 'driver_ride';
    final fields = (card['fields'] as List? ?? const []).whereType<Map>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          '${card['title'] ?? ''}',
          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
        ),
        for (final field in fields)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: _AccountField(field: field),
          ),
        if (wallet || (route != null && (!needsRecord || record is String)))
          TextButton(
            onPressed: wallet
                ? () => _openWallet(
                    context,
                    driver: destination == 'driver_wallet',
                  )
                : () => Navigator.of(context).pushNamed(
                    route!.$1,
                    arguments: needsRecord ? record : null,
                  ),
            style: TextButton.styleFrom(
              padding: EdgeInsets.zero,
              foregroundColor: RideTokens.accent,
              minimumSize: const Size(0, 42),
              alignment: Alignment.centerLeft,
            ),
            child: Text(
              wallet ? 'My Wallet' : route!.$2,
              style: const TextStyle(fontSize: 12),
            ),
          ),
      ],
    );
  }
}

class _AccountField extends StatelessWidget {
  const _AccountField({required this.field});

  final Map<dynamic, dynamic> field;

  @override
  Widget build(BuildContext context) {
    final raw = '${field['value'] ?? ''}';
    final value = switch (field['format']) {
      'money' =>
        field['currency'] == 'INR' ? '₹$raw' : '${field['currency']} $raw',
      'date' => settingsDateTime(raw),
      'status' => readableEnum(raw),
      _ => raw,
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          '${field['label'] ?? ''}',
          style: const TextStyle(fontSize: 11, color: RideTokens.muted),
        ),
        Text(
          value,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w500,
            color: RideTokens.ink,
          ),
        ),
      ],
    );
  }
}
