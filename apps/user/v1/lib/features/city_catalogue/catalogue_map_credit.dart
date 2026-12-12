import 'package:flutter/material.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/features/city_catalogue/catalogue_map_layer.dart';

class CatalogueMapCredit extends StatelessWidget {
  final CatalogueMapLayer layer;
  const CatalogueMapCredit({super.key, required this.layer});

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<List<String>>(
    valueListenable: layer.attributions,
    builder: (context, credits, _) => credits.isEmpty
        ? const SizedBox.shrink()
        : Tooltip(
            message: [
              'OpenFreeMap · OpenStreetMap contributors',
              ...credits,
            ].join('\n'),
            child: Material(
              color: RideTokens.canvas,
              borderRadius: BorderRadius.circular(4),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                child: Text(
                  '© OpenStreetMap · ${credits.length == 1 ? credits.first : 'Place sources'}',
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
          ),
  );
}
