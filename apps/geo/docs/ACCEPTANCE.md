# P15 and P16 acceptance

29 December 2026 · Windows x64, NTFS, local launcher and CSV storage.

## Source rights and threat review

| Pathway | Enforced scope and evidence |
|---|---|
| Bihar Ward ArcGIS | Signed-out layer metadata, scoped official IDs, extent and count-only reference queries. The exact polygon is gated independently at registration, analysis and export. |
| Bihar SEC Form 6 and Bihar GIS browser | Public references only. Operator-visible source links and allowlisted network reads. SEC polling, government facilities and private contact columns remain outside approved processing. |
| Overture and regional OSM | Exact releases and pin checks. Per-record licensed inputs serve reference exports. Policy blocks reference-only rows at the canonical sink. The OSM line keeps its source and attribution. |
| Overpass and Google | Inactive or unapproved collection stays blocked. The Google admission check exited 4 before opening a request. |
| Geofabrik index and checksum | Exact public archive scope and checksum syntax. Only allowed committed payloads are retained. |
| Civic documents, supplemental data and public works | A local artifact requires the registered source, file digest and operation-specific permission. Only bounded public fields enter the adapter. |
| Survey and historical data | Local roster, expiry, review evidence, scope checks and distinct actor roles. Historical material stays outside discovery. Only source- and boundary-admitted rows count towards positive recovery. |

| Risk | Control |
|---|---|
| URL manipulation, private network addresses and redirects | Exact HTTPS origin and typed parameters. Public address validation and a pinned connection. Redirects fail closed. |
| Archives and dependency substitution | Official package origin, expected SHA-256, bounded archive counts and sizes, member admission, staged install and pinned version checks. |
| Malicious or malformed source documents | Bounded response and parser inputs, typed schema checks, clean failure for incomplete pages, rejection of private data and separate original geometry roles. |
| Browser state and credential leakage | Signed-out temporary worker context, source isolation, allowlisted headers, no authenticated fallbacks, redacted console error text and metadata-only source logs. |
| Paths, shell and spreadsheets | Local-drive and reparse-point checks, typed IDs and literal arguments. Spreadsheet-safe views neutralize formula text while retaining canonical values. |
| Expired data, replay and interrupted state | Current policy rechecked before reads and derived output. Scoped fetch expiry removes the payload and retains its receipt. Immutable staging and locks preserve prior good state after interruption. |

Run `source expire --id SOURCE --field FIELD --key KEY --offline` to inspect and enforce retention on one managed download bucket. Existing third-party transfers or local source files outside the managed bucket are handled separately.

## Dependency disposition

The original release bootstrapped the official CPython 3.12.10 Windows archive with its locked SHA-256. The exact NumPy,
Shapely, certifi and osmium wheel matches were verified through PyPI release metadata. The locked pyproj 3.7.2
Windows wheel was absent from the current release listing, but its pinned publisher CDN bytes still matched SHA-256.
The five package/version pairs returned no matching PyPI advisories from the OSV query. The measured native runtime
versions were OpenSSL 3.0.16, GEOS 3.13.1 and PROJ 9.5.1. Package advisory results cover the queried packages and
versions. [OSV](https://osv.dev/) · [PyPI pyproj 3.7.2](https://pypi.org/project/pyproj/3.7.2/)

On 29 December 2026 the app-local runtime moved to CPython 3.14.11, the matching Windows geometry and osmium wheels, and a separately pinned Node 24.24.0 binary. Both runtimes report OpenSSL 3.5.10 from the supported 3.5 LTS series. The five pinned Python package versions returned zero OSV PyPI matches. The local launcher rejects older interpreter versions, and the browser worker checks the official binary’s SHA-256 before use. Workstation-wide installations are outside the release.

**G6 passed for this pinned Windows release after regression.** The live reference check passed 134 tests, including download and cached browser binary verification. The app-local Node worker also rendered the approved signed-out SEC Form 6 reference. See the [latest runtime checks](../managed/output/open_gates/runtime_receipt.json).
[CPython 3.14.11](https://www.python.org/downloads/release/python-31411/) ·
[OpenSSL support roadmap](https://www.openssl-library.org/roadmap/) ·
[Node 24.24.0](https://nodejs.org/en/blog/release/v24.24.0/)

## Ward 01 evidence and comparison

The catalogue and geometry in Downloads anchor the historical comparison. The historical polygon object and scope
match current identity metadata. Reuse and effective revision for current spatial classification remain unverified.
The current official polygon sync returned exit 4. [Bihar Ward layer](https://gisserver.bihar.gov.in/arcgis/rest/services/AdministrativrBoundaries/Ward/MapServer/0)

The independent extraction scanned the 26 December OSM extract and fetched the 16 December 2026 Overture release
again from its public endpoint. The new 35-row Overture GeoJSON matched the saved SHA-256 byte for byte. The
exhaustive plan evaluated the 35-category task frontier separately from historical names and rechecked 35 point
references. The isolated managed ledger records zero spend. [Overture client documentation](https://docs.overturemaps.org/getting-data/overturemaps-py/)

The 68 historical rows reconcile into 17 outside, two coordinate conflicts, two geographic references, 28 unresolved
or reference rows, ten map-derived historical positives with no reuse permission, and nine historical positives
without admitted source and boundary evidence. The positive recovery denominator is zero. This leaves historical
recovery undefined. The export has 35 reference-only points and one waterway, with zero verified actual inside
points and zero readiness. The 16-case candidate sample freezes 11 calibration and five holdout cases. The
sample is a candidate audit, and independent field adjudication has not begun.

```powershell
.\Run-Geo.ps1 benchmark --run $runId --workspace $pilotRoot --baseline $historicalCsv --baseline-sha256 $csvHash --historical-boundary $historicalGeoJson --boundary-sha256 $geoHash --offline
.\Run-Geo.ps1 verify --bundle $benchmarkBundle --offline
```

**G7 is inconclusive.** To make the next comparison admissible, register the effective authoritative polygon and its
reuse evidence, review row-level source rights for the historical positives, and record owner and field-team approvals
for independent comparison. Keep the frozen holdout out of tuning and rerun the benchmarks after any scoring change.
[Runbook](../../../context/1MORE_Geospatial_Data_Engine_Implementation_Runbook.md) · [Verification evidence](../../../TEST_REPORT.md#geospatial-p15-and-p16)
