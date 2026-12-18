import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/core/state/data_source_scope.dart';
import 'package:user/features/demos/widgets/demo_launcher.dart';
import 'package:user/features/home/controllers/home_controller.dart';
import 'package:user/features/city_catalogue/catalogue_map_layer.dart';
import 'package:user/features/city_catalogue/catalogue_map_credit.dart';
import 'package:user/features/city_catalogue/catalogue_marker_icon.dart';
import 'package:user/features/city_catalogue/catalogue_place_sheet.dart';
import 'package:user/features/engagement/controllers/engagement_controller.dart';
import 'package:user/features/engagement/repositories/engagement_repository.dart';
import 'package:user/features/engagement/widgets/home_engagement.dart';
import 'package:user/features/user_app/location_search.dart';
import 'package:user/components/ui/solid_ui.dart';
import 'package:user/components/ui/location_access_sheet.dart';
import 'package:user/features/rides/pages/vehicle_selection_page.dart';
import 'package:user/features/rides/pages/ride_detail_page.dart';
import 'package:user/features/rides/widgets/ride_sheet_route.dart';
import 'package:user/features/rides/widgets/rider_trip_map.dart';
import 'package:user/features/rides/widgets/rider_flow_components.dart';
import 'package:user/features/rides/widgets/ride_map_pin_assets.dart';
import 'package:user/features/saved_places/widgets/place_components.dart';
import 'package:user/components/ui/app_skeleton.dart';

import 'package:user/features/rides/ride_display.dart';
import 'package:user/core/route_observer.dart';
import 'dart:math' as math;
import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:geolocator/geolocator.dart';
import 'package:user/features/home/constants/home.constant.dart';
import 'package:user/core/routes.dart';
import 'package:user/core/network/api_result.dart';

class HomePage extends StatefulWidget {
  final bool showDemoLauncher;
  final Widget Function(Widget)? mapBuilder;
  final bool locationSelection, editPickup;
  final Map<String, dynamic>? endpoints;
  const HomePage({
    super.key,
    this.showDemoLauncher = true,
    this.mapBuilder,
    this.locationSelection = false,
    this.editPickup = false,
    this.endpoints,
  });

  @override
  HomePageState createState() => HomePageState();
}

class HomePageState extends State<HomePage>
    with WidgetsBindingObserver, RouteAware {
  late final _engagement = HomeEngagementController(
    EngagementRepository(client: DataSourceScope.read(context)?.client),
  );

  void _refreshEngagement() {
    if (widget.locationSelection) return;
    if (DataSourceScope.read(context)?.isDemo == true) {
      unawaited(_engagement.refresh(force: true));
    } else {
      unawaited(_engagement.refreshFromDevice(force: true));
    }
  }

  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  CatalogueMapLayer? _catalogueLayer;
  LatLng get _fromLocation => _controller.fromLocation;
  set _fromLocation(LatLng value) {
    if (_controller.fromLocation != value) _controller.pickupCatalogue = null;
    _controller.fromLocation = value;
  }

  bool get _hasPickupLocation => _controller.hasPickupLocation;
  set _hasPickupLocation(bool value) => _controller.hasPickupLocation = value;
  bool get _pickupChosenManually => _controller.pickupChosenManually;
  set _pickupChosenManually(bool value) =>
      _controller.pickupChosenManually = value;
  bool _rebookRestored = false;
  ModalRoute<dynamic>? _homeRoute;
  Timer? _travelTimer;
  Map<String, dynamic>? get _activeRide => _controller.activeRide;
  bool _checkingTravel = false;
  bool get _resumeDriver => _controller.resumeDriver;
  Completer<void>? _travelDone;
  LatLng? get _currentDeviceLocation => _controller.currentDeviceLocation;
  set _currentDeviceLocation(LatLng? value) =>
      _controller.currentDeviceLocation = value;
  LatLng? get _toLocation => _controller.toLocation;
  set _toLocation(LatLng? value) {
    if (_controller.toLocation != value) _controller.dropoffCatalogue = null;
    _controller.toLocation = value;
  }

  bool get _isLoading => _controller.isLoading;
  set _isLoading(bool value) => _controller.isLoading = value;
  bool get _isRefreshing => _controller.isRefreshing;
  set _isRefreshing(bool value) => _controller.isRefreshing = value;
  bool _waitingForLocationSettingsReturn = false;
  bool _locationRationaleShown = false;
  bool _locationSheetOpen = false;
  bool _mapMounted = true;
  bool _rideSheetOpen = false;
  RiderTripMap? _rideSheetMap;
  int _cameraAnimation = 0;
  MapLibreMapController? _mapController;
  bool _mapStyleReady = false;
  bool _isProgrammaticMapMove = false;
  double _mapMarkerIconScale = 1;
  LatLng? _pendingMapCenter;
  CameraPosition? _lastMapCameraPosition;
  SearchField? _inlineSelectionField;
  ({
    LatLng? point,
    String address,
    bool manual,
    Map<String, dynamic>? catalogue,
  })?
  _endpointBeforeSelection;

  bool get _isLocationSelection =>
      widget.locationSelection || _inlineSelectionField != null;
  bool get _selectionEditsPickup => widget.locationSelection
      ? widget.editPickup
      : _inlineSelectionField == SearchField.from;

  // Search State
  SearchField get _activeField => _controller.activeField;
  set _activeField(SearchField value) => _controller.activeField = value;
  SearchField? get _mapPickField => _controller.mapPickField;
  set _mapPickField(SearchField? value) => _controller.mapPickField = value;
  final TextEditingController _fromController = TextEditingController();
  final TextEditingController _toController = TextEditingController();
  Uint8List? _greenPin;
  final FocusNode _fromFocus = FocusNode();
  final FocusNode _toFocus = FocusNode();
  List<LatLng> get _routePoints => _controller.routePoints;
  set _routePoints(List<LatLng> value) => _controller.routePoints = value;
  set _routeDistance(double? value) => _controller.routeDistance = value;
  double? get _routeDuration => _controller.routeDuration;
  set _routeDuration(double? value) => _controller.routeDuration = value;
  String? get _routeError => _controller.routeError;
  set _routeError(String? value) => _controller.routeError = value;

  List<Map<String, dynamic>> get _homeSavedPlaces =>
      _controller.homeSavedPlaces;
  bool _isProgrammaticTextChange = false;
  late RouteObserver<ModalRoute<dynamic>> _routeObserver;
  late HomeController _controller;
  void _controllerChanged() {
    if (mounted) setState(() {});
  }

  String? get _profileAvatarUrl => _controller.profileAvatarUrl;

  bool get _isRequestingQuote => _controller.isRequestingQuote;
  set _isRequestingQuote(bool value) => _controller.isRequestingQuote = value;
  List<Map<String, dynamic>> get _savedPlaces => _controller.savedPlaces;

  Timer? _debounce;
  Timer? _mapDataSyncTimer;
  Timer? _routeSettleTimer;
  List<dynamic> get _suggestions => _controller.suggestions;
  set _suggestions(List<dynamic> value) => _controller.suggestions = value;
  List<dynamic>? get _pendingSuggestions => _controller.pendingSuggestions;
  set _pendingSuggestions(List<dynamic>? value) =>
      _controller.pendingSuggestions = value;
  String? get _pendingSuggestionQuery => _controller.pendingSuggestionQuery;
  set _pendingSuggestionQuery(String? value) =>
      _controller.pendingSuggestionQuery = value;
  SearchField? get _pendingSuggestionField =>
      _controller.pendingSuggestionField;
  set _pendingSuggestionField(SearchField? value) =>
      _controller.pendingSuggestionField = value;
  int get _searchGeneration => _controller.searchGeneration;
  set _searchGeneration(int value) => _controller.searchGeneration = value;
  int get _routeRequestGeneration => _controller.routeRequestGeneration;
  set _routeRequestGeneration(int value) =>
      _controller.routeRequestGeneration = value;
  bool get _isFetchingSuggestions => _controller.isFetchingSuggestions;
  set _isFetchingSuggestions(bool value) =>
      _controller.isFetchingSuggestions = value;
  bool get _isMapDragging => _controller.isMapDragging;
  set _isMapDragging(bool value) => _controller.isMapDragging = value;
  bool get _isFetchingRoute => _controller.isFetchingRoute;
  set _isFetchingRoute(bool value) => _controller.isFetchingRoute = value;

  @override
  void initState() {
    super.initState();
    if (!widget.locationSelection) unawaited(_engagement.refresh());
    _routeObserver = RideRouteObserverScope.of(context);
    final source = DataSourceScope.read(context);
    _controller = HomeController(
      client: source?.client,
      simulated: source?.isDemo ?? false,
      initialEndpoints: source?.initialEndpoints,
    )..addListener(_controllerChanged);
    WidgetsBinding.instance.addObserver(this);
    if (widget.locationSelection) {
      final field = widget.editPickup ? SearchField.from : SearchField.to;
      final pickup = rideMap(widget.endpoints?['pickup']);
      final dropoff = rideMap(widget.endpoints?['dropoff']);
      final pickupPoint = ridePoint(pickup['latitude'], pickup['longitude']);
      final dropoffPoint = ridePoint(dropoff['latitude'], dropoff['longitude']);
      _activeField = field;
      _mapPickField = field;
      _pickupChosenManually = pickupPoint != null;
      _setSearchText(_fromController, '${pickup['address'] ?? ''}');
      _setSearchText(_toController, '${dropoff['address'] ?? ''}');
      if (pickupPoint != null) {
        _fromLocation = pickupPoint;
        _hasPickupLocation = true;
      }
      _toLocation = dropoffPoint;
      if (field == SearchField.from) {
        _hasPickupLocation = pickupPoint != null;
      }
    }
    _initializeLocation();
    unawaited(_loadSavedPlaces());
    unawaited(_loadProfileAvatar());
    unawaited(_checkTravel());
    _travelTimer = Timer.periodic(const Duration(seconds: 10), (_) {
      if (_homeRoute?.isCurrent == true &&
          WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed) {
        unawaited(_checkTravel());
        if (!_rideSheetOpen &&
            !_isLocationSelection &&
            _engagement.needsRefresh) {
          _refreshEngagement();
        }
      }
    });
    if (widget.locationSelection) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) (widget.editPickup ? _fromFocus : _toFocus).requestFocus();
      });
    }
    _controller.pickupAddress = _fromController.text;
    _controller.dropoffAddress = _toController.text;
    _fromController.addListener(_onSearchChanged);
    _toController.addListener(_onSearchChanged);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final route = ModalRoute.of(context);
    if (route != _homeRoute) {
      _routeObserver.unsubscribe(this);
      _homeRoute = route;
      if (route != null) _routeObserver.subscribe(this, route);
    }
    if (_rebookRestored) return;
    _rebookRestored = true;
    final args = ModalRoute.of(context)?.settings.arguments;
    if (args is! Map || args['rebook'] is! Map) return;
    final trip = Map<String, dynamic>.from(args['rebook'] as Map);
    final pickup = ridePoint(trip['pickup_latitude'], trip['pickup_longitude']);
    final dropoff = ridePoint(
      trip['dropoff_latitude'],
      trip['dropoff_longitude'],
    );
    if (pickup == null || dropoff == null) return;
    _fromLocation = pickup;
    _toLocation = dropoff;
    _hasPickupLocation = true;
    _pickupChosenManually = true;
    _setSearchText(_fromController, '${trip['pickup_address']}');
    _setSearchText(_toController, '${trip['dropoff_address']}');
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(_fetchRoute());
    });
  }

  @override
  void dispose() {
    _engagement.dispose();
    _controller.removeListener(_controllerChanged);
    _controller.dispose();
    _catalogueLayer?.dispose();
    _travelTimer?.cancel();
    _routeObserver.unsubscribe(this);
    WidgetsBinding.instance.removeObserver(this);
    _fromController.dispose();
    _toController.dispose();
    _fromFocus.dispose();
    _toFocus.dispose();
    _debounce?.cancel();
    _mapDataSyncTimer?.cancel();
    _routeSettleTimer?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && _homeRoute?.isCurrent == true) {
      unawaited(_checkTravel());
      _refreshEngagement();
    }
    if (state != AppLifecycleState.resumed ||
        !_waitingForLocationSettingsReturn) {
      return;
    }

    _waitingForLocationSettingsReturn = false;
    setState(() => _isLoading = true);
    unawaited(
      _determinePosition(
        requestPermissionIfDenied: false,
        showSettingsDialog: false,
      ),
    );
  }

  @override
  void didPushNext() {
    if (!mounted || !_mapMounted || _rideSheetOpen || _locationSheetOpen) {
      return;
    }
    // Material routes retain their state when covered. Explicitly removing the
    // platform map lets MapLibre release its renderer/GL resources while
    // Settings, Partner Program, a picker or the camera is in front.
    setState(() {
      _mapMounted = false;
      _catalogueLayer?.detach();
      _mapController = null;
      _mapStyleReady = false;
      _isProgrammaticMapMove = false;
    });
  }

  @override
  void didPopNext() {
    if (mounted) {
      setState(() {
        _mapMounted = true;
        _rideSheetOpen = false;
        _rideSheetMap = null;
      });
      _scheduleMapDataSync();
    }
    unawaited(_checkTravel());
    unawaited(_loadSavedPlaces());
    _refreshEngagement();
  }

  Future<void> _checkTravel() async {
    if (!mounted) return;
    if (_checkingTravel) {
      await _travelDone?.future;
      return;
    }
    _checkingTravel = true;
    final done = _travelDone = Completer<void>();
    try {
      await _controller.checkTravel();
    } catch (_) {
      /* Keep the last confirmed active trip available for recovery. */
    } finally {
      _checkingTravel = false;
      done.complete();
      _travelDone = null;
    }
  }

  void _resumeActive() {
    if (_activeRide != null) {
      if (_resumeDriver) {
        Navigator.pushNamed(
          context,
          AppRoutes.driverRideDetail,
          arguments: _activeRide!['id'],
        );
        return;
      }
      final id = '${_activeRide!['id']}';
      unawaited(
        showRideSheet(
          (mapBuilder) => RideDetailPage(mapBuilder: mapBuilder),
          settings: RouteSettings(name: AppRoutes.rideDetail, arguments: id),
        ),
      );
    }
  }

  @override
  void didChangeMetrics() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final keyboardIsVisible = WidgetsBinding.instance.platformDispatcher.views
          .any((view) => view.viewInsets.bottom > 0);
      if (!keyboardIsVisible) _showPendingSuggestions();
    });
  }

  Future<void> _loadSavedPlaces() async {
    try {
      await _controller.loadPlaces();
      if (mounted) _scheduleMapDataSync();
    } catch (_) {}
  }

  Future<void> _loadProfileAvatar() async {
    try {
      await _controller.loadProfile();
    } catch (_) {}
  }

  Future<void> _initializeLocation() async {
    Map<String, double>? cachedLocation;
    try {
      cachedLocation = await _controller.cachedLocation();
    } catch (_) {}

    if (!mounted) return;
    if (cachedLocation != null && !_pickupChosenManually) {
      final location = LatLng(
        cachedLocation['latitude']!,
        cachedLocation['longitude']!,
      );
      setState(() {
        _fromLocation = location;
        _hasPickupLocation = true;
        _setSearchText(
          _fromController,
          '${location.latitude.toStringAsFixed(5)}, ${location.longitude.toStringAsFixed(5)}',
        );
        _currentDeviceLocation = location;
      });
      _animatedMapMove(location, HomeConstants.DEFAULT_ZOOM, 0);
      unawaited(_syncUserLocationPuck());
    }

    final hasFreshLocation = await _determinePosition();
    if (!hasFreshLocation && cachedLocation != null && mounted) {
      _reverseGeocode(
        LatLng(cachedLocation['latitude']!, cachedLocation['longitude']!),
        overrideField: SearchField.from,
      );
    }
  }

  Future<bool> _determinePosition({
    bool requestPermissionIfDenied = true,
    bool showSettingsDialog = true,
  }) async {
    if (requestPermissionIfDenied && !_locationRationaleShown) {
      final permission = await Geolocator.checkPermission();
      if (!mounted) return false;
      if (permission == LocationPermission.denied) {
        _locationRationaleShown = true;
        final accepted = await _showLocationSheet(
          message:
              'Your location helps us set your pickup point and show nearby ride options.',
        );
        if (!mounted || accepted != true) {
          return _determinePosition(
            requestPermissionIfDenied: false,
            showSettingsDialog: showSettingsDialog,
          );
        }
      }
    }
    final result = await _controller.locate(
      askPermission: requestPermissionIfDenied,
    );
    if (!mounted) return false;
    if (result.status != 'ready' || result.point == null) {
      setState(() => _isLoading = false);
      if (showSettingsDialog && result.status == 'deniedForever') {
        await _showLocationSettingsDialog(
          title: 'Location permission is off',
          message:
              'Allow location access in app settings, then return to retry.',
          openSettings: Geolocator.openAppSettings,
          buttonText: 'Open app settings',
        );
      }
      if (showSettingsDialog && result.status == 'serviceOff') {
        await _showLocationSettingsDialog(
          title: 'Turn on location services',
          message: 'Device location services are off.',
          openSettings: Geolocator.openLocationSettings,
          buttonText: 'Open location settings',
        );
      }
      return false;
    }
    final location = result.point!;
    if (!widget.locationSelection) {
      unawaited(
        _engagement.refresh(
          location: (
            latitude: location.latitude,
            longitude: location.longitude,
          ),
        ),
      );
    }
    setState(() {
      if (!_pickupChosenManually) {
        _invalidateRouteChoice();
        _fromLocation = location;
        _hasPickupLocation = true;
        _setSearchText(
          _fromController,
          '${location.latitude.toStringAsFixed(5)}, ${location.longitude.toStringAsFixed(5)}',
        );
      }
      _currentDeviceLocation = location;
      _isLoading = false;
    });
    _scheduleMapDataSync();
    unawaited(_syncUserLocationPuck());
    unawaited(_saveLastKnownLocation(location));
    if (!_pickupChosenManually) {
      if (_activeField == SearchField.none &&
          _mapPickField == null &&
          !_isMapDragging) {
        _animatedMapMove(location, HomeConstants.DEFAULT_ZOOM, result.heading);
      }
      unawaited(_reverseGeocode(location, overrideField: SearchField.from));
      if (_toLocation != null) unawaited(_fetchRoute());
    } else if (_isLocationSelection && _selectionPoint == null) {
      _animatedMapMove(location, HomeConstants.DEFAULT_ZOOM, result.heading);
    }
    return true;
  }

  Future<bool?> _showLocationSheet({
    required String message,
    String title = 'Allow location access',
    String actionLabel = 'Continue',
    String? secondaryLabel,
  }) async {
    _locationSheetOpen = true;
    try {
      return await LocationAccessSheet.show(
        context,
        title: title,
        message: message,
        actionLabel: actionLabel,
        secondaryLabel: secondaryLabel,
      );
    } finally {
      _locationSheetOpen = false;
    }
  }

  Future<void> _showLocationSettingsDialog({
    required String title,
    required String message,
    required Future<bool> Function() openSettings,
    required String buttonText,
  }) async {
    if (!mounted) return;
    final shouldOpenSettings = await _showLocationSheet(
      title: title,
      message: message,
      actionLabel: buttonText,
      secondaryLabel: 'Not now',
    );
    if (shouldOpenSettings == true) {
      _waitingForLocationSettingsReturn = true;
      final opened = await openSettings();
      if (!opened) _waitingForLocationSettingsReturn = false;
    }
  }

  Future<void> _saveLastKnownLocation(LatLng point) =>
      _controller.saveLocation(point);
  Future<void> _refreshLocation() async {
    if (_isRefreshing) return;
    setState(() {
      _isRefreshing = true;
      _pickupChosenManually = false;
    });
    try {
      await _determinePosition(
        requestPermissionIfDenied: false,
        showSettingsDialog: false,
      );
    } finally {
      if (mounted) setState(() => _isRefreshing = false);
    }
  }

  void _setSearchText(TextEditingController controller, String text) {
    final previous = _isProgrammaticTextChange;
    _isProgrammaticTextChange = true;
    controller.text = text;
    if (identical(controller, _fromController)) {
      _controller.pickupAddress = text;
    } else {
      _controller.dropoffAddress = text;
    }
    _isProgrammaticTextChange = previous;
  }

  // Call inside setState whenever an endpoint changes. A displayed quote must
  // never survive a different pickup/destination or a pending map selection.
  void _invalidateRouteChoice() {
    _routeRequestGeneration++;
    _routePoints = [];
    _routeDistance = null;
    _routeDuration = null;
    _routeError = null;
    _isFetchingRoute = false;
  }

  void _onSearchChanged() {
    _controller.pickupAddress = _fromController.text;
    _controller.dropoffAddress = _toController.text;
    if (_isProgrammaticTextChange) return;
    if (_activeField == SearchField.none) return;
    final field = _activeField;
    final query = _searchControllerFor(field).text.trim();
    if (field == SearchField.from) {
      _controller.pickupCatalogue = null;
    } else {
      _controller.dropoffCatalogue = null;
    }
    final generation = ++_searchGeneration;

    if (_debounce?.isActive ?? false) _debounce!.cancel();
    _pendingSuggestions = null;
    _pendingSuggestionQuery = null;
    _pendingSuggestionField = null;
    if (mounted) {
      setState(() {
        _routeSettleTimer?.cancel();
        _invalidateRouteChoice();
        if (field == SearchField.from) {
          _hasPickupLocation = false;
          _pickupChosenManually = true;
        } else {
          _toLocation = null;
        }
        _suggestions = [];
        _isFetchingSuggestions = false;
      });
      _scheduleMapDataSync();
    }
    if (query.length < 3) return;

    _debounce = Timer(
      LocationSearch.recognizes(query)
          ? const Duration(milliseconds: 180)
          : LocationSearch.typingDelay,
      () {
        _fetchSuggestions(query, field, generation);
      },
    );
  }

  TextEditingController _searchControllerFor(SearchField field) =>
      field == SearchField.from ? _fromController : _toController;

  Future<void> _fetchSuggestions(
    String query,
    SearchField field,
    int generation, {
    bool suggest = true,
  }) async {
    if (generation != _searchGeneration || _activeField != field) return;
    if (mounted) setState(() => _isFetchingSuggestions = true);
    try {
      final pasted = await _controller.repository.resolveLocation(
        query,
        pickup: field == SearchField.from,
        expandShortLinks: !_controller.simulated,
      );
      final place = pasted?.place;
      final data = place == null
          ? await _controller.search(
              pasted?.query ?? query,
              anchor: _lastMapCameraPosition?.target,
              suggest: suggest,
            )
          : const <Map<String, dynamic>>[];
      if (!mounted ||
          generation != _searchGeneration ||
          _activeField != field ||
          _searchControllerFor(field).text.trim() != query) {
        return;
      }
      if (place != null) {
        _onSuggestionSelected(place, exact: true);
      } else {
        _holdOrShowSuggestions(data, query, field);
      }
    } catch (e) {
      if (mounted && generation == _searchGeneration) {
        setState(() => _isFetchingSuggestions = false);
        if (LocationSearch.recognizes(query)) {
          showAppError(context, ApiResult.errorMessage(e));
        }
      }
    }
  }

  void _holdOrShowSuggestions(
    List<dynamic> suggestions,
    String query,
    SearchField field,
  ) {
    final keyboardIsVisible = WidgetsBinding.instance.platformDispatcher.views
        .any((view) => view.viewInsets.bottom > 0);
    if (keyboardIsVisible && !_isLocationSelection) {
      _pendingSuggestions = suggestions;
      _pendingSuggestionQuery = query;
      _pendingSuggestionField = field;
      setState(() => _isFetchingSuggestions = false);
      return;
    }

    setState(() {
      _suggestions = suggestions;
      _isFetchingSuggestions = false;
    });
  }

  void _showPendingSuggestions() {
    final keyboardIsVisible = WidgetsBinding.instance.platformDispatcher.views
        .any((view) => view.viewInsets.bottom > 0);
    if (keyboardIsVisible) return;

    final suggestions = _pendingSuggestions;
    final query = _pendingSuggestionQuery;
    final field = _pendingSuggestionField;
    _pendingSuggestions = null;
    _pendingSuggestionQuery = null;
    _pendingSuggestionField = null;

    if (!mounted || suggestions == null || query == null || field == null) {
      return;
    }
    if (_activeField != field ||
        _searchControllerFor(field).text.trim() != query) {
      return;
    }
    setState(() {
      _suggestions = suggestions;
      _isFetchingSuggestions = false;
    });
  }

  Future<void> _reverseGeocode(
    LatLng location, {
    SearchField? overrideField,
  }) async {
    final targetField = overrideField ?? _activeField;
    if (targetField == SearchField.none) return;

    try {
      final data = await _controller.reverse(location);
      if (mounted) {
        final current = targetField == SearchField.from
            ? _fromLocation
            : _toLocation;
        if ((targetField == SearchField.from && !_hasPickupLocation) ||
            current?.latitude != location.latitude ||
            current?.longitude != location.longitude) {
          return;
        }
        final displayName = data['display_name'] ?? '';
        final shortName = displayName.split(',').first.trim();
        if (shortName.isEmpty) return;

        _isProgrammaticTextChange = true;
        setState(() {
          if (targetField == SearchField.from) {
            _setSearchText(_fromController, shortName);
          } else if (targetField == SearchField.to) {
            _setSearchText(_toController, shortName);
          }
        });
        _scheduleMapDataSync();
        Future.microtask(() => _isProgrammaticTextChange = false);
      }
    } catch (e) {
      // ignore
    }
  }

  Future<void> _fetchRoute() async {
    if (!_hasPickupLocation || _toLocation == null) return;
    final generation = ++_routeRequestGeneration;
    if (mounted) {
      setState(() {
        _isFetchingRoute = true;
        _routeError = null;
      });
    }
    try {
      final route = await _controller.route();
      final geometry = route['geometry'] as List? ?? const [];
      if (geometry.length < 2) throw StateError('Route geometry is empty.');
      final distance = (route['distance_m'] as num?)?.toDouble();
      final duration = (route['duration_s'] as num?)?.toDouble();
      if (distance == null ||
          duration == null ||
          !distance.isFinite ||
          !duration.isFinite ||
          distance <= 0 ||
          duration <= 0) {
        throw StateError('Route measurements are unavailable.');
      }
      if (!mounted || generation != _routeRequestGeneration) return;
      setState(() {
        _routePoints = geometry.map((coordinate) {
          final pair = coordinate as List;
          return LatLng(
            (pair[1] as num).toDouble(),
            (pair[0] as num).toDouble(),
          );
        }).toList();
        _routeDistance = distance;
        _routeDuration = duration;
      });
      _scheduleMapDataSync();
      _animateCameraToBounds();
    } catch (e) {
      if (mounted && generation == _routeRequestGeneration) {
        setState(() {
          _routePoints = [];
          _routeDistance = null;
          _routeDuration = null;
          _routeError =
              'Route unavailable. Retry to get road distance and travel time.';
        });
        _scheduleMapDataSync();
      }
    } finally {
      if (mounted && generation == _routeRequestGeneration) {
        setState(() => _isFetchingRoute = false);
      }
    }
  }

  Map<String, dynamic> get _endpoints => _controller.endpoints;
  LatLng? get _selectionPoint {
    if (!_isLocationSelection) return null;
    return _selectionEditsPickup
        ? (_hasPickupLocation ? _fromLocation : null)
        : _toLocation;
  }

  LatLng get _mapCenter =>
      _selectionPoint ?? _currentDeviceLocation ?? _fromLocation;

  Future<void> _chooseLocations({
    bool pickup = false,
    Map<String, dynamic>? selectionOverride,
  }) async {
    final field = pickup ? SearchField.from : SearchField.to;
    _endpointBeforeSelection = (
      point: pickup ? (_hasPickupLocation ? _fromLocation : null) : _toLocation,
      address: _searchControllerFor(field).text,
      manual: _pickupChosenManually,
      catalogue: pickup
          ? _controller.pickupCatalogue
          : _controller.dropoffCatalogue,
    );
    final override = selectionOverride;
    final overridePoint = override == null
        ? null
        : ridePoint(override['latitude'], override['longitude']);
    setState(() {
      _inlineSelectionField = field;
      _activeField = field;
      _mapPickField = field;
      _isMapDragging = false;
      _suggestions = [];
      _routeSettleTimer?.cancel();
      if (overridePoint != null) {
        final address = '${override?['address'] ?? override?['name'] ?? ''}';
        if (field == SearchField.from) {
          _fromLocation = overridePoint;
          _hasPickupLocation = true;
          _pickupChosenManually = true;
          _setSearchText(_fromController, address);
        } else {
          _toLocation = overridePoint;
          _setSearchText(_toController, address);
        }
      }
    });
    _scheduleMapDataSync();
    final target =
        _selectionPoint ?? _lastMapCameraPosition?.target ?? _mapCenter;
    _animatedMapMove(target, 16, 0);
  }

  void _confirmLocationSelection() {
    final field = _selectionEditsPickup ? SearchField.from : SearchField.to;
    final point = field == SearchField.from ? _fromLocation : _toLocation;
    final address = _searchControllerFor(field).text.trim();
    if (point == null || address.isEmpty || _isMapDragging) return;
    FocusScope.of(context).unfocus();
    if (_inlineSelectionField != null) {
      setState(() {
        if (field == SearchField.from) {
          _fromLocation = point;
          _hasPickupLocation = true;
          _pickupChosenManually = true;
        } else {
          _toLocation = point;
        }
        _inlineSelectionField = null;
        _endpointBeforeSelection = null;
        _activeField = SearchField.none;
        _mapPickField = null;
        _suggestions = [];
      });
      _invalidateRouteChoice();
      _scheduleMapDataSync();
      if (_hasPickupLocation && _toLocation != null) {
        unawaited(_fetchRoute());
      } else {
        _animatedMapMove(point, HomeConstants.DEFAULT_ZOOM, 0);
      }
      return;
    }
    Navigator.pop(
      context,
      RideEndpointSelection(
        field: field,
        point: point,
        address: address,
        catalogue: field == SearchField.from
            ? _controller.pickupCatalogue
            : _controller.dropoffCatalogue,
      ),
    );
  }

  void _cancelInlineLocationSelection() {
    final field = _inlineSelectionField;
    if (field == null) return;
    final previous = _endpointBeforeSelection;
    FocusScope.of(context).unfocus();
    _debounce?.cancel();
    _routeSettleTimer?.cancel();
    setState(() {
      _searchGeneration++;
      _inlineSelectionField = null;
      _endpointBeforeSelection = null;
      _activeField = SearchField.none;
      _mapPickField = null;
      _isMapDragging = false;
      _isFetchingSuggestions = false;
      _suggestions = [];
      if (previous != null) {
        _setSearchText(_searchControllerFor(field), previous.address);
        if (field == SearchField.from) {
          if (previous.point != null) _fromLocation = previous.point!;
          _hasPickupLocation = previous.point != null;
          _pickupChosenManually = previous.manual;
          _controller.pickupCatalogue = previous.catalogue;
        } else {
          _toLocation = previous.point;
          _controller.dropoffCatalogue = previous.catalogue;
        }
      }
    });
    _scheduleMapDataSync();
    if (_hasPickupLocation && _toLocation != null && _routePoints.isEmpty) {
      unawaited(_fetchRoute());
    }
  }

  Future<void> _loadRideQuotes() async {
    if (_isRequestingQuote ||
        _isMapDragging ||
        !_hasPickupLocation ||
        _toLocation == null) {
      return;
    }
    FocusScope.of(context).unfocus();
    if (_isLocationSelection) return;
    setState(() => _isRequestingQuote = true);
    try {
      await _checkTravel();
      if (!mounted) return;
      if (_activeRide != null) {
        _resumeActive();
        return;
      }
      final input = _endpoints;
      final generation = _routeRequestGeneration;
      final quote = await _controller.quote();
      if (!mounted || generation != _routeRequestGeneration) return;
      if ((quote['quotes'] as List? ?? []).isEmpty) {
        throw StateError('No ride options are configured for this route.');
      }
      await showRideSheet(
        (mapBuilder) => VehicleSelectionPage(
          mapBuilder: mapBuilder,
          input: input,
          initialQuote: quote,
          points: List.of(_routePoints),
          repository: _controller.repository,
        ),
      );
    } catch (error) {
      if (mounted) {
        showAppError(context, ApiResult.errorMessage(error));
      }
    } finally {
      if (mounted) setState(() => _isRequestingQuote = false);
    }
  }

  Future<void> showRideSheet(
    Widget Function(Widget Function(Widget)) builder, {
    RouteSettings? settings,
  }) async {
    _cancelInlineLocationSelection();
    setState(() => _rideSheetOpen = true);
    await Navigator.push(
      context,
      RideSheetRoute<void>(
        settings: settings,
        builder: (_) => builder(_rideMapBuilder),
      ),
    );
  }

  void showDemoLocationPicker(Map<String, dynamic> pickup) {
    unawaited(_chooseLocations(pickup: true, selectionOverride: pickup));
  }

  void closeDemoLocationPicker() => _cancelInlineLocationSelection();

  Widget _rideMapBuilder(Widget map) {
    if (map is! RiderTripMap) return const SizedBox.shrink();
    return reportRideSheetMap(map, (next) {
      if (!mounted || !_rideSheetOpen) return;
      final previous = _rideSheetMap;
      _rideSheetMap = next;
      if (previous?.phase != next.phase ||
          previous?.recenter != next.recenter ||
          previous?.pickup != next.pickup ||
          previous?.dropoff != next.dropoff ||
          (previous?.driver == null && next.driver != null)) {
        _frameRideSheet(next);
      }
      _scheduleMapDataSync();
    });
  }

  void _frameRideSheet(RiderTripMap map) {
    final toDestination = {'IN_PROGRESS', 'COMPLETED'}.contains(map.phase);
    final toPickup = {
      'DRIVER_ASSIGNED',
      'DRIVER_ARRIVING',
      'DRIVER_WAITING',
    }.contains(map.phase);
    _animateCameraToBounds([
      if (!toDestination) map.pickup,
      if (!toPickup) map.dropoff,
      if (map.driver != null) map.driver!,
    ]);
  }

  void _animateCameraToBounds([List<LatLng>? points]) {
    final route = points ?? _routePoints;
    if (route.isEmpty) return;
    final controller = _mapController;
    if (controller == null) return;
    final lat = route.map((p) => p.latitude);
    final lon = route.map((p) => p.longitude);
    unawaited(
      _animateCamera(
        CameraUpdate.newLatLngBounds(
          LatLngBounds(
            southwest: LatLng(
              lat.reduce(math.min) - .0002,
              lon.reduce(math.min) - .0002,
            ),
            northeast: LatLng(
              lat.reduce(math.max) + .0002,
              lon.reduce(math.max) + .0002,
            ),
          ),
          left: 40.r,
          top: 70.r,
          right: 40.r,
          bottom: 100.r,
        ),
      ),
    );
  }

  Future<void> _animateCamera(CameraUpdate update) async {
    final controller = _mapController;
    if (controller == null) return;
    final animation = ++_cameraAnimation;
    _isProgrammaticMapMove = true;
    try {
      await controller.animateCamera(
        update,
        duration: const Duration(milliseconds: 900),
      );
    } catch (error) {
      debugPrint('MapLibre camera update failed: $error');
    } finally {
      if (animation == _cameraAnimation) _isProgrammaticMapMove = false;
    }
  }

  Future<void> _onCatalogueMapClick(math.Point<double> screen, LatLng _) async {
    if (_activeRide != null || _rideSheetOpen || _locationSheetOpen) return;
    final id = await _catalogueLayer?.placeAt(screen);
    if (mounted && id != null) await _selectCataloguePlace(id);
  }

  Future<void> _selectCataloguePlace(String id) async {
    if (_locationSheetOpen) return;
    final field = _isLocationSelection
        ? (_selectionEditsPickup ? SearchField.from : SearchField.to)
        : (_activeField == SearchField.none ? SearchField.to : _activeField);
    final generation = _searchGeneration;
    _locationSheetOpen = true;
    try {
      final place = await _controller.catalogue.detail(id);
      if (!mounted || generation != _searchGeneration) return;
      FocusScope.of(context).unfocus();
      if (!mounted) return;
      final result = await showCataloguePlaceSheet(
        context,
        place: place,
        repository: _controller.catalogue,
        pickup: field == SearchField.from,
      );
      if (!mounted || result == null || generation != _searchGeneration) return;
      if (!_isLocationSelection) _activeField = field;
      _onSuggestionSelected(result, exact: true);
    } catch (error) {
      if (mounted) showAppError(context, ApiResult.errorMessage(error));
    } finally {
      _locationSheetOpen = false;
    }
  }

  void _onSuggestionSelected(dynamic suggestion, {bool exact = false}) {
    if (suggestion['catalogue_place_id'] case final String id) {
      unawaited(_selectCataloguePlace(id));
      return;
    }
    _debounce?.cancel();
    _routeSettleTimer?.cancel();
    _routeRequestGeneration++;
    _searchGeneration++;
    _pendingSuggestions = null;
    _pendingSuggestionQuery = null;
    _pendingSuggestionField = null;
    final field = _isLocationSelection
        ? (_selectionEditsPickup ? SearchField.from : SearchField.to)
        : _activeField;
    final displayName = '${suggestion['display_name'] ?? ''}';
    final shortName = exact
        ? displayName.substring(0, math.min(displayName.length, 300))
        : displayName.split(',').first;

    final lat = _coordinateValue(suggestion['lat']);
    final lon = _coordinateValue(suggestion['lon']);
    if (lat == null ||
        lon == null ||
        !lat.isFinite ||
        !lon.isFinite ||
        lat.abs() > 90 ||
        lon.abs() > 180) {
      return;
    }
    final newLoc = LatLng(lat, lon);

    setState(() {
      _suggestions = [];
      _isFetchingSuggestions = false;
      _invalidateRouteChoice();
      _isMapDragging = false;
      _mapPickField = _isLocationSelection ? field : null;
      if (field == SearchField.from) {
        _setSearchText(_fromController, shortName);
        _fromLocation = newLoc;
        _controller.pickupCatalogue =
            suggestion['catalogue'] as Map<String, dynamic>?;
        _hasPickupLocation = true;
        _pickupChosenManually = true;
        _fromFocus.unfocus();
      } else if (field == SearchField.to) {
        _setSearchText(_toController, shortName);
        _toLocation = newLoc;
        _controller.dropoffCatalogue =
            suggestion['catalogue'] as Map<String, dynamic>?;
        _toFocus.unfocus();
      }
      _activeField = _isLocationSelection ? field : SearchField.none;
    });
    _scheduleMapDataSync();

    if (_isLocationSelection || !(_hasPickupLocation && _toLocation != null)) {
      _animatedMapMove(newLoc, 16.0, 0.0);
    }

    if (!_isLocationSelection && _hasPickupLocation && _toLocation != null) {
      _fetchRoute();
    }
  }

  void _animatedMapMove(
    LatLng destLocation,
    double destZoom,
    double destRotation,
  ) {
    unawaited(
      _animateCamera(
        CameraUpdate.newCameraPosition(
          CameraPosition(
            target: destLocation,
            zoom: destZoom,
            bearing: destRotation,
            tilt: _isLocationSelection ? 0 : HomeConstants.MAP_TILT,
          ),
        ),
      ),
    );
  }

  void _onMapCreated(MapLibreMapController controller) {
    if (!_mapMounted) return;
    _mapController = controller;
    final restored =
        _lastMapCameraPosition ??
        CameraPosition(
          target: _mapCenter,
          zoom: HomeConstants.DEFAULT_ZOOM,
          tilt: HomeConstants.MAP_TILT,
        );
    _isProgrammaticMapMove = true;
    unawaited(() async {
      try {
        await controller.moveCamera(CameraUpdate.newCameraPosition(restored));
      } finally {
        _isProgrammaticMapMove = false;
      }
    }());
  }

  Future<void> _onMapStyleLoaded() async {
    final controller = _mapController;
    if (controller == null) return;
    try {
      if (!_controller.simulated) {
        _catalogueLayer ??= CatalogueMapLayer(_controller.catalogue);
        final layer = _catalogueLayer!;
        // Install the place layers before ride layers keep their drawing order.
        await layer.attach(controller, load: false);
      }
      _mapMarkerIconScale = .125;
      await controller.addGeoJsonSource('home-route', _emptyFeatureCollection);
      await controller.addLineLayer(
        'home-route',
        'home-route-line',
        LineLayerProperties(
          lineColor: '#4258ED',
          lineWidth: 5.r,
          lineCap: 'round',
          lineJoin: 'round',
        ),
        enableInteraction: false,
      );
      final greenPin = await RideMapPinAssets.green();
      await controller.addImage('ride-pin-green', greenPin);
      await controller.addImage('ride-pin-red', await RideMapPinAssets.red());
      final car = await rootBundle.load('assets/images/ride_car_marker.png');
      await controller.addImage(
        'ride-vehicle',
        car.buffer.asUint8List(car.offsetInBytes, car.lengthInBytes),
      );
      await controller.setSymbolIconAllowOverlap(true);
      await controller.setSymbolIconIgnorePlacement(true);
      await controller.setSymbolTextAllowOverlap(true);
      await controller.setSymbolTextIgnorePlacement(true);
      if (!mounted || !_mapMounted || !identical(_mapController, controller)) {
        return;
      }
      setState(() {
        _greenPin = greenPin;
        _mapStyleReady = true;
      });
      await _syncMapData();
      await _syncUserLocationPuck();
      final layer = _catalogueLayer;
      if (layer != null) unawaited(layer.refresh());
      final ride = _rideSheetMap;
      if (ride != null) _frameRideSheet(ride);
    } catch (error) {
      debugPrint('MapLibre style setup failed: $error');
    }
  }

  Future<void> _syncUserLocationPuck() async {
    final controller = _mapController;
    final location = _currentDeviceLocation;
    if (!_mapStyleReady || controller == null || location == null) return;

    try {
      await controller.updateManualLocation(
        ManualLocationUpdate(target: location),
      );
    } catch (error) {
      debugPrint('MapLibre user location update failed: $error');
    }
  }

  void _onMapCameraMove(CameraPosition position) {
    _lastMapCameraPosition = position;
    final pickField =
        _mapPickField ??
        (_activeField == SearchField.none ? null : _activeField);
    if (_isProgrammaticMapMove || pickField == null) return;
    _pendingMapCenter = position.target;
    _routeRequestGeneration++;
    if (!_isMapDragging && mounted) {
      _debounce?.cancel();
      _searchGeneration++;
      setState(() {
        _isMapDragging = true;
        _isFetchingSuggestions = false;
        _invalidateRouteChoice();
        if (pickField == SearchField.from) {
          _controller.pickupCatalogue = null;
          _hasPickupLocation = false;
          _pickupChosenManually = true;
        }
        if (pickField == SearchField.to) _controller.dropoffCatalogue = null;
        _suggestions = [];
      });
      _scheduleMapDataSync();
    }
    _routeSettleTimer?.cancel();
    _routeSettleTimer = Timer(const Duration(seconds: 3), () async {
      final center = _pendingMapCenter;
      if (center == null || !mounted) return;
      final settledField =
          _mapPickField ??
          (_activeField == SearchField.none ? null : _activeField);
      if (settledField == null) return;
      setState(() {
        _isMapDragging = false;
        if (settledField == SearchField.from) {
          _fromLocation = center;
          _hasPickupLocation = true;
          _pickupChosenManually = true;
          _setSearchText(
            _fromController,
            '${center.latitude.toStringAsFixed(5)}, ${center.longitude.toStringAsFixed(5)}',
          );
        } else if (settledField == SearchField.to) {
          _toLocation = center;
          _setSearchText(
            _toController,
            '${center.latitude.toStringAsFixed(5)}, ${center.longitude.toStringAsFixed(5)}',
          );
        }
        _activeField = SearchField.none;
      });
      _fromFocus.unfocus();
      _toFocus.unfocus();
      _scheduleMapDataSync();
      await _reverseGeocode(center, overrideField: settledField);
      if (mounted && !_isLocationSelection && _toLocation != null) {
        await _fetchRoute();
      }
    });
  }

  void _scheduleMapDataSync() {
    _mapDataSyncTimer?.cancel();
    _mapDataSyncTimer = Timer(const Duration(milliseconds: 80), _syncMapData);
  }

  Future<void> _syncMapData() async {
    final controller = _mapController;
    if (!_mapStyleReady || controller == null) return;

    final ride = _rideSheetMap;
    final points = _isLocationSelection
        ? const <LatLng>[]
        : (ride?.points ?? _routePoints);
    final routeFeatures = points.length < 2
        ? <Map<String, dynamic>>[]
        : [
            {
              'type': 'Feature',
              'properties': <String, dynamic>{},
              'geometry': {
                'type': 'LineString',
                'coordinates': points
                    .map((point) => [point.longitude, point.latitude])
                    .toList(),
              },
            },
          ];
    final markerSymbols = <SymbolOptions>[];
    if (ride != null) {
      markerSymbols.addAll([
        _markerSymbol(ride.pickup, 'ride-pin-green'),
        _markerSymbol(ride.dropoff, 'ride-pin-red'),
        if (ride.driver != null)
          SymbolOptions(
            geometry: ride.driver!,
            iconImage: 'ride-vehicle',
            iconSize: .125,
            textField: ride.driverLabel,
            textOffset: const Offset(0, 2),
          ),
      ]);
    }
    if (ride == null &&
        !_isLocationSelection &&
        _hasPickupLocation &&
        _pickupChosenManually &&
        !(_isMapDragging && _mapPickField == SearchField.from)) {
      markerSymbols.add(_markerSymbol(_fromLocation, 'ride-pin-green'));
    }
    if (ride == null &&
        !_isLocationSelection &&
        _toLocation != null &&
        !(_isMapDragging && _mapPickField == SearchField.to)) {
      markerSymbols.add(_markerSymbol(_toLocation!, 'ride-pin-red'));
    }
    try {
      await controller.setGeoJsonSource('home-route', {
        'type': 'FeatureCollection',
        'features': routeFeatures,
      });
      await controller.clearSymbols();
      if (markerSymbols.isNotEmpty) {
        await controller.addSymbols(markerSymbols);
      }
    } catch (error) {
      debugPrint('MapLibre feature update failed: $error');
    }
  }

  SymbolOptions _markerSymbol(LatLng point, String icon) => SymbolOptions(
    geometry: point,
    iconImage: icon,
    iconSize: _mapMarkerIconScale,
    iconAnchor: 'bottom',
  );

  double? _coordinateValue(dynamic value) =>
      value is num ? value.toDouble() : double.tryParse('${value ?? ''}');

  static const Map<String, dynamic> _emptyFeatureCollection = {
    'type': 'FeatureCollection',
    'features': <Map<String, dynamic>>[],
  };

  @override
  Widget build(BuildContext context) {
    final mapHeight = MediaQuery.sizeOf(context).height * .80;
    return PopScope<void>(
      canPop: _inlineSelectionField == null,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _cancelInlineLocationSelection();
      },
      child: AnnotatedRegion<SystemUiOverlayStyle>(
        value: SystemUiOverlayStyle.dark.copyWith(
          statusBarColor: Colors.transparent,
          statusBarIconBrightness: Brightness.dark,
          statusBarBrightness: Brightness.light,
          systemNavigationBarColor: Colors.white,
          systemNavigationBarIconBrightness: Brightness.dark,
          systemNavigationBarDividerColor: Colors.white,
          systemNavigationBarContrastEnforced: false,
        ),
        child: SolidScope(
          child: Scaffold(
            resizeToAvoidBottomInset: false,
            key: _scaffoldKey,
            backgroundColor: RideTokens.canvas,
            body: Stack(
              children: [
                // Layer 0: tilted vector map with 3D buildings.
                if (_mapMounted)
                  Positioned(
                    top: 0,
                    left: 0,
                    right: 0,
                    height: mapHeight,
                    child: (widget.mapBuilder ?? (map) => map)(
                      MapLibreMap(
                        initialCameraPosition: CameraPosition(
                          target:
                              _lastMapCameraPosition?.target ??
                              _pendingMapCenter ??
                              _mapCenter,
                          zoom:
                              _lastMapCameraPosition?.zoom ??
                              HomeConstants.DEFAULT_ZOOM,
                          bearing: _lastMapCameraPosition?.bearing ?? 0,
                          tilt:
                              _lastMapCameraPosition?.tilt ??
                              HomeConstants.MAP_TILT,
                        ),
                        styleString: HomeConstants.MAP_STYLE_URL,
                        locationSource: const ManualLocationSource(),
                        myLocationEnabled: true,
                        myLocationRenderMode: MyLocationRenderMode.normal,
                        onMapCreated: _onMapCreated,
                        onStyleLoadedCallback: _onMapStyleLoaded,
                        onCameraMove: _onMapCameraMove,
                        onCameraIdle: () {
                          final layer = _catalogueLayer;
                          if (layer != null) unawaited(layer.refresh());
                        },
                        onMapClick: _onCatalogueMapClick,
                        trackCameraPosition: true,
                        tiltGesturesEnabled: true,
                        attributionButtonPosition:
                            AttributionButtonPosition.topRight,
                        // Keep the map surface clear of attribution overlays.
                        attributionButtonMargins: const math.Point<double>(
                          -1000,
                          -1000,
                        ),
                      ),
                    ),
                  )
                else
                  Positioned(
                    top: 0,
                    left: 0,
                    right: 0,
                    height: mapHeight,
                    child: const ColoredBox(color: Colors.white),
                  ),

                if (_mapMounted)
                  Positioned(
                    right: 12,
                    top: MediaQuery.paddingOf(context).top + 54,
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 210),
                      child: CatalogueMapCredit(layer: _catalogueLayer),
                    ),
                  ),

                if (_isLocationSelection && _mapPickField != null)
                  Positioned(
                    top: 0,
                    left: 0,
                    right: 0,
                    height: mapHeight,
                    child: IgnorePointer(
                      child: Center(
                        child: AnimatedContainer(
                          duration: const Duration(milliseconds: 180),
                          transform: Matrix4.translationValues(
                            0,
                            _isMapDragging ? -7.5.r : 0,
                            0,
                          ),
                          child: Transform.translate(
                            offset: Offset(0, -16.r),
                            child: Image(
                              key: const ValueKey(
                                'home-location-selection-pin',
                              ),
                              image:
                                  _mapPickField == SearchField.from &&
                                      _greenPin != null
                                  ? MemoryImage(_greenPin!)
                                  : const AssetImage(
                                      RideMapPinAssets.assetPath,
                                    ),
                              color:
                                  _mapPickField == SearchField.from &&
                                      _greenPin == null
                                  ? const Color(0xFF28A455)
                                  : null,
                              width: 32.r,
                              height: 32.r,
                              fit: BoxFit.contain,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),

                if (!_rideSheetOpen) ...[
                  // Layer 1: Top Action Buttons
                  _buildLayer1(context),
                  if (kDebugMode &&
                      widget.showDemoLauncher &&
                      !_isLocationSelection &&
                      !(DataSourceScope.read(context)?.isDemo ?? false))
                    Positioned(
                      top:
                          MediaQuery.paddingOf(context).top +
                          (_activeRide == null ? 80 : 145),
                      left: 20,
                      child: DemoLauncher(mapBuilder: widget.mapBuilder),
                    ),
                  if (_activeRide != null)
                    Positioned(
                      top: MediaQuery.paddingOf(context).top + 80.r,
                      left: 20.r,
                      right: 80.r,
                      child: SolidButton(
                        onPressed: _resumeActive,
                        icon: const Icon(Icons.directions_car_outlined),
                        text: _activeRide?['status'] == 'COMPLETED'
                            ? 'Resume ride payment'
                            : 'Resume your active trip',
                      ),
                    ),

                  // Layer 2: Bottom Sheet
                  _buildLayer2(context),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildLayer1(BuildContext context) {
    if (_isLocationSelection) {
      return Positioned(
        top: MediaQuery.paddingOf(context).top + 10.r,
        left: 20.r,
        child: SolidIconButton(
          icon: Icons.chevron_left,
          tooltip: 'Back to ride planning',
          onPressed: () => Navigator.maybePop(context),
        ),
      );
    }
    return Positioned(
      top: MediaQuery.paddingOf(context).top + 10.r,
      left: 20.r,
      right: 20.r,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          // Profile Button
          GestureDetector(
            onTap: () async {
              await Navigator.pushNamed(context, AppRoutes.settings);
              if (mounted) await _loadProfileAvatar();
            },
            child: _buildMapControl(
              child: _profileAvatarUrl == null
                  ? Icon(
                      Icons.person_outline,
                      size: 25.r,
                      color: Colors.black87,
                    )
                  : ClipOval(
                      child: Image.network(
                        _profileAvatarUrl!,
                        width: 44.r,
                        height: 44.r,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) => Icon(
                          Icons.person_outline,
                          size: 25.r,
                          color: Colors.black87,
                        ),
                      ),
                    ),
            ),
          ),
          HomeStreakButton(_engagement),
        ],
      ),
    );
  }

  Widget _buildMapControl({required Widget child}) {
    return SizedBox(
      width: 50.r,
      height: 50.r,
      child: SolidSurface(
        radius: 99,
        padding: EdgeInsets.zero,
        child: Center(child: child),
      ),
    );
  }

  Widget _buildLayer2(BuildContext context) {
    final locationsSelected =
        _hasPickupLocation &&
        _toLocation != null &&
        _fromController.text.trim().isNotEmpty &&
        _toController.text.trim().isNotEmpty;
    final valid = locationsSelected && !_isMapDragging && !_isFetchingRoute;
    final selectedField = _selectionEditsPickup
        ? SearchField.from
        : SearchField.to;
    final selectedPoint = selectedField == SearchField.from
        ? (_hasPickupLocation ? _fromLocation : null)
        : _toLocation;
    final selectionReady =
        selectedPoint != null &&
        _searchControllerFor(selectedField).text.trim().isNotEmpty &&
        !_isMapDragging;
    final keyboard = MediaQuery.viewInsetsOf(context).bottom;
    final screenHeight = MediaQuery.sizeOf(context).height;
    final available = math.max(
      0.0,
      screenHeight - keyboard - MediaQuery.paddingOf(context).top - 100,
    );
    final sheetLimit = _isLocationSelection && keyboard > 0
        ? math.min(
            available,
            math.max(124.0, screenHeight * .60 - keyboard - 28),
          )
        : available;
    return Positioned(
      bottom: keyboard,
      left: 0,
      right: 0,
      child: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: sheetLimit),
        child: SingleChildScrollView(
          key: const ValueKey('home-booking-overlay'),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (!_isLoading && keyboard == 0)
                Padding(
                  padding: const EdgeInsets.only(
                    right: HomeOfferStrip.horizontalInset,
                    bottom: HomeOfferStrip.gap,
                  ),
                  child: Align(
                    alignment: Alignment.centerRight,
                    child: SolidIconButton(
                      icon: Icons.my_location,
                      tooltip: 'Current location',
                      onPressed: _isRefreshing ? null : _refreshLocation,
                      iconContent: _isRefreshing
                          ? const AppSkeleton(
                              label: 'Refreshing location',
                              child: SkeletonBox(
                                width: 20,
                                height: 20,
                                circle: true,
                              ),
                            )
                          : null,
                    ),
                  ),
                ),
              if (!_isLocationSelection && _homeSavedPlaces.isNotEmpty) ...[
                _buildPlaceStrip(context),
                const SizedBox(height: HomeOfferStrip.gap),
              ],
              if (!_isLocationSelection && _activeRide == null && keyboard == 0)
                HomeOfferStrip(_engagement),
              RideStagePanel(
                key: const ValueKey('home-route-panel'),
                header: RideArrivalStrip(
                  label: _isLocationSelection
                      ? 'Choose ${_selectionEditsPickup ? 'pickup' : 'drop-off'}'
                      : _routeDuration == null
                      ? 'Plan your ride'
                      : 'Estimated trip time',
                  value: _isLocationSelection
                      ? _selectionEditsPickup
                            ? 'Pickup'
                            : 'Drop-off'
                      : _routeDuration == null
                      ? 'Select route'
                      : rideDuration(_routeDuration),
                ),
                blackHeight: RideArrivalStrip.heightFor(context),
                padding: EdgeInsets.fromLTRB(
                  18,
                  12,
                  18,
                  18 +
                      (keyboard == 0
                          ? MediaQuery.paddingOf(context).bottom
                          : 0),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Center(
                      child: Container(
                        width: 36,
                        height: 4,
                        margin: const EdgeInsets.only(bottom: 14),
                        decoration: BoxDecoration(
                          color: RideTokens.muted.withValues(alpha: .3),
                          borderRadius: BorderRadius.circular(9),
                        ),
                      ),
                    ),
                    if (_isLocationSelection) ...[
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: _buildSearchField(
                              label: _selectionEditsPickup
                                  ? 'Pickup'
                                  : 'Drop-off',
                              controller: _selectionEditsPickup
                                  ? _fromController
                                  : _toController,
                              focusNode: _selectionEditsPickup
                                  ? _fromFocus
                                  : _toFocus,
                              field: selectedField,
                            ),
                          ),
                          const SizedBox(width: 8),
                          _homePlaceShortcut(),
                        ],
                      ),
                      if (_isMapDragging) ...[
                        const SizedBox(height: 10),
                        const Text(
                          'Move the map to place the pin, then wait for the address to update.',
                          style: TextStyle(
                            fontSize: 12,
                            color: RideTokens.muted,
                          ),
                        ),
                      ],
                      const SizedBox(height: 10),

                      if (_isFetchingSuggestions) const RideFlowSkeleton(),
                      if (_suggestions.isNotEmpty)
                        ..._suggestions.map(_buildSuggestionRow),
                      if (_suggestions.isEmpty && !_isFetchingSuggestions)
                        for (final place in _savedPlaces.take(3))
                          _buildSavedPlaceSuggestion(place),
                    ] else ...[
                      _endpointRow(
                        'Pickup',
                        _fromController.text,
                        Icons.gps_fixed,
                        () => _chooseLocations(pickup: true),
                      ),
                      const Divider(height: 20),
                      _endpointRow(
                        'Drop-off',
                        _toController.text,
                        Icons.route,
                        () => _chooseLocations(),
                      ),
                    ],
                    if (_isFetchingRoute || _routeError != null)
                      RideRouteUpdate(
                        onRetry: _isFetchingRoute ? null : _fetchRoute,
                      ),
                    if (_isLocationSelection && selectionReady) ...[
                      const SizedBox(height: 20),
                      SizedBox(
                        height: 60,
                        child: SolidButton(
                          text:
                              'Confirm ${_selectionEditsPickup ? 'pickup' : 'drop-off'}',
                          onPressed: _confirmLocationSelection,
                        ),
                      ),
                    ] else if (!_isLocationSelection && locationsSelected) ...[
                      const SizedBox(height: 10),
                      RideSwipeButton(
                        enabled: valid && !_isRequestingQuote,
                        busy: _isRequestingQuote,
                        onSwipe: _loadRideQuotes,
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildPlaceStrip(BuildContext context) => SizedBox(
    key: const ValueKey('home-place-strip'),
    height: PlaceCard.compactHeight(context),
    child: ListView.separated(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      scrollDirection: Axis.horizontal,
      itemCount: _homeSavedPlaces.length.clamp(0, 8),
      separatorBuilder: (_, _) => const SizedBox(width: 10),
      itemBuilder: (_, i) => SizedBox(
        width: 236,
        child: PlaceCard(
          compact: true,
          place: _homeSavedPlaces[i],
          onTap: () async {
            final place = _homeSavedPlaces[i];
            final point = ridePoint(place['latitude'], place['longitude']);
            if (point == null) return;
            await _chooseLocations(
              selectionOverride: {
                'address':
                    '${place['name'] ?? place['label'] ?? place['address']}',
                'latitude': point.latitude,
                'longitude': point.longitude,
              },
            );
          },
        ),
      ),
    ),
  );

  Widget _homePlaceShortcut() => SizedBox(
    width: 57,
    height: 57,
    child: Material(
      color: const Color(0xFFF1F2F4),
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        key: const ValueKey('location-home-shortcut'),
        borderRadius: BorderRadius.circular(12),
        onTap: _selectSavedHome,
        child: const Icon(Icons.home_rounded, color: Colors.black, size: 21),
      ),
    ),
  );

  void _selectSavedHome() {
    final home = _savedPlaces.cast<Map<String, dynamic>?>().firstWhere(
      (place) =>
          '${place?['place_type'] ?? ''}'.toUpperCase() == 'HOME' ||
          '${place?['label'] ?? place?['name'] ?? ''}'.trim().toLowerCase() ==
              'home',
      orElse: () => null,
    );
    if (home == null) {
      showAppError(context, 'Save a Home place to use this shortcut.');
      return;
    }
    _onSuggestionSelected({
      'display_name': home['address'] ?? home['label'] ?? 'Home',
      'lat': '${home['latitude']}',
      'lon': '${home['longitude']}',
    });
  }

  Widget _buildSavedPlaceSuggestion(Map<String, dynamic> place) =>
      _buildLocationSuggestion(
        title: '${place['label'] ?? place['name'] ?? 'Saved place'}',
        subtitle: '${place['address'] ?? ''}',
        icon: Icons.bookmark_outline,
        onTap: () => _onSuggestionSelected({
          'display_name': place['address'] ?? place['label'],
          'lat': '${place['latitude']}',
          'lon': '${place['longitude']}',
        }),
      );

  Widget _buildSuggestionRow(dynamic raw) {
    final item = rideMap(raw);
    if (item['catalogue_place_id'] is String) {
      return _buildLocationSuggestion(
        title: '${item['name']}',
        subtitle: '${item['address']}',
        markerIconUrl: item['marker_icon_url'],
        category: item['category'],
        onTap: () => _onSuggestionSelected(item),
      );
    }
    final fullName = '${item['display_name'] ?? ''}'.trim();
    final parts = fullName.split(',').map((part) => part.trim()).toList();
    final title = parts.isEmpty || parts.first.isEmpty
        ? 'Suggested location'
        : parts.first;
    final address = parts.skip(1).where((part) => part.isNotEmpty).join(', ');
    final subtitle = [
      if (address.isNotEmpty) address,
      if (item['attribution'] == 'GeoNames') 'GeoNames',
    ].join(' · ');
    final distance = item['distance'] ?? item['distance_text'];
    return _buildLocationSuggestion(
      title: title,
      subtitle: subtitle,
      distance: distance == null ? null : '$distance',
      onTap: () => _onSuggestionSelected(item),
    );
  }

  Widget _buildLocationSuggestion({
    required String title,
    required String subtitle,
    required VoidCallback onTap,
    IconData icon = Icons.location_on,
    Object? markerIconUrl,
    Object? category,
    String? distance,
  }) => InkWell(
    onTap: onTap,
    borderRadius: BorderRadius.circular(12),
    child: Padding(
      padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 4),
      child: Row(
        children: [
          CatalogueMarkerIcon(
            url: markerIconUrl,
            category: category,
            size: 24,
            fallback: Icon(icon, size: 21, color: const Color(0xFFB5B8BF)),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w500,
                  ),
                ),

                if (subtitle.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 12,
                      color: RideTokens.muted,
                    ),
                  ),
                ],
              ],
            ),
          ),
          if (distance != null) ...[
            const SizedBox(width: 8),
            Text(
              distance,
              style: const TextStyle(fontSize: 12, color: RideTokens.muted),
            ),
          ],
        ],
      ),
    ),
  );

  Widget _endpointRow(
    String label,
    String value,
    IconData icon,
    VoidCallback onTap,
  ) => InkWell(
    onTap: onTap,
    borderRadius: BorderRadius.circular(16),
    child: Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          Icon(icon, color: RideTokens.accent),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(fontSize: 12, color: RideTokens.muted),
                ),
                Text(
                  value.isEmpty ? 'Choose location' : value,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ),
          const Icon(Icons.chevron_right),
        ],
      ),
    ),
  );

  void _activateEndpoint(SearchField field) {
    if (_activeField != field) {
      _debounce?.cancel();
      _searchGeneration++;
      _pendingSuggestions = null;
      _pendingSuggestionQuery = null;
      _pendingSuggestionField = null;
      setState(() {
        _suggestions = [];
        _isFetchingSuggestions = false;
      });
    }
    setState(() {
      _activeField = field;
      _mapPickField = _isLocationSelection ? field : null;
    });
  }

  Widget _buildSearchField({
    required String label,
    required TextEditingController controller,
    required FocusNode focusNode,
    required SearchField field,
  }) => Semantics(
    label: '$label location',
    child: TextField(
      controller: controller,
      focusNode: focusNode,
      decoration: InputDecoration(
        hintText: 'Where do you want to go?',
        filled: true,
        fillColor: const Color(0xFFF1F2F4),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 16,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide.none,
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide.none,
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide.none,
        ),
      ),
      onTap: () => _activateEndpoint(field),
      onSubmitted: (value) {
        focusNode.unfocus();
        final query = value.trim();
        if (query.length >= 3 &&
            _activeField == field &&
            _suggestions.isEmpty &&
            (_pendingSuggestions?.isNotEmpty != true)) {
          _debounce?.cancel();
          unawaited(
            _fetchSuggestions(
              query,
              field,
              ++_searchGeneration,
              suggest: false,
            ),
          );
        }
        _showPendingSuggestions();
      },
    ),
  );
}
