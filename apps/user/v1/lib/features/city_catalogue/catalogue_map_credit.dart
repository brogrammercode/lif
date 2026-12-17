import 'package:flutter/material.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/features/city_catalogue/catalogue_map_layer.dart';

class CatalogueMapCredit extends StatelessWidget {
  final CatalogueMapLayer? layer;
  const CatalogueMapCredit({super.key, this.layer});

  @override
  Widget build(BuildContext context) {
    final source = layer;
    return source == null
        ? _credit(const [])
        : ValueListenableBuilder<List<String>>(
            valueListenable: source.attributions,
            builder: (context, credits, _) => _credit(credits),
          );
  }

  Widget _credit(List<String> credits) => Tooltip(
    message: [
      'OpenFreeMap · © OpenMapTiles · OpenStreetMap contributors',
      ...credits,
    ].join('\n'),
    child: Material(
      color: RideTokens.canvas,
      borderRadius: BorderRadius.circular(4),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
        child: Text(
          ['© OpenMapTiles', '© OpenStreetMap', ...credits].join(' · '),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(
            fontSize: 10,
            height: 1.35,
            color: RideTokens.ink,
          ),
        ),
      ),
    ),
  );
}
