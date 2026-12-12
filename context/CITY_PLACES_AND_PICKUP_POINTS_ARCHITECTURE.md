# 1More city places and verified pickup points

**Status** · Pilot workflow implemented in source. Field coverage and production rollout require an approved city dataset and device validation.  
**Scope** · Rider and driver Flutter app, 1More Admin, NestJS API v2, PostgreSQL, and city data operations  
**Pilot** · Bhagalpur, subject to confirmation of the actual service boundary and an assigned city owner  
**Related analysis** · [Why the current map and search show too few places](MAP_ACCURACY_AND_PLACE_COVERAGE_REPORT.md)

## 1. Product decision

Build a **1More city catalogue** whose approved places power both address suggestions and a MapLibre overlay. A city team can choose what appears, add names that residents use, and publish pickup points that riders and drivers can find on the street. Continue using the existing map for roads, buildings and other background context. The city catalogue supplies the extra detail and exact meeting points.

The key distinction is between a **place** and a **meeting point**. One station can have a name and a map marker, plus a main gate, a secondary gate and an auto stand. A rider can search for the station using a local alias, then book from the gate that matches their side of the road. The driver sees the same gate and landmark note. The station marker alone does not establish an accessible entrance.

### Product outcomes

| Rider or driver experience | Staff control |
| --- | --- |
| Find small businesses, local landmarks and institutions | Add places by hand, import candidates or review a public correction |
| Find the same place on the map and in search | Publish a single approved record that supplies both paths |
| Find a place by its local spelling or Hindi name | Edit names, transliterations, aliases, neighbourhood and branch details |
| See useful landmarks while browsing | Set category, map priority and minimum zoom within catalogue rules |
| Meet at a particular gate or stand | Add named pickup and drop-off points, choose defaults per trip direction and record access notes |
| Avoid stale or misleading results | Close, supersede, correct or temporarily suppress a place or point |
| Keep an existing trip understandable after a correction | Store the original coordinates and labels on the trip as a booking snapshot |

### Working quality targets

These are pilot acceptance targets. Confirm them against a representative test set before adopting them as service commitments.

| Metric | Proposed pilot target |
| --- | --- |
| Coverage of a held-out set of named local destinations | ≥90% exist as usable catalogue or approved fallback results |
| Correct branch in top three for a covered test query | ≥95% |
| Named pickup points for the top 30 eligible venues | All 30 reviewed with a usable meeting point or an explicit access restriction |
| Verified access point accuracy | 90% within 20 m of the independently surveyed point, plus a manual correct-side and vehicle-access check |
| Discoverability while browsing | Every priority landmark in the test set can be shown at its configured zoom in a usable viewport |
| Provenance | Every published place and pickup point has an approved source or first-party observation |
| Revision consistency | Search, map and newly selected detail use a compatible release |

Coverage, search rank, coordinate distance and drivability are separate scores. Count verified genuine duplicates, permanently closed venues and unmapped streets appropriately. Do not claim city-wide accuracy from pilot venues alone.

## 2. Fit with the current codebase

| Existing area | Integration |
| --- | --- |
| [MapLibre Home](../apps/user/v1/lib/features/home/pages/home_page.dart) and [shared map style](../apps/user/v1/lib/features/home/constants/home.constant.dart) | Add a GeoJSON source for public city places. Keep the existing MapLibre controller and camera through ride phases. |
| [Saved places map](../apps/user/v1/lib/features/saved_places/widgets/place_map.dart) | Reuse the existing source/layer lifecycle and feature tap patterns. Saved and community markers retain their current behaviour. |
| [Flutter location repository](../apps/user/v1/lib/features/user_app/user_app.repo.dart) and [location input parser](../apps/user/v1/lib/features/user_app/location_search.dart) | Add a shared endpoint resolver for catalogue results. Keep coordinates and pasted map links working through the existing flow. |
| [Geocode module](../apps/api/v2/src/features/geocode/geocode.service.ts) | Keep existing API contracts available. Add a catalogue-first lookup for new clients, with provider fallback where permitted. |
| [Community places](../apps/api/v2/src/features/places/places.controller.ts) and [place SQL](../apps/api/v2/src/features/places/sql/places.sql.ts) | Preserve ownership, bookmarks, visits, reviews and photos. Community submissions can nominate public catalogue entries through moderation. Browse requests avoid the existing social-detail aggregates. |
| [Ride write path](../apps/api/v2/src/features/ride/ride.repo.ts) | Carry an optional catalogue reference and snapshot beside the existing endpoint coordinates and address. Route, fare and lifecycle rules remain server-owned. |
| [Admin AppShell](../apps/admin/v1/src/components/layout/AppShell.tsx) and [web design](WEB_DESIGN.md) | Add **App → Places** as secondary navigation with catalogue tabs. Reuse compact fields, panels, dialogs and shared error/loading states. |
| [Mobile design](MOBILE_DESIGN.md) and [controller/demo plan](MOBILE_CONTROLLERS_AND_DEMO_FLOWS_PLAN.md) | Use Solid UI and existing ride sheets. Put fetch state and selection records in controllers. Scope demo fixtures to demo repositories. |
| [Raw PostgreSQL runtime plan](API_V2_RAW_POSTGRES_NESTJS_MIGRATION_PLAN.md) | Use parameterized SQL and the injected PostgreSQL service. Keep Prisma for migrations and compatible tooling. |
| [Daily cron dispatcher](DAILY_CRON_PLAN.md) and [job implementation](../apps/api/v2/src/features/cron/cron.jobs.ts) | Use the existing 05:00 IST dispatcher for bounded upkeep. Run large downloads and build jobs separately as operator-triggered work. |

## 3. System architecture

```mermaid
flowchart LR
    A["Open downloads and permitted partner feeds"] --> RAW["Private source artifacts"]
    B["Approved website extraction"] --> RAW
    F["City team surveys and edits"] --> IN["Staged candidates"]
    R["Rider and driver corrections"] --> REV["Review queue"]
    RAW --> WK["Operator-run import worker"]
    WK --> IN
    IN --> REV
    REV --> D["Draft catalogue in PostgreSQL"]
    D --> PUB["Validated city release"]
    PUB --> Q["Search and place detail"]
    PUB --> M["Viewport overlay"]
    Q --> APP["Rider and driver app"]
    M --> APP
    MAP["OpenFreeMap background"] --> APP
    APP --> S["Selected pickup or drop-off snapshot"]
    S --> T["Ride quote, booking and driver navigation"]
```

### Data ownership

1. **Source artifacts** record what was received. They have restricted access and source-specific retention.
2. **Candidates** record what the importer extracted and why a record needs review. Candidate data cannot reach public endpoints.
3. **Editable catalogue** stores canonical identities, names, source links, locations and meeting points under optimistic version checks.
4. **Published release** supplies an immutable public projection for the selected city revision, including the attribution needed by that revision.
5. **Ride history** stores the selected endpoint as it was at booking. Later changes can affect future suggestions and cannot silently reroute historical or active rides.

Use a NestJS feature named `city_catalogue`, with controllers for application reads and admin writes, DTOs, service orchestration, source/publish policy, raw SQL repositories, and a bounded housekeeping method. Source acquisition and artifact conversion run outside the HTTP server. Keep the catalogue as a module of API v2 for the pilot. The admin remains a consumer of that same API.

### Proposed implementation locations

```text
apps/api/v2/
  prisma/migrations/                           # additive schema and indexes
  src/features/city_catalogue/
    city-catalogue.module.ts
    city-catalogue.controller.ts              # mobile reads and correction intake
    admin-city-catalogue.controller.ts         # city edits, imports, review, release
    city-catalogue.service.ts
    city-catalogue.repository.ts
    dto/                                      # input contracts
    sql/                                      # separate search, viewport and staging SQL
  scripts/city-catalogue/                     # operator-run extract and stage tooling
apps/admin/v1/src/modules/city-catalogue/       # admin feature, API client and map preview
apps/user/v1/lib/features/city_catalogue/       # models, repository, controllers, shared map layer
```

File names are indicative. Split services or repositories as the import and publication work grows. The acquisition scripts use their own pinned tooling and avoid adding geospatial converters or a browser executable to the production API bundle.

### Environments and roles

| Environment or actor | Access |
| --- | --- |
| Local development | Synthetic city fixture, independent fake provider, import with preview as the default |
| Staging | Licensed pilot subset, separate database and artifacts, real reviewer workflow and release rehearsal |
| Production | Published catalogue reads, verified admin edits, private artifacts separated from public projections |
| Collector / editor | Create or edit draft names, pins and evidence for assigned cities |
| Reviewer | Resolve duplicates, confirm source rights and approve specific revisions |
| Publisher | Release or roll back a city revision and record a reason |
| Import worker | Read approved source artifacts and append to staging for its assigned batch |
| Support operator | View provenance summary, submit a correction, temporarily suppress with the appropriate permission |
| Mobile rider or driver | Read published venues and points, submit corrections through authenticated write endpoints |

Use existing verified admin and audit mechanisms. Implement city scopes and catalogue permissions explicitly if the current admin permissions cannot express them. A scope must be checked in the API and in its database predicates. The import credential cannot publish. For a small team, one operator may hold several roles, with a second reviewer required for high-impact changes such as verified terminal gates or bulk removal.

## 4. Data source strategy

Start with a short list of sources whose output is useful on a ride. Measure incremental verified coverage by ward and category instead of counting all downloaded rows. Retain the source record and license for any published value. Data from an external provider often helps identify a likely venue. Independent first-party observation supplies the driver-access facts that make a meeting point reliable.

| Source | Practical acquisition | Pilot role |
| --- | --- | --- |
| First-party field surveys | Offline spreadsheet or internal admin form, captured GPS fix and approach note, reviewer check | Highest priority for exact gates, loading bays and local names |
| Overture Places | Official GeoParquet or bounded CLI export | First broad candidate set for public businesses and landmarks |
| OpenStreetMap | Geofabrik extract, Osmium and filtered import | Optional additional coverage for mapped amenities, station entrances and address objects subject to ODbL handling |
| Municipal or institutional datasets | Dataset download, published API, or an authorized city/partner file | Facilities and authoritative venue lists where available |
| Chains, hospitals, schools, malls and venue operators | Ask for an allowed branch export or use a permitted official directory | Branch names, official status and address details |
| Authorized website extraction | Parse approved pages or feeds into source observations | Fill controlled category gaps where no practical export exists |
| Commercial providers | Evaluate in the pilot, then ingest or display only under the actual contract | Optional search or licensed catalogue supplement |

### Source approval and provenance

For each source, record owner, canonical URL, dataset version, geography, acquisition method, permission document, permitted fields and allowed uses. Track display, persistent storage, redistribution, caching, search indexing, correction, and expiry independently. Link each batch to this policy and each field override to evidence. Snapshot source terms or an approval reference when onboarding the source and review when terms change. For commercial or ambiguous licenses, have the owner responsible for data rights confirm the intended use before publication.

- Overture license and notices depend on the theme and upstream source. Keep the relevant `sources` metadata and attribution. Its place confidence concerns existence and does not validate an entrance. [Overture licensing](https://docs.overturemaps.org/attribution/) · [Places guide](https://docs.overturemaps.org/guides/places/)
- OpenStreetMap requires attribution under ODbL. Keep licensed inputs traceable. If a combined database uses OSM fields or derived records, review its license and distribution obligations. Physical separation of tables is useful for provenance and does not automatically determine rights. [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines) · [OSM copyright and license](https://www.openstreetmap.org/copyright)
- Indian government datasets may have a resource-specific license. Record the license for the actual resource, include required attribution, and respect scope and exclusions. A publicly visible government directory and a resource explicitly published under GODL are distinct inputs. [Open Government Data Platform policies](https://data.gov.in/policies) · [Government Open Data Licence](https://data.gov.in/sites/default/files/NDSAP_OpenDataLicense.pdf)
- For Google Maps or any commercial directory, verify rights before storing or merging content. Google Places policy restricts extraction and storage and specifies a Google Map for Places results displayed on a map under the standard policy. A merchant can independently supply its own facts and coordinates to 1More. [Google Places policies](https://developers.google.com/maps/documentation/places/web-service/policies)

## 5. Practical collection and extraction playbook

### A. Manual survey and merchant submissions

This path should ship first. An editor starts with actual venues that matter to rides and records their entrances. A survey can be completed in neighbourhood batches with a phone, a prepared venue list, and a reviewer.

1. Define the operational city polygon and assign wards or neighbourhoods. Include approved corridors to nearby stations or hospitals as explicit exceptions.
2. Build a list of priority transport hubs, hospitals, campuses, markets, malls, and common rider landmarks. Use first-party knowledge, allowed exports and public venue descriptions with recorded rights.
3. At each site verify the public name, address, alternate names, public access and whether it is open. Capture the place marker separately from the passenger meeting point. For the meeting point record named gate, vehicle approach and side, which trip directions it supports, any opening restrictions, accuracy if captured, date and evidence.
4. A reviewer checks duplicates, approximate pins, useful names and route feasibility. A second person checks sensitive locations or widely used gates. Keep evidence private by default. Publish only the public wayfinding details.
5. Add smaller shops and neighbourhood landmarks in batches, then refresh the high-traffic pickup points on a defined cadence. Open a correction case when dispatch staff report repeated misses at a gate.

**CSV v1 exchange** uses UTF-8, a header row and separate files for places and pickup points. Decimal degrees are used. Each batch has a city and source manifest. Import by merchant branch reference when available. A manual row without a branch reference gets an import row reference scoped to its artifact. It still requires duplicate review.

```csv
external_id,name,category,locality,address,latitude,longitude,locale
fixture-station,Example Railway Station,railway_station,Central Ward,Example Station Road,25.241200,86.982300,en-IN
```

```csv
place_external_id,point_external_id,name,latitude,longitude,use,pickup_note,verification_status
fixture-station,fixture-station-east,East Gate,25.241150,86.982470,BOTH,Meet by the signed passenger bay,UNVERIFIED
```

All rows above are illustrative. A file cannot self-certify field verification. Reviewers approve evidence in 1More. Keep aliases in the optional `place_aliases.csv` child file so multiple scripts and names do not need ad hoc delimiters. Reject formulas on import where the input is meant to be text and escape spreadsheet formula prefixes in exported troubleshooting CSV files.

### B. Overture Places, the first broad download

For an initial Bbox preview, install the official Overture CLI in a dedicated Python environment or use `uvx`. Create a local working directory first. The bounds below are an **example coarse cut around Bhagalpur**. Draw and approve the actual city polygon in QGIS or the future Admin map before import. Preserve the metadata and store the version from the associated upstream release. [Overture CLI and flags](https://docs.overturemaps.org/getting-data/overturemaps-py/) · [QGIS workflow](https://docs.overturemaps.org/examples/QGIS/)

```powershell
New-Item -ItemType Directory -Force .\city-import | Out-Null
uvx overturemaps download --bbox=86.85,25.15,87.08,25.32 --type=place -f geoparquet -o .\city-import\bhagalpur-places.parquet
Get-FileHash -Algorithm SHA256 .\city-import\bhagalpur-places.parquet
```

For repeatable batch builds, resolve and pin an official release URI and tool version. In DuckDB, filter the partitioned `theme=places/type=place` data with its Bbox columns and select only fields used by the importer. Apply the approved city polygon as an additional filter after the coarse cut. Inspect the output in QGIS. Keep source attribution, upstream ID and release metadata. Preserve operating status when supplied. Treat low-confidence or incomplete records as review candidates. Detect renames and moved pins across releases and preserve manual overrides. [Cloud sources](https://docs.overturemaps.org/getting-data/cloud-sources/) · [Places schema](https://docs.overturemaps.org/schema/reference/places/place/)

### C. OpenStreetMap extract, when it adds useful coverage

Download the smallest available Geofabrik extract that contains the city, or the India extract if needed. Save it to the working directory, record the release timestamp and checksum, and process in WSL or a Linux container with a pinned Osmium build. Repeated city imports should reuse a verified regional artifact. Use the bulk extract and local tools rather than public geocoding, tiles or public query instances for inventory harvesting. [Geofabrik India](https://download.geofabrik.de/asia/india.html) · [Osmium extract](https://docs.osmcode.org/osmium/latest/osmium-extract.html) · [Osmium tags filter](https://docs.osmcode.org/osmium/latest/osmium-tags-filter.html) · [Osmium export](https://docs.osmcode.org/osmium/latest/osmium-export.html)

```bash
# city-boundary.geojson contains the approved city Polygon or MultiPolygon.
# region.osm.pbf is the compatible Geofabrik extract already downloaded.
osmium extract -p city-boundary.geojson -s smart region.osm.pbf -o city.osm.pbf
osmium tags-filter city.osm.pbf nwr/amenity nwr/shop nwr/tourism \
  nwr/healthcare nwr/railway=station,halt nwr/public_transport=station \
  n/entrance -o city-pois.osm.pbf
osmium export city-pois.osm.pbf --attributes=type,id,version,timestamp \
  -u type_id -o city-pois.geojsonseq
```

The reviewed import must still filter unnamed or unrelated features, distinguish POIs from entrances, and clip to the city polygon. Respect GeoJSON text-sequence framing. Avoid counting polygons and lines from the same OSM record as separate venues. A representative point inside a polygon is useful for rendering. Attach an entrance as a separate record only when there is evidence it belongs to the venue and is ride-accessible. Keep source IDs such as `osm:node:…`, `osm:way:…` and `osm:relation:…` separate from 1More IDs.

### D. Government, institution and chain feeds

Start with the official data catalogue or the institution's data owner. Ask for a dated CSV, JSON, GeoPackage, or API with persistent branch IDs, name, locality, address, status and coordinates when available. Ask specifically whether 1More can store, display and refresh the allowed fields. Document the answer with the source. A PDF directory is acceptable when authorized, but it usually supplies address evidence rather than trustworthy coordinates.

| What is available | What the importer does |
| --- | --- |
| CSV, spreadsheet or JSON | Map and validate the headers, export a UTF-8 staging file, keep a durable row key and check city and locations |
| GeoPackage or GeoJSON | Read with QGIS/GDAL, reproject to WGS84 when necessary, clip to city geometry, preserve source IDs |
| Text PDF | Extract only the relevant table, keep page and row references, compare a sample against the original, and route ambiguous rows to the editor |
| Scanned PDF | OCR candidate text, require a person to verify it, and leave coordinates absent unless supplied and verified separately |
| API with pagination | Follow documented pagination on a bounded city export, save dataset version and acquisition time, honour the quota, and replay from a saved cursor |
| Partner supplies addresses without coordinates | Collect first-party GPS for important sites or use an approved geocoder as a draft suggestion. Record resulting coordinate precision and never infer a verified entrance from an address match. |

An institution's name, an address match, and a surveyed street entrance are independent observations. Keep them separate in review. A change to an official venue name may improve search without moving its map or pickup coordinates.

### E. Website scraping that is maintainable

Use a site-specific adapter only for a site that authorizes the intended collection and reuse. The best target is a venue operator's public branch directory offered for reuse, with a stable URL per branch and structured page content. Pilot on a few allowed pages first. An HTML directory that can be read by a person may still have reuse restrictions, and `robots.txt` alone does not authorize indexing or redistribution. [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html)

| Order | What actually works | What the adapter records |
| --- | --- | --- |
| 1 | Official CSV/JSON export, documented API or owner-provided feed | Release/cursor, resource ID and allowed fields |
| 2 | Approved sitemap or directory pagination, then each canonical branch page | Canonical page URL and durable branch ID where available |
| 3 | Parse existing `application/ld+json` markup for `LocalBusiness`, `Place` or a category subtype | Structured name, public address, coordinates and operating fields if supplied |
| 4 | If markup is absent, use stable HTML selectors in a source-specific parser | Selector version, source URL and field-level extraction evidence |
| 5 | If the approved page genuinely requires rendering, use a browser worker for the permitted page | The same fields and evidence, plus renderer version and stricter time and page budgets |

Sitemaps discover URLs. They rarely provide enough structured branch content by themselves. For JSON-LD, handle a single object, arrays and `@graph`; a page can contain a parent organization and multiple branches. Match the location that corresponds to the canonical venue page, and route ambiguous matches for review. For HTML, record selectors in version-controlled adapters and test them against authorized snapshots. [Schema.org LocalBusiness](https://schema.org/LocalBusiness)

**Example parser for an authorized saved HTML page.** It reads a local file, walks the common JSON-LD shapes, and emits candidate observations. The production adapter must validate locality, coordinate bounds, URL and licensing policy before staging. Use a unique branch ID or canonical page reference after review. This sample keeps only candidate fields and emits multiple observations for review when necessary.

```python
# Example usage: python parse_branch.py approved-branch.html
import json
import sys
from pathlib import Path
from bs4 import BeautifulSoup

def jsonld_objects(value):
    if isinstance(value, list):
        for item in value:
            yield from jsonld_objects(item)
    elif isinstance(value, dict):
        yield value
        yield from jsonld_objects(value.get("@graph"))

document = BeautifulSoup(Path(sys.argv[1]).read_text(encoding="utf-8"), "html.parser")
for script in document.select('script[type="application/ld+json"]'):
    try:
        roots = json.loads(script.get_text())
    except (TypeError, ValueError):
        continue
    for record in jsonld_objects(roots):
        name, address, geo = (record.get(key) for key in ("name", "address", "geo"))
        if not isinstance(name, str) or not name.strip() or not isinstance(address, dict):
            continue
        if address.get("@type") not in (None, "PostalAddress"):
            continue
        geo = geo if isinstance(geo, dict) else {}
        print(json.dumps({
            "source_record_key": record.get("@id"),
            "name": name.strip(),
            "street": address.get("streetAddress"),
            "locality": address.get("addressLocality"),
            "postal_code": address.get("postalCode"),
            "latitude": geo.get("latitude"),
            "longitude": geo.get("longitude"),
            "precision": "UNKNOWN",
        }, ensure_ascii=False))
```

Use `beautifulsoup4` for this parser or a repository-approved HTML parser in the worker. For repeated collection with a source that permits it, use Scrapy or an equivalent bounded HTTP worker. Start with one concurrent request per origin and the approved delay. Send an identifying user agent and contact. Persist pagination, reuse conditional requests where supported, obey the source's limits and `Retry-After`, and pause on login prompts, blocks, unexpected redirects or schema drift. Follow links only within approved host and path scopes. Never allow a venue's submitted URL to become a crawler target without separate onboarding. Keep fixtures for JSON-LD, HTML fallbacks, missing fields, renamed branches and pagination. [Scrapy throttling](https://docs.scrapy.org/en/latest/topics/autothrottle.html)

**Expected failures and handling**

- **Selectors stop finding records.** Quarantine the batch if the number of extracted rows drops unexpectedly. Compare an approved fixture before updating the adapter. A parser yielding zero rows is insufficient evidence that every branch closed.
- **A directory returns an address but no coordinates.** Save the address observation and request manual or approved geocoding. Label the inferred pin as approximate, leaving it out of the map until it passes the publication criteria.
- **The same branch occurs in two lists.** Preserve both source records and match them in staging. Do not use an unnamespaced ID or a branch name as the only key.
- **A site prohibits collection or blocks requests.** Stop that adapter. Ask for a licensed export, use another authorized source, or survey the target venues. Scraping Google Maps, commercial directories without reuse rights, or public Nominatim for bulk discovery is outside this ingestion design. [Google Places policies](https://developers.google.com/maps/documentation/places/web-service/policies) · [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)

## 6. Proposed schema and invariants

The following names are proposed. Use additive versioned SQL migrations and keep `schema.prisma` consistent. Reuse the project entity ID allocator for generated entities. Use opaque strings in API payloads, CSV keys, routes, Flutter and TypeScript. A provider's UUID, OSM ID or branch code belongs in a source key field. Externally supplied identifiers never replace internal IDs.

| Table | Key fields and relationships |
| --- | --- |
| `catalogue_cities` | `id`, unique immutable `slug`, country and region codes, local display names, time zone, valid WGS84 boundary, service state, editorial version |
| `catalogue_source_policies` | `id`, kind, name, origin, licensing URL, permission artifact, allowed purposes, attribution, retention, active/revoked status, review metadata |
| `catalogue_import_batches` | `id`, `city_id`, `source_policy_id`, release key, `sha256`, schema and adapter versions, attempt/lease state, source artifact reference, counts, actor, timestamps |
| `catalogue_import_rows` | `batch_id`, source row key, externally scoped reference, normalized candidate, original artifact offset/reference, validation results, proposed match, review state |
| `catalogue_categories` | Stable internal category ID, unique slug, parent category, icon key, display rank and pickup affordance |
| `catalogue_places` | Stable `id`, `city_id`, category, editorial state, base pin, structured address, precision and verification state, `version`, last checked and archived metadata |
| `catalogue_place_names` | Place, language tag, type (official, local, alias, transliterated), original name, normalized search name, priority and source |
| `catalogue_meeting_points` | `id`, place, exact point, name, use (pickup, drop-off, both), rank, access note/rules, verification, source and edit version |
| `catalogue_place_observations` | Place or point, source policy and record key, batch/reference, observed values, captured time, reuse/expiry and review decision |
| `catalogue_corrections` | Target, city, report category, private submitter and evidence references, moderation state, disposition and resulting revision |
| `catalogue_releases` | `id`, city, base release, editor watermark, manifest hash, attribution manifest, state, creator, reviewer and activation timestamps |
| `catalogue_release_places` | Release and place, immutable public projection, point, categories, priority and display metadata |
| `catalogue_release_search_terms` | Release and place, bounded normalized names and locality terms, locale and type, public category key |
| `catalogue_release_meeting_points` | Release, place and point, immutable public access projection |
| `catalogue_city_publications` | One row per city, composite FK pairing the city with its active release, monotonic publication version, activation time |
| `catalogue_place_redirects` | Old place ID, replacement place ID and merge reason. Preserve the old identity; validate no chains/cycles at publish or flatten them. |
| `catalogue_public_suppressions` | Place or point, city, reason and lifecycle. Used for immediate removal across active and retained releases. |

The importer stores provenance without overwriting staff verification when a new feed arrives. A unique key such as `(source_policy_id, source_partition, external_id)` identifies a source entity where IDs are stable. Upstream release and observation timestamp distinguish different versions. A reviewed observation identifies the supported fact, for example a station gate's pin, a business name, or a public address. Treat a source that cannot supply a stable ID as an import-specific observation requiring matching. Version composite foreign keys to prevent a point or release from another city being attached accidentally.

### Coordinates, names and access

- PostGIS types use SRID 4326. Use `geometry(Point,4326)` for spatial browsing, `geometry(MultiPolygon,4326)` for city boundaries, and a matching geography expression or column for distance in metres. GeoJSON uses `[longitude, latitude]`. Use named API latitude/longitude fields where readability helps. Reject NaN, null required coordinates, out-of-range coordinates and invalid city geometry. A reversed latitude/longitude can be syntactically valid, so verify inclusion with `ST_Covers`. Approve legitimate boundary exceptions explicitly. [GeoJSON standard](https://www.rfc-editor.org/rfc/rfc7946.html) · [Neon PostGIS support](https://neon.com/docs/extensions/postgis)
- Store map pin precision as `ENTRANCE`, `ROOFTOP`, `REPRESENTATIVE`, `STREET`, `LOCALITY` or `UNKNOWN`. Keep verification state separate, for example `UNVERIFIED`, `REVIEWED_SOURCE`, `FIELD_VERIFIED`. A map rendering or upstream confidence score cannot promote a record to field verified.
- Normalize a search copy of names using deterministic Unicode normalization, spacing and case handling. Preserve original spelling, Hindi diacritics and curated local aliases for display. Support Latin transliterations explicitly. A name's normalization version is part of the published release.
- Use separate closures for venues and pickup points. A venue can remain open while one gate closes. Rank a suggested default by direction and applicable access rules, validate that it belongs to the venue, and show alternatives when useful. Use the city's configured time zone for schedules, with explicit validity dates. Launch with simple structured rules and a short access note. Complex time routing can follow field validation.
- Do not store private home locations or riders' saved places in public releases. Merchant contact information and photos need explicit publication permission. Store internal media through the existing media/authorization patterns. Business name, public address, category and wayfinding are sufficient for the first release.

## 7. Import, matching and release workflow

```text
Register source → Acquire → Stage → Validate → Match → Review → Apply to draft
                                               ↘ Quarantine / reject / retry
Draft → Build immutable city release → Validate and preview → Publish → Monitor
                                                                   ↘ Roll back
```

### Artifact and batch contract

An artifact manifest records `city_slug`, source policy ID, upstream edition, content hash, source URL, fetch time, boundary version, parser version, schema version and expected files. Keep snapshots private. Limit allowed file formats, decompressed size and row count. Stream large input and use server-defined column mappings. Store replayable normalized rows and row errors for an agreed retention period. Keep reproducibility metadata after bulky originals expire where the license allows it.

**Example batch manifest** with illustrative values. The operator writes the actual checksum of each artifact in the production manifest.

```json
{
  "schema_version": 1,
  "city_slug": "bhagalpur",
  "boundary_version": 3,
  "source_policy_id": "1796135073049",
  "upstream_edition": "manual-survey-2026-12",
  "adapter": "manual-csv@1",
  "acquired_at": "2026-12-12T09:00:00Z",
  "files": [
    {
      "path": "places.csv",
      "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
    }
  ]
}
```

- **Manual batch.** Admin opens Import, chooses city, uploads the CSV, and checks the dry-run summary before applying reviewed rows. Start with a modest size limit below the actual Vercel and API body limits. For larger files, use a scoped private object upload or a worker CLI. An importer never downloads an arbitrary URL supplied in an admin form. [Vercel deployment conventions](VERCEL_DEPLOYMENT.md) · [Vercel function limits](https://vercel.com/docs/functions/limitations)
- **Bulk batch.** An operator runs an extraction on a machine or container with the required storage, creates the manifest, and submits staged rows in bounded chunks. Use a write role restricted to the import path. For trusted worker jobs, benchmark PostgreSQL `COPY` into staging rather than inserting each candidate in its own API round trip. Persist the committed checkpoint and source digest. HTTP requests do not hold open a transaction during a download.
- **Retry behavior.** Use a unique batch idempotency key built from city, source, artifact hash and transform version. A replay returns the original preview or resumes after the last committed chunk. Reject a reused key with different input. Record the lease and heartbeat if a worker can be restarted. Keep batch and row status visible without indefinite polling when the admin page is in the background.

### Validation and deduplication

| Stage | Rule |
| --- | --- |
| Required fields | Verified city, usable name and category, valid coordinates for map publication, and approved source evidence |
| Coordinate screening | Strict range and SRID, city membership, land or access sanity and known placeholder detection. Flag suspicious repeated coordinates, reversed axes, and large moves. |
| Stable source key | Exact existing link for the same source namespace wins as a matching candidate. The canonical row still goes through version and policy checks. |
| Cross-source matching | Retrieve neighbours within a category-specific radius and compare normalized names, aliases, address, locality and permitted branch identifiers. Candidate confidence is advisory. |
| Nearby branches | Keep stores in the same building separate when unit, floor, branch identity or category differs. Merge a station building and its related station POI only after checking that they represent the same feature. Gates belong to the venue as children. |
| Updates | Show field-by-field changes, old/new pin on map and evidence. Preserve fields protected by first-party verification. A new non-verified coordinates feed never overwrites a verified gate. |
| Missing from new snapshot | Mark as unobserved and review. Closure or removal requires explicit evidence or a source policy that defines authoritative deletions. |
| Merge | Revise the survivor, preserve source links and create a redirect from old place IDs. Preserve historical ride snapshots and review links. A split creates distinct identities and requires explicit review. |

Use efficient matching windows to avoid pairwise comparisons across a city. A common name or nearby pin can provide a candidate, but automatic merges should be limited to source-backed unambiguous matches in the approved policy. Keep separate decisions for data validation, publication rights and real-world accuracy.

### Publishing and rollback

1. Build a candidate release from a consistent draft snapshot. Assign a unique release ID and a manifest hash. Materialize place, meeting point, aliases and attribution projections in that release. Record the version of normalization, ranking and overlay rules.
2. Check the expected draft watermark before publication. If edits occurred during the build, show building against an older draft and require an explicit rebuild or review under the agreed policy. Reject cross-city data, invalid defaults, unresolved duplicate/closure blockers, unsupported attribution and a sudden unexplained coverage drop.
3. Preview using the same query and overlay functions as production, filtered to the candidate release with admin authorization. Check map counts by category and ward, and test saved and previously selected place IDs.
4. Acquire a city-level publication lock. In a short transaction check expected active version, flip the city publication pointer, increment its monotonic version, and write audit data with actor, prior release, new release and summary. No heavy report or asset computation while holding the publication lock.
5. Serve immutable releases for a bounded compatibility window so mobile clients can finish a selection. Use revisioned keys for map and search. A client with an expired revision re-resolves the currently published place and asks for confirmation if the operational point changed. Rollback flips the pointer to a prior healthy release, increments the publication version, and leaves the audit trail intact.
6. Provide an immediate suppression path for a dangerous gate, private information or revoked rights. Apply suppression to both current and supported older detail/search/booking reads. Use a live suppression revision or short-lived cache validation for browse projections. Invalidate relevant caches. A previously generated tile may persist until it expires or is purged, so the server still revalidates point use on new quotes. Check license revocation and closure flags before rolling back.

### Retention and recurring jobs

- The existing single Vercel cron at **05:00 IST** may call `CityCatalogueService.runMaintenance(deadline)` from `cron.jobs.ts`. Use it to record due review work, expire stale drafts, reconcile orphan batch leases and prune eligible retained artifacts in bounded chunks. Register only when the feature needs scheduled work.
- No second cron trigger. Downloading GeoParquet, running Osmium, scraping pages, resolving a full city dataset and generating tiles are operator-run or authorized worker jobs. The API provides status and publication controls. It can return partial maintenance progress and resume on the next cycle.
- Retain prior public release projections long enough for rollback and client cache lifetimes. Keep ride snapshots under the existing ride policy. Store reviewer evidence separately with limited access and a deletion policy. Keep audit values and IDs rather than copying raw files into event histories.

## 8. API contracts

The pilot routes are registered in the API route manifest and audit taxonomy. They use the shared session guards, Zod validation, and API response envelope. Existing geocoding and ride endpoints remain compatible with older clients.

### Mobile read and correction routes

| Method and path | Contract |
| --- | --- |
| `GET /api/v2/city-catalogue/resolve-city` | Resolve latitude and longitude to a published city or return null outside coverage. |
| `GET /api/v2/city-catalogue/search` | Use `q`, `latitude`, `longitude`, optional `city_id`, and a limit of at most 25. Return ranked published places with precision, attribution, and release references. |
| `GET /api/v2/city-catalogue/viewport` | Use `west`, `south`, `east`, `north`, and `zoom`. Return up to 300 GeoJSON point features from the active releases intersecting the viewport. |
| `GET /api/v2/city-catalogue/places/:id` | Return the active place and its verified meeting points. Reviewer evidence and source references stay private. |
| `POST /api/v2/city-catalogue/corrections` | Use `place_id`, `message`, and UUID `request_key`. Limit each account to ten new reports per 24 hours. Replay the same submitted report safely. |

Search resolves an overlapping city boundary by smallest area, then city ID, unless the caller supplies a city ID. Flutter uses the current ride or map context and falls back to the existing location provider when the catalogue has no match or is unavailable. The map bounds its place overlay independently of the base map and route layers.

### Admin routes

| Area | Implemented route family under `/api/v2/admin/city-catalogue` |
| --- | --- |
| City setup and boundaries | `GET` and `POST /cities`, `GET /cities/:city` |
| Drafts, aliases, meeting points and source rights | `GET` and `POST /cities/:city/places`, `PATCH /cities/:city/places/:id` |
| Import staging and analysis | `GET` and `POST /cities/:city/imports`, `GET /cities/:city/imports/:id`, `POST /cities/:city/imports/:id/apply` |
| Review and corrections | `POST /cities/:city/places/:id/review`, `POST /cities/:city/places/:id/suppress`, `GET /cities/:city/corrections`, `POST /cities/:city/corrections/:id` |
| Release counters, publish and rollback | `GET /cities/:city/release-preview`, `GET` and `POST /cities/:city/releases`, `POST /cities/:city/releases/:id/rollback` |

Active administrators can manage all cities in the pilot. Draft writes and approval use optimistic versions. Release activation checks the draft and publication versions. Batch apply is idempotent. Lists use 30-row pages, and individual staged batches have at most 250 rows. Stale edits return `409 CATALOGUE_VERSION_CHANGED`, rejected city creation returns `422 CATALOGUE_INVALID_CITY`, and changed or revoked selections return `409 CATALOGUE_POINT_CHANGED`.

### Additive ride contract

Keep address, latitude and longitude inputs for generic locations. The client can attach a `catalogue` reference when selecting a published place. The optional `meeting_point_id` selects an exact verified gate. The ride service resolves the place with its revision, direction, and suppression status, then stores the server's authoritative coordinates and label. Moving the map pin clears the reference and returns to the normal custom pin flow.

```json
{
  "pickup": {
    "address": "Example Railway Station · East Gate",
    "latitude": 25.24115,
    "longitude": 86.98247,
    "catalogue": {
      "place_id": "1796135073049",
      "meeting_point_id": "1796135073050",
      "release_id": "1796135073051"
    }
  }
}
```

These IDs and coordinates are illustrative. Do not trust the client to mark a location verified. Snapshot the resolved name, direction, coordinates, access note, verification and identifiers at quote creation with normal expiry. Before booking, reject a point that has since been made unusable and offer a new selection. Keep existing routing, pricing policy, quote checks and trip transitions. The driver's route and receipt use booked coordinates. Verify real approach in the pilot since a routing engine can still snap an accurate point to a neighbouring carriageway.

## 9. Search and map performance

### Search quality and ranking

Use a single released catalogue as the default within supported cities. Build a bounded candidate set per city with exact normalized names, prefixes and aliases. Add typo tolerance for sufficiently long queries and category/locality tokens. Within each tier use match strength, city and local distance, operational status, useful verification, and curated priority. Stable ID breaks exact ties. Show neighbourhood, branch and venue type to help riders choose. A current exact branch should beat a popular but different venue. Keep historical training and ranking signals aggregated by place, subject to privacy thresholds if used.

Use an indexable exact/prefix phase and a separate measured trigram fallback. Filter by release/city first, cap candidates before calculating expensive exact distances, and avoid scanning all city rows on every keystroke. Rank in SQL and serialize only the display payload. Query provider fallback only when local results are insufficient and permitted. Apply timeout, rate limits, dedupe and precise provenance. Do not silently turn a provider search result into a stored catalogue row. [PostgreSQL trigram search](https://www.postgresql.org/docs/current/pgtrgm.html)

### Geospatial examples

The schema and SQL below are implementation guides. Check extension availability, query plans and explicit index expressions against the target PostgreSQL version. Keep all runtime values parameterized.

```sql
CREATE INDEX catalogue_release_places_geom_gix
  ON catalogue_release_places USING gist (geom);

CREATE INDEX catalogue_release_places_lookup_idx
  ON catalogue_release_places (release_id, map_rank, place_id);

CREATE INDEX catalogue_release_search_exact_idx
  ON catalogue_release_search_terms
  (release_id, normalized_name text_pattern_ops);

CREATE INDEX catalogue_release_search_similarity_gin
  ON catalogue_release_search_terms
  USING gin (normalized_name gin_trgm_ops);
```

```sql
-- Illustrative viewport projection. $1 is a resolved, authorized release.
-- $2..$5 are validated west, south, east, north. $6 is the zoom bucket.
SELECT p.place_id, p.display_name, p.category_key,
       ST_X(p.geom) AS longitude, ST_Y(p.geom) AS latitude, p.map_rank
FROM catalogue_release_places p
WHERE p.release_id = $1
  AND p.geom && ST_MakeEnvelope($2, $3, $4, $5, 4326)
  AND p.min_zoom <= $6
  AND NOT EXISTS (
    SELECT 1 FROM catalogue_public_suppressions s
    WHERE s.place_id = p.place_id AND s.active
  )
ORDER BY p.map_rank DESC, p.place_id
LIMIT $7;
```

The viewport points are geometries, for which the bounding-box predicate matches this projection. Cap bounds and validate longitude wrapping before running the query. Split or reject a wrapping viewport explicitly. Use a matching indexed geography expression with `ST_DWithin` for searches in metres. For dense areas, use deterministic grid limits or clusters at low zoom so one neighbourhood cannot consume most of the viewport budget. Benchmark realistic top results in `EXPLAIN (ANALYZE, BUFFERS)` on staging rather than judging only an empty city. [PostGIS distance predicate](https://postgis.net/docs/ST_DWithin.html)

### Map rendering and scale

1. **Pilot.** Send bounded GeoJSON for the visible city area. Fetch on camera idle, debounce small adjustments, reuse cached moving windows, abort superseded requests, and reject a late response from an older city or release. Do not read the full city place list per pan. Cap features and response size. On failure keep the basemap, active pin and last compatible visible overlay.
2. **Display hierarchy.** Show transit, hospitals, large campuses and commonly used landmarks at earlier zooms. Reveal smaller shops as users zoom in. When a place is selected, give that marker a dedicated higher layer. Show gate pins only at close zoom or when a venue is selected. Keep selected ride endpoints, live vehicle markers and route lines visually above catalogue markers. Apply normal collision rules to general points. Prefer deliberate symbol priority and clustering to enabling overlap globally.
3. **Scale trigger.** If a broad multi-city rollout exceeds mobile payload or rendering targets, move map projections to versioned vector tiles. Start with bounded generation from published projections, or build immutable tiles offline and serve them from a CDN. Verify Flutter MapLibre support for the chosen tile transport before choosing an archive format. Keep search and detail in SQL. Verify old release cache invalidation and immediate suppression paths before serving long-lived tiles. [PostGIS MVT](https://postgis.net/docs/ST_AsMVT.html)

Initial budgets to validate on representative devices and mobile networks: about 300 overlay features and a 150 KB compressed ceiling per viewport, sub-200 ms API p95 for warm catalogue search at the serving region, and less than 500 ms from settled user input to results for a warm local catalogue. Track warm and cold requests separately. Treat external fallback latency as a separate metric. Do not use search or overlay calls to drive route polling.

### Caching and access

Cache pure public projections using city, release, suppression revision, normalized filters and bounds or tile key. Include locale and ranking configuration wherever they affect a result. Use `ETag` and conditional requests when useful. Keep account bookmarks, device coordinates and user-specific ranking out of shared caches. Personalized endpoints use private cache handling. An authenticated API route should continue enforcing its access check on cache hits. If public tile delivery is introduced, include only fields explicitly approved for public redistribution.

Publish no full city dump as a convenient mobile endpoint. Page admin lists, bound searches and payloads, and prefer projection-specific queries over the current shared place score and photo joins for each map dot. Verify popularity or audit computations run offline or through bounded projections when traffic warrants them. Start with one PostgreSQL stack and introduce a separate search engine only if measured indexing or latency targets require it.

## 10. 1More Admin experience

Follow the existing [web design](WEB_DESIGN.md). Add **App → Places** with **Catalogue**, **Imports**, **Review**, and **Releases** tabs using existing primary/secondary navigation and breadcrumbs. Keep the city selector visible and identify the city in destructive or publication dialogs. Permissions should drive actions and data scope. Use real names and useful evidence, with technical IDs available in a compact supporting section.

| Surface | Workflow |
| --- | --- |
| City setup | Draw/import the service polygon in a map preview, review shape and neighbouring coverage, set locale, priority and rollout state |
| Catalogue | Filter by category, verification, open status and area. List name, locality, status, point count and last checked. Open a compact editor or an expanded map preview. |
| Place editor | Names and aliases, structured address, category, map pin, source references and orthogonal place/point verification. Separate pin placement from source claims. |
| Meeting point editor | Map preview of previous and proposed pins, gate name, trip direction, default rank, approach side, access notes, evidence and expiry |
| Imports | Choose existing approved source and city, select an artifact, dry run, inspect summaries and row errors, apply reviewed candidates to draft |
| Review | Side-by-side candidate and existing record, coordinate difference, source and reason. Resolve duplicate, accept selected fields, reject or request a visit. |
| Releases | See current revision, draft count, coverage deltas, map preview, attribution, publish/rollback actions and audit history |
| Support | Find a venue from a receipt snapshot, compare current edit and availability, file an access correction or escalate a dangerous gate for suppression |

Reuse shared panels, fields, `CatalogPanel`, `Dialog`, `ActionMenu` and skeletons. Prefer paginated grids or tables for editorial records and a dedicated preview when a map needs space. Stable sizing, keyboard focus, one relevant scroll container and empty/loading/error states apply to any new surface. Publishing and import apply are explicit buttons with scope and counts. Review decisions name which revision and facts they approve.

## 11. Rider and driver app behavior

- **Discovery.** Home resolves the catalogue city from service context or the visible area. It displays approved public landmarks at configured zoom levels. The database still filters private saved places by owner. Demo mode can show a small fixture city and gate choices through a scoped source.
- **Search.** Show the place name, locality, category and optional branch. Search the catalogue first in the active city and offer flexible locality context. A provider fallback remains separately identifiable by source and precision. Do not hide the manual map picker when the catalogue is unavailable.
- **Selection.** Tapping a venue from search or the map opens the existing style of black header and white body sheet when there is a meeting point choice. Keep the default gate clear, show alternatives, and preserve the rider's explicit choice as they review the quote. If there are no verified points, allow the generic pin path with an honest precision cue.
- **Driver navigation.** Show the same booked name and gate, address and short approach note. Add an action for a closed gate or wrong-side pin. Corrections enter review and cannot change the active trip. Any rider/driver agreement to move an active pickup follows a separate existing or explicitly designed ride workflow.
- **Map lifecycle.** Reuse the screen's existing MapLibre controller. Add sources and layers when the style loads, restore them after a style change, and update their GeoJSON in place. Active route overlays and location controls keep their interaction and visibility. Apply safe areas and text scaling to map controls and sheets.
- **Privacy and accessibility.** Keep attribution readable and reachable above the map sheet. Expose an accessible list alternative where markers are visual only. Show localized names when available. Never transmit an account's saved addresses or trip history to a bulk provider, public overlay or editor export.

## 12. Operational controls and incident response

Instrument by city, release, query tier and source status. Dashboard metrics should answer whether enough destinations exist, whether users can find them, whether map browsing exposes them, and whether the driver reached the agreed pickup.

| Check | Signal and response |
| --- | --- |
| Import quality | Input, valid, duplicate, unmatched, coordinate error and rejected counts by source. Quarantine if counts or coordinate distribution shift unexpectedly. |
| Release quality | Diff totals, coverage by area/category, missing licensed attribution and gate permission conflicts. Preserve previous healthy release. |
| Lookup latency | Search/viewport response time and size, database execution, query candidate size, fallback frequency, cache hit ratio and cold starts. |
| Search coverage | Empty search rate, selection rate, expected destination recall and correct branch rank. Retain aggregate measures and separately reviewed examples. |
| Trip precision | Wrong-gate corrections, repeated pickup moves, reviewed point error and arrival failures. Aggregate where feasible. Raw passenger location trails are excluded from public exports and routine telemetry. |
| Staleness | Due reviews for high-traffic gates, old verification dates and source revocation. Review frequency depends on category and local change rate. |
| Abuse | Permission failures, unusual bulk reads, repeated correction spam and worker source restrictions. Use existing rate controls and role-scoped audit. |

### Runbooks

- **Wrong city or an unexpectedly sparse release.** Compare the published pointer, city resolution and release manifest against the approved preview. Roll back the affected city's pointer only, then rebuild from the reviewed draft.
- **Closed, unsafe or wrongly routed gate.** Suppress the point promptly. Leave the venue and other valid gates visible. Check impacted caches and new quotes. Existing trips retain their snapshots and use normal support handling.
- **Bad import or parser regression.** Quarantine the batch and compare its last successful artifact. Re-run in staging against fixed adapter fixtures. Publication remains a separate action.
- **Provider unavailable or a source permission changes.** Stop future collection and fallback for that source. Find affected observations and releases, suppress or build a compliant release, purge relevant cache entries and apply retention rules. Keep audit and existing ride references as allowed.
- **Database or worker interruption.** Keep serving the last healthy release. Resume idempotent staging at its committed checkpoint. Preserve the publication pointer and audit transaction together. Review failed jobs and their lease age through admin.

## 13. Security, privacy and standards

| Concern | Implementation |
| --- | --- |
| Authorization | Reuse existing guards and current actor ID. Apply city scope, role and active status on every mutation. Keep source records and staged data off public projections. |
| Untrusted content | Zod DTOs, server-side bounds, file-size and decompression caps, parameterized SQL, plain text display, sanitization for any allowed document format, and output escaping for CSV. Never render source HTML in a live privileged admin page. |
| Source acquisition | Operator-approved sources with restricted egress and host/path allowlists, redirect revalidation, private/link-local destinations blocked, time and size caps and a separate worker. Use existing private asset storage and avoid secrets in output. |
| Personal data | Discard personal numbers, private profiles, houses and unrelated text from inputs. Restrict evidence access and redact road photos where required. Keep correction submitter data separate. |
| IDs and time | Millisecond-format string IDs from the existing allocator, source IDs as namespaced strings, UTC timestamps with configured city time zone for human times and access schedules. |
| Interoperability | RFC 7946 GeoJSON for map exchange, GeoParquet as an input for bulk datasets, valid BCP 47-compatible locale tags, and documented CSV schema versions. Track source and license per record. [GeoJSON standard](https://www.rfc-editor.org/rfc/rfc7946.html) |
| Safety and accessibility | Record pickup access restrictions, avoid unverified accessibility claims, show when an address is approximate, and keep attributions readable. Prioritize corrections about gates drivers cannot safely reach. |

### Deployment sequence

1. Confirm extension privileges and capacity on the intended direct database URL. Review PostGIS unsupported Prisma types and SQL-only indexes to avoid accidental schema churn. Keep migrations compatible with the target versions and check generated migration and schema-sync previews. Follow the repository's deploy, sync and client generation sequence. Use an isolated branch with synthetic or authorized data for integration verification.
2. Deploy additive catalogue routes behind city rollout state and keep mobile fallbacks. Confirm older app builds can still search, place pins and book using the existing API paths.
3. Ship the admin draft and import tools. Stage a pilot release, run the live-map/search preview, confirm access restrictions and check counters. Switch the pilot city only after acceptance.
4. Roll out mobile catalogue reads. Watch search quality, API/database load and device rendering against baseline. Increase coverage in city cohorts. If the mobile work introduces native dependencies, permissions or bundled assets, use the repository's new base release process. Classify any Dart-only update using the existing Shorebird compatibility rules.
5. Rehearse and document rollback. The city release pointer is the first rollback control. Client rollout state can disable the new catalogue paths and restore the existing location UI.

## 14. Implementation phases and acceptance

### What is in the repository

| Layer | Implementation |
| --- | --- |
| Database | `apps/api/v2/prisma/migrations/202612120001_city_catalogue` holds the PostGIS and trigram indexes, draft data, immutable release snapshots, staged imports, suppression and correction tables. Release reads use raw parameterized SQL. Source permissions and meeting-point evidence are embedded in the draft record and copied with its revision. |
| API | `apps/api/v2/src/features/city_catalogue` validates coordinates, clips input to city boundaries, exposes only active releases and checks the selected meeting point again at booking. Access to mutation routes uses the existing verified admin model. |
| Admin | **App → Places** contains **Catalogue**, **Imports**, **Review**, and **Releases**. Use the shared fields, dialogs, badges, menus and loading states. |
| Mobile | Rider search and Home map selection open a solid sheet with current place details and verified gates. Saved Places uses the same catalogue in its location suggestions. The driver map can show the local catalogue and the shared trip route view can display the booked gate note. The existing base map, geocoder, and custom pin remain available. |

### Catalogue interface

- Admin keeps city selection, release totals, and the results list in one shared panel. Rows use the workspace badges and action menu. Editors and import previews scroll within a compact dialog while keeping the footer actions visible. Map zoom and priority sit under **Map display**.
- The mobile picker uses the ride sheet header and compact, divided rows. The selected place name and address are shown separately. The correction form stays inside the sheet and uses the shared solid field and button.

### Verification

- The catalogue migration was applied to `lif_test` using the direct connection. The Prisma schema diff was empty after deployment, schema sync reported it was up to date, and client generation succeeded.
- The NestJS build, API format check and all 265 API unit tests passed after regenerating the schema client.
- The PostgreSQL smoke test exercised the migration in a transaction with isolated fixture data and rolled back on completion. It covered import replay, city lookup, local-script aliases, publication, search/map parity, private evidence filtering, gate direction, corrections, rollback, and suppression.
- The React build, format check, and Chromium test for approving and publishing a draft passed. The CSV converter handled a quoted place name, rejected an invalid coordinate, and recorded the source hash.
- Flutter analysis and the focused catalogue sheet, location search, and booking controller tests passed. Six existing Saved Places UI tests also fail on the unchanged baseline. Real GPS, MapLibre label placement, and a real two-device ride remain pilot acceptance checks.

### Operate the pilot

1. In **App → Places → Catalogue**, add the city with its approved WGS84 Polygon or MultiPolygon. Use longitude first, then latitude. Record the source and permission for each batch and venue.
2. Add priority venues and verified gates by hand. Include a local name people search for, a real address, a field evidence note and the permitted pickup or drop-off direction for each verified gate.
3. For an approved extract, run the converter from the repository root. Use a separate output directory for each acquisition batch.

   ```sh
   node apps/api/v2/scripts/city-catalogue/prepare-places.mjs approved-city.geojson ./city-import
   ```

   Input can be an approved GeoJSON `FeatureCollection`, GeoJSON sequence, or the local branch observations produced by the JSON-LD example in §5. The converter writes CSV files of up to 250 rows and a JSON report containing the input SHA-256, counts and output filenames. It skips unsupported geometry and missing coordinates. For a licensed polygon dataset, prepare representative points in GIS and record their precision before import. Use one source per batch so publication carries the correct attribution.

4. In **Imports**, stage each CSV and enter source, licence, attribution and a reference to the acquisition record. Check the candidate decisions before applying. Reconcile duplicates against the existing draft. Applying a batch creates draft places. It preserves manually verified gates on existing places.
5. In **Catalogue**, review drafts and approve each place after checking the map pin, names, rights and gate evidence. In **Releases**, check the available counts and publish. Open the mobile Home map in that city's coverage to compare search, visible places and gate directions against the field set.
6. Triage reports in **Review**. Edit and reapprove a corrected draft, then publish it. For a severe issue, hide the place immediately. Suppression survives release rollback and fresh clients stop seeing the place. The release list can restore a previous approved snapshot for wider regressions.

### Phase 0 · Pilot and quality baseline

- [ ] Assign city owner, reviewer and source owner. Approve the operational boundary and priority categories.
- [ ] Collect 100 independently verified local destinations and 30 important pickup points. Include small and recently moved businesses, aliases in Hindi and English, two branches with the same name, and venues near the city boundary.
- [ ] Measure existing search recall, discoverability at zoom levels 15–18 and gate error. Keep a held-out set for release checks.
- [ ] Prove extension availability, source permissions, and provider/display requirements for the chosen pilot. Record the expected costs and who owns recurrent checking.

### Phase 1 · Catalogue foundation and manual city editing

- [x] Add SQL migrations, Zod input, raw Postgres repositories and verified admin access. Preserve existing place entities and make the ride contract additive.
- [x] Deliver city setup, names/aliases, venue and gate editing, source evidence, duplicate detection in imports, and audit. The published projections exclude source references and reviewer evidence.
- [x] Add immutable releases, prepublication counts, versioned publication and rollback. Verify the core workflow in an isolated PostgreSQL fixture.
- [ ] Add city-specific editor/reviewer scopes and an interactive comparison of draft and current release geometry after the pilot requires those controls.
- [ ] Enter pilot landmarks and pickup points manually. Confirm the production-scale workflow with city operations staff.

### Phase 2 · Search, overlay and booking

- [x] Serve search, place detail and bounded viewport data from the active release. Exercise a local-script alias and suppression in PostgreSQL.
- [x] Integrate Home search and the map overlay, Saved Places suggestions, and driver route display. Preserve location-provider and custom pin fallbacks.
- [x] Validate point/direction/revision on quote and booking, and snapshot the booked gate and note.
- [ ] Verify a complete rider-to-driver trip on devices, including after a corrected release and from an older app build.
- [ ] Measure SQL plans and mobile frame/render performance. Test stale requests, route overlay visibility and lower-end device behavior.

### Phase 3 · Controlled source imports and correction loop

- [x] Implement CSV dry run, staged batch replay and a local converter for approved extracts and branch observations.
- [x] Add duplicate candidate flags, evidence notes, approvals and a correction queue. Import apply creates new drafts only, so unrelated verified gates remain stable.
- [x] Exercise out-of-city rows, repeated apply, rollback and immediate suppression in PostgreSQL.
- [ ] Import an approved Overture or first-party subset and measure coverage. Record the rights and refresh procedure for each subsequent source.
- [ ] Add bulk licence revocation, merge redirects, and drift monitoring when source refreshes are operating at scale.

### Phase 4 · Expansion and ongoing maintenance

- [ ] Add bounded catalogue housekeeping to the existing cron if needed. Confirm other scheduled jobs remain unaffected.
- [ ] Roll out by city, measuring both catalogue coverage and usable entrances. Collect feedback from riders, drivers and support staff.
- [ ] Increase data and rendering capacity only after real query and payload measurements. Consider versioned vector tiles when the GeoJSON overlay reaches pilot budgets.
- [ ] Publish a city operator checklist and schedule verification of high-traffic points.

### Required regression and validation matrix

| Area | Representative checks |
| --- | --- |
| Import | Replays create no duplicate records, errors have row references, partial staging can resume, bad source rights block publish, changed rights suppress affected records |
| Geospatial | WGS84 order, an apparently valid reversed coordinate, invalid and overlapping boundaries, out-of-city points, viewport bounds, metres versus degrees, known correct side of road |
| Search | Exact names, aliases, partial spellings, Hindi and Latin variants, nearby branches, distant exact intent, unsupported cities, unavailable fallback |
| Publication | Concurrent admin edits, concurrent publish, review of old draft, old-client release selection, emergency suppression, rollback and audit consistency |
| Ride integrity | Confirmed gate preserved from quote to driver view and receipt, a changed or unsafe point forces reselection before booking, moving a pin clears verified association |
| Security | Non-admin writes, city scope mismatches, staged or personal data via public queries, CSV formula export, oversized files, blocked source URL and private attachment access |
| UI | Admin review navigation, keyboard, responsive previews, rider picker, driver view, legacy and demo flows, degraded network, attribution and map rendering on a physical device |

At implementation time, use the repository verification commands for the changed areas and record measured results. API coverage should include raw PostgreSQL integration tests against an isolated database. Admin review and publication need browser-level validation. Flutter needs controller and real-map/device validation, especially reopening a booking with a different active catalogue release.

## 15. First release recommendation

Ship manual city editing and the shared search/map release before building a large ingestion operation. Populate the highest-value Bhagalpur destinations with first-party names and pickup points, then import a bounded Overture subset and review the new coverage against the same test set. Bring in OSM or approved directories only for gaps that matter. A city editor should be able to fix the incorrect gate or missing shop in one workspace and see the correction in search and on the map after publication.

### Ongoing ownership and cost

Give a named person responsibility for each city's coverage and correction queue, a separate owner for source licensing, and an engineer for import and publication reliability. Track time per verified venue, time to resolve a gate correction, database storage by retained release, egress per map session and cost per successful provider fallback. The largest recurring manual cost is likely field verification. Use the pilot to measure it and focus repeat surveys on high-use or rapidly changing locations. Decide on paid feeds or a separate search service only after comparing their measured contribution to quality and cost.

Source permissions, local provider coverage, performance budgets and city approval still need the pilot checks described above. The local converter is ready for an approved input. No city or venue data has been published and the deployment should start with a verified city boundary and sources.
