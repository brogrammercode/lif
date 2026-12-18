import 'package:flutter/material.dart';

const catalogueCategoryIcons = <String, IconData>{
  'station': Icons.train_outlined,
  'hospital': Icons.local_hospital_outlined,
  'school': Icons.school_outlined,
  'market': Icons.shopping_basket_outlined,
  'shop': Icons.storefront_outlined,
  'landmark': Icons.account_balance_outlined,
  'food': Icons.restaurant_outlined,
  'other': Icons.place_outlined,
};

class CatalogueMarkerIcon extends StatelessWidget {
  final Object? url;
  final Object? category;
  final double size;
  final Widget fallback;

  const CatalogueMarkerIcon({
    super.key,
    required this.url,
    this.category,
    required this.size,
    required this.fallback,
  });

  @override
  Widget build(BuildContext context) {
    final value = url;
    final uri = value is String ? Uri.tryParse(value) : null;
    final icon = catalogueCategoryIcons[category];
    final placeholder = icon == null ? fallback : Icon(icon, size: size);
    if (uri == null || uri.scheme != 'https' || !uri.hasAuthority) {
      return placeholder;
    }
    return SizedBox.square(
      dimension: size,
      child: Image.network(
        uri.toString(),
        fit: BoxFit.contain,
        excludeFromSemantics: true,
        frameBuilder: (_, child, frame, synchronous) =>
            synchronous || frame != null ? child : placeholder,
        errorBuilder: (_, _, _) => placeholder,
      ),
    );
  }
}
