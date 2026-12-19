import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:user/components/ui/solid_ui.dart';

const catalogueCategoryIcons = <String, IconData>{
  'station': Icons.train_outlined,
  'hospital': Icons.local_hospital_outlined,
  'school': Icons.school_outlined,
  'market': Icons.shopping_basket_outlined,
  'shop': Icons.storefront_outlined,
  'landmark': Icons.account_balance_outlined,
  'food': Icons.restaurant_outlined,
  'home': Icons.home_outlined,
  'work': Icons.work_outline,
  'other': Icons.place_outlined,
};

const _categoryLabels = <String, String>{
  'station': 'Station',
  'hospital': 'Hospital',
  'school': 'School',
  'market': 'Market',
  'shop': 'Shop',
  'landmark': 'Landmark',
  'food': 'Food',
  'home': 'Home',
  'work': 'Work',
  'other': 'Place',
};

String catalogueCategoryLabel(Object? category) =>
    _categoryLabels[category] ?? 'Place';

Uri? catalogueImageUri(Object? value) {
  final uri = value is String ? Uri.tryParse(value) : null;
  return uri?.scheme == 'https' && uri!.hasAuthority ? uri : null;
}

Future<Uint8List?> loadCatalogueMarkerSprite(Uri uri, String category) async {
  final data = await NetworkAssetBundle(
    uri,
  ).load(uri.toString()).timeout(const Duration(seconds: 4));
  final codec = await ui.instantiateImageCodec(
    data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes),
    targetWidth: 128,
  );
  try {
    final frame = await codec.getNextFrame();
    try {
      return await catalogueMarkerSprite(category, photo: frame.image);
    } finally {
      frame.image.dispose();
    }
  } finally {
    codec.dispose();
  }
}

class CatalogueMarkerIcon extends StatefulWidget {
  final Object? url;
  final Object? category;
  final double size;
  final IconData fallback;

  const CatalogueMarkerIcon({
    super.key,
    required this.url,
    this.category,
    required this.size,
    this.fallback = Icons.place_outlined,
  });

  @override
  State<CatalogueMarkerIcon> createState() => _CatalogueMarkerIconState();
}

class _CatalogueMarkerIconState extends State<CatalogueMarkerIcon> {
  ImageStream? _stream;
  ImageInfo? _photo;
  late final _listener = ImageStreamListener((photo, synchronous) {
    _photo?.dispose();
    _photo = photo;
    if (!synchronous) setState(() {});
  }, onError: (Object _, StackTrace? _) {});

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _resolve();
  }

  @override
  void didUpdateWidget(CatalogueMarkerIcon oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.url != oldWidget.url) _resolve();
  }

  void _resolve() {
    final uri = catalogueImageUri(widget.url);
    final next = uri == null
        ? null
        : NetworkImage(
            uri.toString(),
          ).resolve(createLocalImageConfiguration(context));
    if (next?.key == _stream?.key) return;
    _stream?.removeListener(_listener);
    _photo?.dispose();
    _photo = null;
    _stream = next;
    _stream?.addListener(_listener);
  }

  @override
  void dispose() {
    _stream?.removeListener(_listener);
    _photo?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Semantics(
    image: true,
    label: catalogueCategoryLabel(widget.category),
    child: SizedBox.square(
      dimension: widget.size,
      child: CustomPaint(
        painter: _CatalogueAvatarPainter(
          category: widget.category,
          photo: _photo?.image,
          fallback: widget.fallback,
        ),
      ),
    ),
  );
}

/// MapLibre needs a style image, so it rasterizes the same avatar painter.
Future<Uint8List?> catalogueMarkerSprite(
  Object? category, {
  ui.Image? photo,
}) async {
  const size = 64.0;
  final recorder = ui.PictureRecorder();
  _CatalogueAvatarPainter(
    category: category,
    photo: photo,
  ).paint(Canvas(recorder), const Size.square(size));
  final picture = recorder.endRecording();
  try {
    final image = await picture.toImage(size.toInt(), size.toInt());
    try {
      final png = await image.toByteData(format: ui.ImageByteFormat.png);
      return png?.buffer.asUint8List(png.offsetInBytes, png.lengthInBytes);
    } finally {
      image.dispose();
    }
  } finally {
    picture.dispose();
  }
}

class _CatalogueAvatarPainter extends CustomPainter {
  final Object? category;
  final IconData fallback;
  final ui.Image? photo;
  const _CatalogueAvatarPainter({
    this.category,
    this.fallback = Icons.place_outlined,
    this.photo,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final side = size.shortestSide;
    final center = Offset(side * .45, side * .44);
    final body = Rect.fromCircle(center: center, radius: side * .41);
    final fill = Paint()..color = Colors.white;
    canvas.drawShadow(Path()..addOval(body), Colors.black45, side * .06, false);
    canvas.drawOval(body, fill);
    final inner = body.deflate(side * .055);
    final icon = catalogueCategoryIcons[category] ?? fallback;
    final image = photo;
    if (image == null) {
      canvas.drawOval(inner, Paint()..color = RideTokens.line);
      _drawIcon(canvas, icon, center, side * .45, RideTokens.ink);
    } else {
      final source = Size(image.width.toDouble(), image.height.toDouble());
      final crop = Alignment.center.inscribe(
        applyBoxFit(BoxFit.cover, source, inner.size).source,
        Offset.zero & source,
      );
      canvas.save();
      canvas.clipPath(Path()..addOval(inner));
      canvas.drawImageRect(
        image,
        crop,
        inner,
        Paint()..filterQuality = FilterQuality.medium,
      );
      canvas.restore();
    }
    if (category != null) {
      final badge = Offset(side * .76, side * .75);
      canvas.drawCircle(badge, side * .21, fill);
      canvas.drawCircle(badge, side * .177, Paint()..color = RideTokens.ink);
      _drawIcon(canvas, icon, badge, side * .245, Colors.white);
    }
  }

  void _drawIcon(
    Canvas canvas,
    IconData icon,
    Offset at,
    double size,
    Color color,
  ) {
    final glyph = TextPainter(
      text: TextSpan(
        text: String.fromCharCode(icon.codePoint),
        style: TextStyle(
          fontSize: size,
          color: color,
          fontFamily: icon.fontFamily,
          package: icon.fontPackage,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    glyph.paint(canvas, at - Offset(glyph.width / 2, glyph.height / 2));
    glyph.dispose();
  }

  @override
  bool shouldRepaint(_CatalogueAvatarPainter oldDelegate) =>
      oldDelegate.category != category ||
      oldDelegate.photo != photo ||
      oldDelegate.fallback != fallback;
}
