import 'package:flutter/material.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/core/routes.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/engagement/controllers/engagement_controller.dart';

class HomeStreakButton extends StatelessWidget {
  final HomeEngagementController controller;
  const HomeStreakButton(this.controller, {super.key});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: controller,
    builder: (context, _) {
      final count = controller.stats?.currentStreak;
      return Tooltip(
        message: count == null ? 'Leaderboard' : 'Current streak: $count days',
        child: Material(
          color: Colors.white,
          shape: const CircleBorder(),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: () => Navigator.pushNamed(context, AppRoutes.leaderboard),
            child: SizedBox.square(
              dimension: 48,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(
                      Icons.local_fire_department_rounded,
                      color: Color(0xFFC34912),
                      size: 20,
                    ),
                    if (count != null) ...[
                      const SizedBox(width: 2),
                      Flexible(
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            '$count',
                            style: const TextStyle(
                              color: RideTokens.ink,
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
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
    },
  );
}

String? promotionalDestination(String route, {required bool driver}) =>
    switch (route) {
      'my-rides' => driver ? AppRoutes.driverRides : AppRoutes.rides,
      'saved-places' => AppRoutes.savedPlaces,
      'profile' => AppRoutes.settings,
      'help' => AppRoutes.support,
      'partner-program' => AppRoutes.partnerProgram,
      'leaderboard' => AppRoutes.leaderboard,
      _ => null,
    };

class HomeOfferStrip extends StatelessWidget {
  static const horizontalInset = 10.0;
  static const gap = 10.0;
  static double preferredHeight(double screenWidth) =>
      (screenWidth - 2 * horizontalInset).clamp(0.0, double.infinity) *
      292 /
      764;
  final HomeEngagementController controller;
  final bool driver;
  const HomeOfferStrip(this.controller, {super.key, this.driver = false});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: controller,
    builder: (context, _) {
      final demo = DataSourceScope.read(context)?.isDemo == true;
      final banners = <_Banner>[];
      for (final offer in controller.offers) {
        final destination = promotionalDestination(offer.route, driver: driver);
        if (destination == null) continue;
        for (final image in offer.images) {
          final crop = demo ? _demoCrops[image] : null;
          if (crop != null || Uri.tryParse(image)?.scheme == 'https') {
            banners.add(_Banner(offer.title, image, destination, crop));
          }
        }
      }
      if (banners.isEmpty) return const SizedBox.shrink();
      return Padding(
        padding: const EdgeInsets.symmetric(horizontal: horizontalInset),
        child: _BannerCarousel(
          key: ValueKey(banners.map((banner) => banner.source).join('\u0000')),
          banners: banners,
        ),
      );
    },
  );
}

const _demoImage = 'assets/images/demo-promotional-banners.jpg';
const _demoCrops = {
  'asset:demo-banner-top': Rect.fromLTWH(32, 36, 764, 292),
  'asset:demo-banner-bottom': Rect.fromLTWH(32, 368, 764, 292),
};

class _Banner {
  final String title, source;
  final String? destination;
  final Rect? crop;
  const _Banner(this.title, this.source, this.destination, this.crop);
}

class PromotionImageGallery extends StatelessWidget {
  final List<String> images;
  final String title;
  const PromotionImageGallery({
    super.key,
    required this.images,
    required this.title,
  });

  @override
  Widget build(BuildContext context) {
    final demo = DataSourceScope.read(context)?.isDemo == true;
    final banners = [
      for (final url in images)
        if (Uri.tryParse(url)?.scheme == 'https' ||
            (demo && _demoCrops.containsKey(url)))
          _Banner(title, url, null, demo ? _demoCrops[url] : null),
    ];
    if (banners.isEmpty) return const SizedBox.shrink();
    return _BannerCarousel(
      key: ValueKey(banners.map((banner) => banner.source).join('\u0000')),
      banners: banners,
    );
  }
}

class _BannerCarousel extends StatefulWidget {
  final List<_Banner> banners;
  const _BannerCarousel({super.key, required this.banners});

  @override
  State<_BannerCarousel> createState() => _BannerCarouselState();
}

class _BannerCarouselState extends State<_BannerCarousel> {
  ImageStream? _stream;
  late final _listener = ImageStreamListener(_readSize, onError: (_, _) {});
  double _ratio = 764 / 292;

  @override
  void initState() {
    super.initState();
    _measure(0);
  }

  void _measure(int index) {
    _stream?.removeListener(_listener);
    final banner = widget.banners[index];
    final crop = banner.crop;
    if (crop != null) {
      _ratio = crop.width / crop.height;
      _stream = null;
    } else {
      _stream = NetworkImage(banner.source).resolve(ImageConfiguration.empty)
        ..addListener(_listener);
    }
  }

  void _readSize(ImageInfo image, bool synchronous) {
    final ratio = image.image.width / image.image.height;
    image.dispose();
    if (synchronous) {
      _ratio = ratio;
    } else if (mounted) {
      setState(() => _ratio = ratio);
    }
  }

  @override
  void dispose() {
    _stream?.removeListener(_listener);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AspectRatio(
    aspectRatio: _ratio,
    child: PageView.builder(
      key: const ValueKey('home-banner-carousel'),
      itemCount: widget.banners.length,
      onPageChanged: (index) => setState(() => _measure(index)),
      itemBuilder: (context, index) {
        final banner = widget.banners[index];
        return LayoutBuilder(
          builder: (context, bounds) => ClipRRect(
            borderRadius: BorderRadius.circular(
              banner.crop == null ? 14 : bounds.maxWidth * .071,
            ),
            child: Material(
              type: MaterialType.transparency,
              child: InkWell(
                onTap: banner.destination == null
                    ? null
                    : () => Navigator.pushNamed(context, banner.destination!),
                child: Semantics(
                  label: banner.title,
                  image: true,
                  child: banner.crop != null
                      ? _DemoBannerImage(banner.crop!)
                      : Image.network(
                          banner.source,
                          fit: BoxFit.contain,
                          excludeFromSemantics: true,
                          errorBuilder: (_, _, _) =>
                              Center(child: Text(banner.title)),
                        ),
                ),
              ),
            ),
          ),
        );
      },
    ),
  );
}

class _DemoBannerImage extends StatelessWidget {
  final Rect crop;
  const _DemoBannerImage(this.crop);

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, bounds) {
      final scale = bounds.maxWidth / crop.width;
      return Stack(
        fit: StackFit.expand,
        children: [
          Positioned(
            left: -crop.left * scale,
            top: -crop.top * scale,
            width: 828 * scale,
            height: 683 * scale,
            child: Image.asset(
              _demoImage,
              fit: BoxFit.fill,
              excludeFromSemantics: true,
            ),
          ),
        ],
      );
    },
  );
}
