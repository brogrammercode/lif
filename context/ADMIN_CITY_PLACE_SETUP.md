# Set up a place in 1More Admin

Use **App → Places** to add a city, pick places and pickup or drop-off gates on the map, and publish them to the app. The city editor accepts and previews a GeoJSON boundary. [Admin catalogue editor](../apps/admin/v1/src/modules/city-catalogue/CatalogueEditors.tsx)

## 1. Gather the inputs

- Sign in to 1More Admin for the environment where you want the place to appear. Start in a test environment for a practice entry.
- For a new city, obtain its approved service-area boundary as a WGS84 GeoJSON `Polygon` or `MultiPolygon`. Get the public name and time zone of the city.
- For each place, collect the public name, street address, latitude, longitude, and source permission. When riders need a specific entrance, collect a separate coordinate, permitted direction, and field verification reference for that gate.

## 2. Add or select the city

Open **App → Places → Catalogue**. If the city already exists, select it and continue to step 3. For a new city, follow the steps below to prepare its boundary first.

### Worked example · Download Bhagalpur city GeoJSON

1. [Download the Bhagalpur city GeoJSON](https://bharatlas.com/api/v1/layers/sbm_ulbs/export?format=geojson&where=ulbcode%3D801354). Save it in **Downloads** as `bhagalpur.geojson`. The download defaults to `sbm_ulbs.geojson`. The filter selects urban local body code `801354` from Bharatlas's Swachh Bharat Mission (Urban) layer. The tested download contains one polygon with a single closed ring of 1,405 positions, within the editor's 2,000-position ring limit. [Bharatlas source layer](https://bharatlas.com/view/sbm_ulbs)
2. Open the file in QGIS if you need to see the outline. Compare it with the intended 1More coverage and check that the places and gates you plan to add are inside it. The Bihar planning notice identifies the Municipal Corporation as one part of the wider Bhagalpur Planning Area. Confirm the launch coverage with the city owner before using this boundary for live publication. [Bihar planning-area notice](https://rera.bihar.gov.in/frmHandoutsView.aspx?fileName=C%3A%5CReports%5CBHAGALPUR.pdf#page=4)
3. In the updated admin, open the downloaded file in a text editor and copy its full contents. Older admin builds require the polygon by itself and return `422 VALIDATION_ERROR` for the full export. If you are on an older build, run the PowerShell block below to copy the polygon to your clipboard. If your browser saved the file elsewhere, update the path on the first line.

```powershell
$file = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'Downloads\bhagalpur.geojson'
$export = Get-Content -LiteralPath $file -Raw -Encoding utf8 | ConvertFrom-Json
$feature = $export.features[0]
if ($export.type -ne 'FeatureCollection' -or @($export.features).Count -ne 1 -or
    $feature.properties.ulbcode -ne '801354' -or $feature.geometry.type -ne 'Polygon') {
    throw 'Expected the single Bhagalpur city polygon (ULB 801354).'
}
$feature.geometry | ConvertTo-Json -Depth 20 | Set-Clipboard
```

4. In the test admin, go to **App → Places → Catalogue → Add city**. Enter **Bhagalpur** as the city name, **bhagalpur** as the slug, and **Asia/Kolkata** as the time zone. Paste the clipboard contents into **City boundary (GeoJSON)** and click **Save**. If the city already exists, review its existing boundary before making any changes.

### 2.1 Decide which area to cover

For a first city, start with the area the operator has approved for the **places catalogue**. Include the neighborhoods and outskirts you intend to curate, plus the actual pickup and drop-off gates. A municipal boundary is a practical starting point when it matches that coverage. If your catalogue launch covers fewer neighborhoods or extends beyond city limits, draw the agreed coverage separately and keep the municipal outline as a reference.

The catalogue boundary determines which places and gates the admin can save. It also helps the API choose a published city for location-based catalogue search. For overlapping published boundaries, the current search chooses the smallest matching area. Any existing ride service-area rules have their own configuration. [Catalogue SQL](../apps/api/v2/src/features/city_catalogue/sql/catalogue.sql.ts) · [Coordinate validation](../apps/api/v2/src/features/city_catalogue/city-catalogue.repository.ts)

### 2.2 Get the boundary

| How GIS teams get it                       | What to do                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Use an official boundary**               | Ask the municipal GIS or planning office for the city-limit or ward layer. Search the municipality, state GIS or public data portal for the issuing authority's dataset. Ask for GeoJSON, GeoPackage, or the complete shapefile ZIP. Record the boundary date, administrative level, source link and reuse terms. If only wards are supplied, select the wards belonging to the city and use QGIS **Dissolve** to combine them into one feature when their union matches the approved coverage. [QGIS Dissolve](https://docs.qgis.org/3.44/en/docs/user_manual/processing_algs/qgis/vectorgeometry.html#dissolve)                                                  |
| **Use an open boundary dataset**           | Look for the named municipality at the required level. geoBoundaries is one place to check. Its administrative levels and source terms vary by boundary, so confirm what the downloaded shape represents and follow its attribution and reuse terms. If the available layer only covers a district or state, use it as a reference while obtaining or drawing the city-level area. [geoBoundaries data and licence metadata](https://www.geoboundaries.org/api)                                                                                                                                                                                                    |
| **Export a mapped OpenStreetMap boundary** | If coverage exists, locate the municipality's administrative relation and confirm the name, parent area and outline. In [Overpass Turbo](https://overpass-turbo.eu/), run the query below after substituting the relation ID. Choose **Export → GeoJSON**, then keep the matching polygon feature in QGIS. OpenStreetMap data is ODbL licensed. Check the attribution and applicable reuse obligations before publishing. [OSM boundary relations](https://wiki.openstreetmap.org/wiki/Relations:Boundary) · [GeoJSON export](https://wiki.openstreetmap.org/wiki/Overpass_turbo/GeoJSON) · [OSM licence and attribution](https://www.openstreetmap.org/copyright) |
| **Draw your approved coverage**            | In QGIS make a new polygon GeoPackage layer, enable editing, and use **Add Polygon Feature** to draw the agreed area using reference data you have permission to use. Right-click to finish the outline and save the edits. For disconnected coverage pockets, combine the approved polygons into one multipart feature. Keep the editable GeoPackage and send the outline to the city owner for review. [QGIS layer creation](https://docs.qgis.org/3.44/en/docs/user_manual/working_with_vector/virtual_layers.html) · [QGIS polygon digitizing](https://docs.qgis.org/3.44/en/docs/training_manual/create_vector_data/create_new_vector.html)                   |

Example Overpass query template. Replace `RELATION_ID` with the numeric ID from the confirmed OpenStreetMap relation.

```text
[out:json][timeout:25];
relation(RELATION_ID);
out geom;
```

### 2.3 Export one clean GeoJSON feature in QGIS

1. Open the GeoJSON, GeoPackage, or shapefile in QGIS. For a shapefile ZIP, extract the accompanying files together before loading the `.shp`. Inspect the source layer's coordinate reference system before export.
2. Select the approved coverage feature. If the selected wards or coverage pockets together define the area, **Dissolve** the selected subset first. The result should be one feature, with a `Polygon` for a continuous area or a `MultiPolygon` for multiple parts.
3. Run **Check Validity** in the Processing Toolbox. Inspect and correct self-intersections or broken geometry, then check again. If you use **Fix Geometries**, visually compare its output with the approved outline. Overlay the planned venue and gate pins and review a few addresses just inside and outside the edge.
4. Right-click the layer and choose **Export → Save Selected Features As…**. For a layer containing only the desired feature, **Save Features As…** also works. Select **GeoJSON**, **EPSG:4326 – WGS 84**, and enable **RFC7946** in the layer options if shown. Save as `city-coverage.geojson`. Reopen the exported file in QGIS and confirm the outline and feature count. [QGIS export and CRS settings](https://docs.qgis.org/3.44/en/docs/user_manual/working_with_vector/virtual_layers.html) · [QGIS geometry checks](https://docs.qgis.org/3.44/en/docs/user_manual/plugins/core_plugins/plugins_geometry_checker.html) · [GeoJSON format](https://datatracker.ietf.org/doc/html/rfc7946#section-3.1)

### 2.4 Paste the geometry into 1More Admin

1. Click **Add city**. Enter the **City name**, a unique lowercase **City slug** such as `example-city`, and an IANA **Time zone** such as `Asia/Kolkata`.
2. Paste the exported GeoJSON into **City boundary (GeoJSON)** and click **Save**. The updated admin accepts a `Polygon`, `MultiPolygon`, single `Feature`, or `FeatureCollection` with exactly one boundary feature. Coordinate pairs go in **longitude, latitude** order. Each ring begins and ends at the same coordinate. [GeoJSON coordinates and polygon rings](https://datatracker.ietf.org/doc/html/rfc7946#section-3.1.6)

On Windows, this PowerShell snippet prints the geometry object from a QGIS export containing exactly one feature. It checks the container and geometry type. Use the QGIS checks above to validate the actual shape.

```powershell
$export = Get-Content -LiteralPath '.\city-coverage.geojson' -Raw -Encoding utf8 | ConvertFrom-Json
if ($export.type -ne 'FeatureCollection' -or @($export.features).Count -ne 1) {
    throw 'Export exactly one coverage feature from QGIS.'
}
$geometry = $export.features[0].geometry
if ($geometry.type -notin @('Polygon', 'MultiPolygon')) {
    throw 'The selected feature must be a Polygon or MultiPolygon.'
}
[ordered]@{ type = $geometry.type; coordinates = $geometry.coordinates } |
    ConvertTo-Json -Depth 30
```

This sample shows the exact shape of the object to paste. Its coordinates are illustrative.

```json
{
  "type": "Polygon",
  "coordinates": [
    [
      [86.95, 25.24],
      [87.0, 25.24],
      [87.0, 25.28],
      [86.95, 25.28],
      [86.95, 25.24]
    ]
  ]
}
```

### Boundary practices for the first 1More city

- **Keep a record of each version.** Save the editable GeoPackage, the exported GeoJSON, the source and date, the applicable permission or licence, and the reviewer and approval date together. Use a name such as `example-city-coverage-2026-12-17.geojson`.
- **Review the intended edge.** Walk through a few edge cases with the city owner, such as a station building within coverage whose pickup bay is outside it. Adjust the approved boundary or choose an eligible gate with real access. Keep gates at their observed coordinates.
- **Simplify only when necessary.** The current API accepts at most 2,000 coordinate positions per ring including the closing position, eight rings per polygon, and 12 polygons in a multipolygon. If a detailed source exceeds these limits, keep the original, simplify a copy, and compare the result against the approved outline and edge venues before export. [Boundary input limits](../apps/api/v2/src/features/city_catalogue/dto/catalogue.dto.ts)
- **Test before using it.** Save the city in the test environment and try a known inside place, a known outside place, and a venue near the edge with its real gate. Check catalogue search from inside the city after publishing a test release.

## 3. Enter the place

1. With the correct city selected, click **Add place**.
2. Enter **Name**, **Category** and **Address**. In **Place location**, click **Pick from map**, search for the venue, select the result and drag the map until the fixed pin is on the exact spot. Check the label and exact coordinates beneath the map, then click **Confirm location**. Pin lookup prefers published places within 50 m, then the normal map address. The **Approximate area** label identifies a locality fallback. The place pin must be within the city boundary. To browse existing locations without making an edit, use **Explore map** on the Catalogue page.
3. Fill in **Locality** if it helps users distinguish branches or neighborhoods. Add local spellings or alternate names using `|` as the separator, such as `Central Station | Railway Station`.
4. Choose **Map pin precision** according to what the coordinate represents. Under **Map display**, optionally upload a **Custom marker icon**. Place avatars use a circular white rim and an overlapping category badge in the list, search and map. After publication a custom icon appears at every zoom. Without an upload, the category icon follows **Minimum map zoom** on the map, which defaults to **16**. Select a published map marker to see its category, address, coordinates and verified meeting points. **Map priority** defaults to **50**.
5. Under **Source and permission**, choose the **Source** from the dropdown. Add a URL or survey reference, license, or public attribution under **Source details (optional)** if you have them. Tick **1More has permission to store and publish this data** once permission is confirmed so the draft can be approved.

## 4. Add pickup or drop-off gates

1. Under **Meeting points**, click **Add meeting point**. Give it a name riders can recognize, such as **East Gate**.
2. In **Gate location**, click **Pick from map**. The picker starts near the place pin when available. Drag to the actual entrance and click **Confirm location**. The gate also needs to be within the city's boundary.
3. Set **Use** to **Pickup**, **Drop-off**, or **Pickup and drop-off**. Add an **Approach note** if useful, such as “Meet at the marked passenger bay by the east entrance.”
4. Select **Field verified** after checking the actual location and access. Enter the corresponding **Verification reference**. The app lists verified gates that match the direction the rider is selecting.
5. Repeat for any other entrance you want to offer. Click **Save**. The place is now a draft. A place with zero gates can still publish as a regular place pin.

## 5. Approve and publish

1. In **Catalogue**, find the draft and review its address, coordinates, source permission, and any gate evidence. Open the row actions and choose **Approve draft**. Enter a reason and click **Confirm**.
2. An approved place with changes shows **Ready to publish** in **Catalogue**. Open its row actions and choose **Publish approved places**, or use **Publish draft** under **Releases**. Review the city and approved place count, enter a reason, and click **Confirm**.
3. Confirm the new release is marked **Live**. Publishing activates a city-wide snapshot of approved places. Before confirming, account for any existing places whose edits have returned them to draft and still need approval.
4. Check that the place shows **Live** in **Catalogue**. A pending logo message means the draft image differs from the live version. Search the published name or alias from **Pick from map**. Suggestions load after one second without typing. Custom icons appear at every zoom and category icons follow the configured minimum. An open map refreshes its published data on the next viewport refresh, around 30 seconds in the foreground.

## 6. Verify in the app

1. With the app pointed at the same environment, open the rider Home map in the city's coverage area. Search by the official name and one alternate name. Zoom to at least the configured minimum with the place inside the viewport, then check the map marker and attribution.
2. Open the result. Confirm the place pin and the expected gate names. Check pickup and drop-off separately if the gates have different access rules.
3. For pilot acceptance, complete a test pickup with both rider and driver and verify the booked gate and approach note on the driver's trip. Record the result against [CITY-02](../TASKS.md).

## Corrections and bulk entry

- **Change a place.** Use **Catalogue → row actions → Edit place**. Saving the edit returns it to draft. Approve it again and publish a new city release to make the change live.
- **Hide a wrong or unsafe place.** Choose **Hide from the app** in the row actions. The suppression remains in effect if you restore an earlier release. For a broader release issue, use **Releases → row actions → Restore release** on the previous release.
- **Review reports.** Open **Review** for the city, check the reported issue, and make any catalogue correction. Use **Mark resolved** or **Reject** with a reason to close the report.
- **Add many places.** In **Imports → Stage CSV**, choose one permitted source and use **Export sample CSV** for two filled examples. Replace the examples with up to 250 places inside the selected city. Leave `code` and `place_id` blank for new places. Enter an existing code or exact place ID to update that draft. If both are supplied they must match the same place. Review the first ten rows and the full batch totals, then use **Apply import**. Approve and publish the resulting drafts. [CSV preparation and source guidance](CITY_PLACES_AND_PICKUP_POINTS_ARCHITECTURE.md#5-practical-collection-and-extraction-playbook)
