import 'package:flutter/material.dart';
import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/network/api_result.dart';
import 'package:user/features/city_catalogue/catalogue_marker_icon.dart';
import 'package:user/features/city_catalogue/city_catalogue_repository.dart';
import 'package:user/features/rides/ride_display.dart';
import 'package:user/features/rides/widgets/rider_flow_components.dart';

Future<Map<String, dynamic>?> showCataloguePlaceSheet(
  BuildContext context, {
  required Map<String, dynamic> place,
  required CityCatalogueRepository repository,
  required bool pickup,
}) => showModalBottomSheet<Map<String, dynamic>>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  backgroundColor: Colors.transparent,
  builder: (_) => _CataloguePlaceSheet(
    place: place,
    repository: repository,
    pickup: pickup,
  ),
);

class _CataloguePlaceSheet extends StatefulWidget {
  final Map<String, dynamic> place;
  final CityCatalogueRepository repository;
  final bool pickup;
  const _CataloguePlaceSheet({
    required this.place,
    required this.repository,
    required this.pickup,
  });

  @override
  State<_CataloguePlaceSheet> createState() => _CataloguePlaceSheetState();
}

class _CataloguePlaceSheetState extends State<_CataloguePlaceSheet> {
  final _report = TextEditingController();
  bool _reporting = false, _busy = false, _sent = false;
  String? _lastReport, _requestKey;

  @override
  void dispose() {
    _report.dispose();
    super.dispose();
  }

  void _choose([Map<String, dynamic>? point]) {
    final place = widget.place;
    final title = point == null
        ? '${place['name']}'
        : "${place['name']} · ${point['name']}";
    final address = place['display_address'];
    final label = address == null
        ? '$title, ${place['address']}'
        : point == null
        ? '$address'
        : "${point['name']} · $address";
    Navigator.pop(context, <String, dynamic>{
      'display_name': label,
      'name': title,
      'address': place['address'],
      if (address != null) 'display_address': label,
      'marker_icon_url': place['marker_icon_url'],
      'category': place['category'],
      'lat': point?['latitude'] ?? place['latitude'],
      'lon': point?['longitude'] ?? place['longitude'],
      'catalogue': <String, dynamic>{
        'place_id': place['id'],
        'release_id': place['release_id'],
        if (point != null) 'meeting_point_id': point['id'],
      },
    });
  }

  Future<void> _sendReport() async {
    final message = _report.text.trim();
    if (_busy || message.length < 3) return;
    if (_lastReport != message) {
      _lastReport = message;
      _requestKey = CityCatalogueRepository.correctionKey();
    }
    setState(() => _busy = true);
    try {
      await widget.repository.report(
        '${widget.place['id']}',
        message,
        _requestKey!,
      );
      if (mounted) {
        setState(() {
          _sent = true;
          _reporting = false;
        });
      }
    } catch (error) {
      if (mounted) showAppError(context, ApiResult.errorMessage(error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final place = widget.place;
    final use = widget.pickup ? 'PICKUP' : 'DROPOFF';
    final points = rideMaps(
      place['meeting_points'],
    ).where((p) => p['use'] == use || p['use'] == 'BOTH').toList();
    final label = widget.pickup ? 'Pickup point' : 'Drop-off point';
    return AnimatedPadding(
      duration: MediaQuery.disableAnimationsOf(context)
          ? Duration.zero
          : const Duration(milliseconds: 180),
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SolidScope(
        child: RideStagePanel(
          header: RideArrivalStrip(
            label: _reporting ? 'Report a correction' : label,
            value: '',
            icon: _reporting ? Icons.flag_outlined : Icons.place_outlined,
          ),
          blackHeight: RideArrivalStrip.heightFor(context),
          child: SafeArea(
            top: false,
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(18, 12, 18, 8),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      if (place['marker_icon_url'] is String ||
                          place['category'] is String) ...[
                        CatalogueMarkerIcon(
                          url: place['marker_icon_url'],
                          category: place['category'],
                          size: 36,
                          fallback: const Icon(Icons.place_outlined),
                        ),
                        const SizedBox(width: 10),
                      ],
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${place['name']}',
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w500,
                                color: RideTokens.ink,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              '${place['display_address'] ?? place['address']}',
                              style: const TextStyle(
                                fontSize: 12,
                                height: 1.35,
                                color: RideTokens.muted,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  if (_reporting) ...[
                    const SizedBox(height: 12),
                    SolidTextFormField(
                      controller: _report,
                      label: 'What should we correct?',
                      enabled: !_busy,
                      maxLength: 400,
                      minLines: 2,
                      maxLines: 2,
                      onChanged: (_) => setState(() {}),
                    ),
                    const SizedBox(height: 12),
                    SolidButton(
                      text: 'Send correction',
                      busy: _busy,
                      onPressed: _report.text.trim().length >= 3
                          ? _sendReport
                          : null,
                    ),
                    TextButton(
                      onPressed: _busy
                          ? null
                          : () => setState(() => _reporting = false),
                      child: const Text('Cancel'),
                    ),
                  ] else ...[
                    const SizedBox(height: 8),
                    for (final point in points) ...[
                      const Divider(height: 1),
                      _CatalogueOption(
                        icon: Icons.verified_outlined,
                        title: '${point['name']}',
                        note: point['note'] as String? ?? '',
                        onTap: () => _choose(point),
                      ),
                    ],
                    const Divider(height: 1),
                    _CatalogueOption(
                      icon: Icons.location_on_outlined,
                      title: 'Use the place pin',
                      note: 'Approximate location',
                      onTap: _choose,
                    ),
                    if (place['attribution'] case final String credit)
                      Padding(
                        padding: const EdgeInsets.only(top: 6),
                        child: Text(
                          credit,
                          style: const TextStyle(
                            fontSize: 11,
                            color: RideTokens.muted,
                          ),
                        ),
                      ),
                    if (_sent)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 10),
                        child: Semantics(
                          liveRegion: true,
                          child: const Text('Correction sent for review.'),
                        ),
                      )
                    else
                      Align(
                        alignment: Alignment.centerRight,
                        child: TextButton(
                          onPressed: () => setState(() => _reporting = true),
                          child: const Text('Report a correction'),
                        ),
                      ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _CatalogueOption extends StatelessWidget {
  final IconData icon;
  final String title, note;
  final VoidCallback onTap;

  const _CatalogueOption({
    required this.icon,
    required this.title,
    required this.note,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return ListTile(
      contentPadding: EdgeInsets.zero,
      minTileHeight: 48,
      minLeadingWidth: 20,
      minVerticalPadding: 6,
      horizontalTitleGap: 10,
      leading: Icon(icon, size: 20, color: RideTokens.ink),
      title: Text(title, style: text.bodyMedium),
      subtitle: note.isEmpty ? null : Text(note, style: text.bodySmall),
      trailing: const Icon(
        Icons.chevron_right,
        size: 18,
        color: RideTokens.muted,
      ),
      onTap: onTap,
    );
  }
}
