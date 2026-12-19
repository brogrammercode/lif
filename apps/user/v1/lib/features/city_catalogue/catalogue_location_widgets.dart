import 'package:flutter/material.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/features/city_catalogue/catalogue_marker_icon.dart';
import 'package:user/features/city_catalogue/digipin_value.dart';
import 'package:user/components/ui/solid_ui.dart';

class MapLocationCopy extends StatelessWidget {
  final String title;
  final String address;
  final int? maxAddressLines;

  const MapLocationCopy({
    super.key,
    required this.title,
    required this.address,
    this.maxAddressLines,
  });

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        title,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w500,
          color: RideTokens.ink,
        ),
      ),
      if (address.isNotEmpty) ...[
        const SizedBox(height: 4),
        Text(
          address,
          maxLines: maxAddressLines,
          overflow: maxAddressLines == null ? null : TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 13, color: RideTokens.muted),
        ),
      ],
    ],
  );
}

class MapLocationResult extends StatelessWidget {
  final Map<String, dynamic> place;
  final VoidCallback onPressed;
  final IconData fallbackIcon;
  const MapLocationResult({
    super.key,
    required this.place,
    required this.onPressed,
    this.fallbackIcon = Icons.place_outlined,
  });

  @override
  Widget build(BuildContext context) {
    final parts = '${place['display_name'] ?? ''}'.split(',');
    final name = '${place['name'] ?? parts.first}'.trim();
    final address = place['address'];
    final detail =
        place['display_address'] as String? ??
        (address is String && address.isNotEmpty
            ? address
            : parts.skip(1).join(',').trim());
    final subtitle = [
      detail,
      if (place['attribution'] == 'GeoNames') 'GeoNames',
    ].where((part) => part.isNotEmpty).join(' · ');
    final distance = place['distance'] ?? place['distance_text'];
    return InkWell(
      onTap: onPressed,
      borderRadius: BorderRadius.circular(12),
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 8),
        child: Row(
          children: [
            CatalogueMarkerIcon(
              url: place['marker_icon_url'],
              category: place['category'],
              size: 24,
              fallback: fallbackIcon,
            ),
            const SizedBox(width: 12),
            Expanded(
              child:
                  place['address_level'] == 'digipin' &&
                      place['digipin'] is String
                  ? DigipinValue(place['digipin'] as String)
                  : MapLocationCopy(
                      title: name.isEmpty ? 'Selected location' : name,
                      address: subtitle,
                      maxAddressLines: place['display_address'] == null
                          ? 2
                          : null,
                    ),
            ),
            if (distance != null) ...[
              const SizedBox(width: 8),
              Flexible(
                child: Text(
                  '$distance',
                  style: const TextStyle(fontSize: 12, color: RideTokens.muted),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class MapPinDetails extends StatelessWidget {
  final LatLng point;
  final String? title;
  final String address;
  final Object? markerIcon;
  final Object? category;
  final Object? addressLevel;
  final Object? attribution;
  final Object? digipin;
  const MapPinDetails({
    super.key,
    required this.point,
    this.title,
    required this.address,
    this.markerIcon,
    this.category,
    this.addressLevel,
    this.attribution,
    this.digipin,
  });

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          CatalogueMarkerIcon(url: markerIcon, category: category, size: 28),
          const SizedBox(width: 12),
          Expanded(
            child: MapLocationCopy(
              title:
                  addressLevel != 'coordinates' &&
                      addressLevel != 'digipin' &&
                      title?.isNotEmpty == true
                  ? title!
                  : 'Pinned location',
              address: switch (addressLevel) {
                'locality' =>
                  ['Approximate area', address, attribution]
                      .whereType<String>()
                      .where((part) => part.isNotEmpty)
                      .join(' · '),
                'coordinates' || 'digipin' => '',
                _ => address,
              },
            ),
          ),
        ],
      ),
      const SizedBox(height: 6),
      Row(
        children: [
          const Icon(Icons.my_location, size: 14, color: RideTokens.muted),
          const SizedBox(width: 6),
          Flexible(
            child: Text(
              '${point.latitude.toStringAsFixed(6)}, ${point.longitude.toStringAsFixed(6)}',
              style: const TextStyle(fontSize: 12, color: RideTokens.muted),
            ),
          ),
        ],
      ),
      if (digipin case final String code) DigipinValue(code, copyable: true),
    ],
  );
}
