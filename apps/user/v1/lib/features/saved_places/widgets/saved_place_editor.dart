import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/features/city_catalogue/catalogue_marker_icon.dart';
import 'package:user/features/saved_places/controllers/saved_place_editor_controller.dart';
import 'package:user/components/ui/glass_dropdown.dart';
import 'package:user/components/ui/app_skeleton.dart';
import 'package:user/components/ui/liquid_glass.dart';
import 'dart:async';
import 'package:flutter/material.dart';
import 'package:maplibre_gl/maplibre_gl.dart';
import 'package:user/features/rides/ride_display.dart';
import 'package:user/features/user_app/user_app.repo.dart';
import 'package:user/features/user_app/location_search.dart';

class SavedPlaceEditor extends StatefulWidget {
  final Map<String, dynamic>? initial;
  final UserAppRepository repository;
  const SavedPlaceEditor({super.key, this.initial, required this.repository});
  @override
  State<SavedPlaceEditor> createState() => _PlaceEditorState();
}

class _PlaceEditorState extends State<SavedPlaceEditor> {
  late final _controller = SavedPlaceEditorController(
    widget.initial,
    widget.repository,
  )..addListener(_controllerChanged);
  void _controllerChanged() {
    if (mounted) setState(() {});
  }

  final _form = GlobalKey<FormState>();
  late final _label = TextEditingController(
    text: '${widget.initial?['label'] ?? ''}',
  );
  late final _address = TextEditingController(
    text: '${widget.initial?['address'] ?? ''}',
  );
  String get _type => _controller.type;
  set _type(String value) => _controller.type = value;
  LatLng? get _selected => _controller.selected;
  set _selected(LatLng? value) => _controller.selected = value;
  Timer? _debounce;
  int get _generation => _controller.generation;
  set _generation(int value) => _controller.generation = value;
  bool get _searching => _controller.searching;
  set _searching(bool value) => _controller.searching = value;
  String? get _error => _controller.error;
  set _error(String? value) => _controller.error = value;
  List<Map<String, dynamic>> get _results => _controller.results;
  set _results(List<Map<String, dynamic>> value) => _controller.results = value;
  bool get _hasChangesOrInput {
    final initial = widget.initial;
    final point = _selected;
    if (initial == null) {
      return _label.text.trim().isNotEmpty ||
          _address.text.trim().isNotEmpty ||
          point != null;
    }
    return _label.text.trim() != '${initial['label'] ?? ''}'.trim() ||
        _address.text.trim() != '${initial['address'] ?? ''}'.trim() ||
        _type != '${initial['place_type'] ?? 'OTHER'}' ||
        (point != null &&
            (point.latitude != rideNumber(initial['latitude']) ||
                point.longitude != rideNumber(initial['longitude'])));
  }

  void _change(String value, {bool submit = false}) {
    _debounce?.cancel();
    final generation = ++_generation;
    setState(() {
      _selected = null;
      _results = [];
      _error = null;
      _searching = false;
    });
    if (value.trim().length < 3) return;
    _debounce = Timer(
      LocationSearch.recognizes(value)
          ? const Duration(milliseconds: 180)
          : submit
          ? Duration.zero
          : LocationSearch.typingDelay,
      () => _search(value.trim(), generation, suggest: !submit),
    );
  }

  Future<void> _search(
    String query,
    int generation, {
    required bool suggest,
  }) async {
    final place = await _controller.search(query, generation, suggest: suggest);
    if (mounted && generation == _generation && place != null) _choose(place);
  }

  void _choose(Map<String, dynamic> place) {
    _debounce?.cancel();
    _generation++;
    final name = '${place['display_name']}'.trim();
    setState(() {
      _selected = ridePoint(place['lat'], place['lon']);
      _address.text = name.length > 300 ? name.substring(0, 300) : name;
      _results = [];
      _searching = false;
    });
    FocusScope.of(context).unfocus();
  }

  @override
  void dispose() {
    _controller.removeListener(_controllerChanged);
    _controller.dispose();
    _generation++;
    _debounce?.cancel();
    _label.dispose();
    _address.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => LiquidGlassDialog(
    title: Text(
      widget.initial == null ? 'Add saved place' : 'Edit saved place',
    ),
    content: SingleChildScrollView(
      child: Form(
        key: _form,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextFormField(
              controller: _label,
              maxLength: 80,
              onChanged: (_) => setState(() {}),
              decoration: const InputDecoration(labelText: 'Label'),
              validator: (v) =>
                  v == null || v.trim().isEmpty ? 'Enter a label' : null,
            ),
            const SizedBox(height: 16),
            LiquidGlassDropdownFormField<String>(
              initialValue: _type,
              decoration: const InputDecoration(labelText: 'Place type'),
              items: const [
                DropdownMenuItem(value: 'HOME', child: Text('Home')),
                DropdownMenuItem(value: 'WORK', child: Text('Work')),
                DropdownMenuItem(value: 'OTHER', child: Text('Other')),
              ],
              onChanged: (v) => setState(() => _type = v!),
            ),
            const SizedBox(height: 16),
            TextFormField(
              controller: _address,
              decoration: const InputDecoration(labelText: 'Search address'),
              textInputAction: TextInputAction.search,
              onChanged: _change,
              onFieldSubmitted: (value) {
                FocusScope.of(context).unfocus();
                if (_results.isEmpty && _selected == null) {
                  _change(value, submit: true);
                }
              },
              validator: (_) => _selected == null
                  ? 'Choose an address from the results'
                  : null,
            ),
            if (_searching)
              const AppSkeleton(
                label: 'Searching addresses',
                child: SkeletonBox(height: 10),
              ),
            if (_error != null)
              AppErrorNotice(
                message: _error,
                child: TextButton(
                  onPressed: () => _search(
                    _address.text.trim(),
                    _generation,
                    suggest: false,
                  ),
                  child: const Text('Retry search'),
                ),
              ),
            if (_results.isNotEmpty)
              SizedBox(
                height: MediaQuery.viewInsetsOf(context).bottom > 0 ? 128 : 180,
                width: 320,
                child: ListView.builder(
                  itemCount: _results.length,
                  itemBuilder: (context, index) {
                    final place = _results[index];
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: LiquidGlassSurface(
                        padding: EdgeInsets.zero,
                        child: ListTile(
                          leading: CatalogueMarkerIcon(
                            url: place['marker_icon_url'],
                            category: place['category'],
                            size: 24,
                            fallback: const Icon(
                              Icons.location_on_outlined,
                              color: GlassTokens.accent,
                            ),
                          ),
                          title: Text(
                            '${place['display_name']}',
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                          subtitle: place['attribution'] == 'GeoNames'
                              ? const Text('GeoNames')
                              : null,
                          onTap: () => _choose(place),
                        ),
                      ),
                    );
                  },
                ),
              ),
            if (_selected == null && !_searching && _results.isEmpty)
              const Text(
                'Search and select an address to set its coordinates.',
              ),
          ],
        ),
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Cancel'),
      ),
      if (_hasChangesOrInput)
        SizedBox(
          width: 160,
          child: LiquidGlassButton(
            text: 'Save place',
            icon: const Icon(Icons.check_rounded),
            onPressed: () {
              if (!_form.currentState!.validate()) return;
              Navigator.pop(context, {
                'label': _label.text.trim(),
                'address': _address.text.trim(),
                'latitude': _selected!.latitude,
                'longitude': _selected!.longitude,
                'place_type': _type,
              });
            },
          ),
        ),
    ],
  );
}
