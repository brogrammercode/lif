# Why 1More shows too few places in search and on the map

## Summary

The reported problem is **low place coverage**. Riders have too few businesses, landmarks and other destinations to find by name or see while browsing the map. Search ranking and nearby address accuracy are related issues, but fixing them alone will leave the catalogue sparse.

Search and the basemap both depend on OpenStreetMap data by default. Search uses Nominatim's index. The map uses OpenFreeMap's vector tiles. Each pipeline selects a different subset of source features, and each can lose places independently. 1More search also defaults to returning five suggestions, and the Liberty style hides some POIs at the app's default zoom. These are confirmed limits on what riders see. The current investigation has not measured how many real local places are missing from the underlying data or its derived datasets.

## Coverage diagnosis

| Where the expected place disappears                                                              | What that means for 1More                                                                                                                  |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Missing or unnamed in OpenStreetMap                                                              | Neither default pipeline can reliably supply the expected place name. More results and denser styling cannot fill the gap.                 |
| Present in OpenStreetMap and missing from Nominatim search even with the full name and city      | Check indexing, tags, spelling and index freshness. This place may still appear in a basemap tile.                                         |
| Returned by Nominatim with the full name and city but absent from the first five app suggestions | The data is searchable. Improve local search bias, query handling and result depth.                                                        |
| Present in OpenStreetMap and search, missing from the vector tile                                | The basemap feed may omit its category or lag the source. Check the actual tile. A style edit cannot draw an absent feature.               |
| Present in the tile and hidden in the app                                                        | Zoom thresholds, rank, category filters or symbol collisions are limiting what appears. Tune the style and retest at normal browsing zoom. |

1More's saved and community places are a separate data source. They can fill selected gaps through app overlays, but adding one there does not automatically add it to Nominatim or OpenFreeMap. A curated local catalogue could support both nearby search and browse overlays if it is explicitly connected to both paths.

## 1. Architecture

| User action                     | Data path                                                                  | What determines the result                                                 |
| ------------------------------- | -------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| View the map                    | OpenStreetMap data → OpenFreeMap vector tiles and Liberty style → MapLibre | Tile contents, feature tags, layer rules, camera zoom and label collisions |
| Search by name or address       | Flutter → `/geocode/search` → Nominatim by default                         | Indexed features, query text and provider ranking                          |
| Move the pickup or drop-off pin | Map camera target → `/geocode/reverse` → Nominatim by default              | Which indexed feature the geocoder associates with the selected coordinate |
| View a saved or community place | 1More PostgreSQL → Places API → app overlay                                | The name and coordinates stored in 1More                                   |
| View a route or ETA             | Coordinates → 1More API → OSRM by default → MapLibre line                  | Routing network and selected endpoints                                     |

Home, rider trip, driver trip and saved-place maps share the [Liberty style URL](../apps/user/v1/lib/features/home/constants/home.constant.dart#L4). The [API provider configuration](../apps/api/v2/src/core/config.ts#L100) allows a different geocoder and an optional reverse fallback. The code default does not establish which environment override is deployed. [OpenFreeMap](https://openfreemap.org/) · [OpenMapTiles schema](https://openmaptiles.org/docs/schema/)

## 2. Why search can return the wrong location

- **Search has no geographic context.** The app sends only the query. The API forwards it with `format=jsonv2`, `addressdetails=1` and a result limit that defaults to five. It supplies no viewport hint, city, country filter or explicit language preference. A branch or locality with the same name can rank above the intended result or push it out of the first five. The app presents the provider's order. [App search request](../apps/user/v1/lib/features/user_app/user_app.repo.dart#L361) · [API search](../apps/api/v2/src/features/geocode/geocode.service.ts#L98) · [Search validation](../apps/api/v2/src/features/geocode/dto/geocode.dto.ts#L8) · [Nominatim search parameters](https://nominatim.org/release-docs/latest/api/Search/)
- **A correct name can still land at the wrong pickup point.** Search takes the returned latitude and longitude directly. Nominatim describes these as the feature's centroid. For a market, hospital campus, station or neighbourhood, that point can be far from the entrance or pickup bay the rider expects. A manual pin or verified entrance is a separate coordinate. [Suggestion selection](../apps/user/v1/lib/features/home/pages/home_page.dart#L1078) · [Nominatim result fields](https://nominatim.org/release-docs/latest/api/Output/)
- **Disambiguation drops away after selection.** The suggestion list shows the first address segment and a subtitle. For normal suggestions, Home keeps only the first comma-separated segment in the selected field. This can hide the difference between two branches and makes the wrong selection harder to spot before confirmation. [Suggestion presentation](../apps/user/v1/lib/features/home/pages/home_page.dart#L1878)
- **Coverage is a separate constraint.** A missing business, old name, inaccurate object boundary or unmapped entrance can affect the result regardless of ranking. A better ranking rule cannot recover a landmark the provider does not have. Compare the exact problem locations against trusted local references before assigning blame to the source data.

## 3. Why the pin can be correct while its address is wrong

Home saves the map camera target as the endpoint, then asks for its address. The reverse lookup result updates the text, while the original pin coordinates remain selected. Home takes only the first part of the returned address, so a nearby road or POI can appear to be the exact pickup name. Saved places similarly retain the pin and use the returned text as a suggested name and address. [Home pin handling](../apps/user/v1/lib/features/home/pages/home_page.dart#L1235) · [Home reverse handling](../apps/user/v1/lib/features/home/pages/home_page.dart#L725) · [Saved-place pin handling](../apps/user/v1/lib/features/saved_places/controllers/place_picker_controller.dart#L99)

Nominatim reverse geocoding returns one nearby suitable indexed OSM object. Its address may belong to an adjacent street, especially where the selected building has no searchable address. That is expected provider behaviour. It does not prove that the app moved the pin or that the neighbouring street's map record is wrong. The existing cache and optional fallback improve availability. They do not establish the returned address's precision. [Nominatim reverse behaviour](https://nominatim.org/release-docs/latest/api/Reverse/) · [API reverse handling](../apps/api/v2/src/features/geocode/geocode.service.ts#L112)

## 4. Why the map shows few symbols and place names

I fetched the actual Liberty style configured in the app and inspected its symbol layers.

| Layer            | Visibility rule observed                      |
| ---------------- | --------------------------------------------- |
| `poi_r1`         | Starts at zoom 15 and draws rank 1–6          |
| `poi_r7`         | Starts at zoom 16 and draws rank 7–19         |
| `poi_r20`        | Starts at zoom 17 and draws rank 20 and above |
| `poi_transit`    | Separate layer for airports, buses and rail   |
| Minor road names | Start at zoom 15                              |
| Path names       | Start at zoom 15.5                            |

Home's default zoom is **16.5**, below the threshold for rank 20 and above. When the camera zooms out, more of the general POI layers drop out. Eligible labels also compete for space because the inspected general POI layers do not opt into overlap. On a small phone, or when a bottom sheet covers part of the map, fewer labels are visible. In the reviewed Home style callback, 1More adds route and marker overlays. The base POI rules come from Liberty. [Actual Liberty style](https://tiles.openfreemap.org/styles/liberty) · [Home map setup](../apps/user/v1/lib/features/home/pages/home_page.dart#L1173) · [MapLibre symbol and zoom rules](https://maplibre.org/maplibre-style-spec/layers/)

For a missing or incorrect basemap label, check three points in order. First, look for the feature and its name, category and geometry in the source data. Second, verify that the matching vector tile includes that feature. Third, check the style filter, zoom, icon and label placement. Liberty's POI text expressions use available language tags, including English and local or transliterated names, so the displayed form can also differ from the name a rider expects. A style change can reveal eligible tile features. A source correction or a separate place overlay is needed when the expected name or feature is missing from the tile. [OpenMapTiles POI fields](https://openmaptiles.org/docs/schema/#poi)

## 5. What this investigation verified

- Reviewed the rider search and pin handling, saved-place picker, API geocoder and shared map style configuration.
- Fetched the configured Liberty style successfully and confirmed the active layer filters and zoom thresholds in the table above.
- Tried a read-only reverse lookup at the coordinate from the previous provider log. The provider returned HTML during this check, so it did not supply a usable result for a coordinate-to-address comparison.
- The report has no independently verified list of wrong businesses or pickup gates. The frequency of location errors, data completeness by city, and whether a particular label is stale still need spot checks. No app or provider settings changed during the investigation.

## 6. Recommended sequence

1. **Measure catalogue coverage in the places 1More serves.** Gather 30–50 independently verified local destinations across shops, hospitals, schools, stations and neighbourhood landmarks. For each, record whether it is named in OpenStreetMap, searchable by exact name and city, returned in the first five app results, present in the vector tile, and visible at normal zoom. Count each stage separately. This gives a basis for deciding whether to invest in richer data or expose more of the data already available.
2. **Fill confirmed data gaps in both experiences.** If the catalogue is sparse at the source, compare a richer place dataset by local coverage and its rights for search, storage and display. Another option is a 1More catalogue of verified local destinations used by both the search API and a MapLibre overlay. Keep the existing basemap underneath. Adding a search provider alone will not add its places to the map.
3. **Expose more of the available catalogue.** Bias results to the current city or viewport, assess increasing the five-result limit, and show the locality alongside the place name. Test a Liberty style that brings priority places into view earlier and check collision on small screens. Public Nominatim prohibits autocomplete, so a live suggestions flow needs a service that permits it. [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)
4. **Track pin accuracy separately.** Preserve the selected coordinates, show approximate addresses as such, and allow a rider to add an entrance or landmark note. Measure this separately from how many places exist in the catalogue.
