# 1MORE Geospatial Data Engine

Run from PowerShell. The fixture pipeline is the working foundation. The live profile reports its source and boundary blocker until official inputs are established.

```powershell
Set-Location C:\F0526\Quest\lif\apps\geo
.\Run-Geo.ps1 run --fixture
.\Run-Geo.ps1 doctor --offline
.\Run-Geo.ps1 status --run <run-id> --offline
.\Run-Geo.ps1 resume --run <run-id> --offline
.\Run-Geo.ps1 verify --bundle <bundle-path> --offline
.\Run-Geo.ps1 batch --fixture --ulb 249630 --wards '01,02' --offline
```

The first run reuses an installed interpreter matching `runtime.lock.json` or prepares the pinned Windows x64 interpreter inside `.runtime`. The fixture uses the standard library. Later runs can operate offline. A permitted browser render prepares the separately SHA-256-pinned Node executable from `browser.lock.json`. Set `--root` to keep disposable fixture runs in a separate local directory.

## Foundation operations

Launch with no arguments to open or resume the configured Ward 01 job. This job records its boundary/source blocker and exits 4 while the live prerequisite is unresolved. `run --fixture --offline` exercises eligible local data. A repeated launch resumes its single compatible incomplete job. Multiple matches return their IDs and exit 3. `refresh --fixture --offline` always starts a new revision. `batch --fixture --ulb 249630 --wards '01,02'` saves its member plan before processing. Resume an interrupted batch with `batch --resume-batch <batch-id> --offline`.

The launcher exposes `state inspect`, `state backup`, `state restore`, `state rollback`, `state migrate` and `state spreadsheet`. Give each command the ward scope with `--ulb 249630 --ward 01`. The ward state contains immutable CSV snapshots, a checksum list and a replaceable HEAD pointer. `verify --bundle <snapshot-directory> --offline` checks a snapshot without advancing HEAD.

For transfer, copy the verified backup directory into the receiving root's `incoming` directory. Keep its revision directory name. Pass that name as `--incoming` and the original manifest checksum as `--manifest-sha256` to `state restore`. A repeated restore is a no-op. Divergent lineage creates a conflict report and preserves the accepted revision. The foundation's transfer path accepts synthetic data. Real-source transfer requires verified onward-sharing rights.

Run `tests/check-launcher.ps1` for isolated bootstrap, interruption and warm launch checks. Run `Run-Geo.ps1 check --offline` for the foundation fault matrix and existing regression checks. [Acceptance evidence](../../TEST_REPORT.md)

Fixture outputs contain synthetic catalogue rows. Their import-ready CSV is empty. The run prints the output directory and saves its work under `managed/work` by default. Resume verifies committed tasks before continuing. If a committed file is damaged, keep the directory for inspection and use its error path to locate the failed check.

List current registry candidates with `ward list --ulb 249630` and source evidence status with `source list`. The foundation's `source probe --id bihar_begis` reports local onboarding status. Live transport is pending.

Inspect a local WGS84 boundary and check a point with:

```powershell
.\Run-Geo.ps1 boundary inspect --file tests/fixtures/boundary.geojson --point 11 11.5
.\Run-Geo.ps1 check --offline
.\Run-Geo.ps1 check --live
```

The first geometry command verifies and prepares pinned local wheels. Subsequent geometry commands can run offline. Inspection and projected grid planning report on the supplied shape without assigning official status. Boundary sync can retain a file only when the source and exact file checksum are registered and the current ward-specific policy allows local boundary retention. No shipped Bihar policy currently grants that allowance.

`check --offline` runs the local regression suite. `check --live` checks the official ArcGIS schema, Ward 01 identity and SEC Form 6 directional references. These live reads use the signed-out governed HTTPS transport.

```powershell
.\Run-Geo.ps1 jurisdiction list --district Bhagalpur --offline
.\Run-Geo.ps1 ward sync --ulb 249630
.\Run-Geo.ps1 ward list --ulb 249630 --ward 01 --offline
.\Run-Geo.ps1 source list --offline
.\Run-Geo.ps1 source probe --id bihar_ward_layer
.\Run-Geo.ps1 boundary references --source bihar_sec_form6 --ulb 249630 --ward 01
.\Run-Geo.ps1 boundary sync --source bihar_ward_layer --ulb 249630 --ward 01
```

Ward sync saves official identity observations under the managed registry. For current Ward 01, boundary sync reports `BOUNDARY_UNAVAILABLE` with exit 4. A reusable polygon requires a registered effective revision and current permissions. The reference envelope and Form 6 directions support local review.

```powershell
.\Run-Geo.ps1 government list --offline
.\Run-Geo.ps1 government probe --layer school
.\Run-Geo.ps1 browser list --offline
.\Run-Geo.ps1 browser run --flow sec_form6
.\Run-Geo.ps1 browser run --flow geofabrik_checksum
.\Run-Geo.ps1 discovery run
```

The isolated browser worker uses installed Chrome or Edge and Node.js. The browser consumes documents fetched by the governed HTTPS transport. Managed receipts carry status and artifact revisions. Discovery uses the dated, verified local extract in `managed/source_scratch` and writes immutable CSV and GeoJSON under `managed/output/locality_graph`. Use `verify --bundle PATH --offline` to check a saved graph. A reviewed civic document can enter through the registered `civic_documents.csv` scope and exact checksum once its acquisition, processing, retention and derivation are eligible.

```powershell
.\Run-Geo.ps1 supplemental list --offline
.\Run-Geo.ps1 supplemental collect --offline
.\Run-Geo.ps1 search run --fixture-boundary tests/fixtures/search_scope.geojson --category EDUCATION --offline
.\Run-Geo.ps1 search plan --reference-envelope --category EDUCATION
.\Run-Geo.ps1 search run --plan <plan-id>
.\Run-Geo.ps1 search status --plan <plan-id> --offline
.\Run-Geo.ps1 search resume --plan <plan-id>
```

Supplemental review bundles preserve source, page, row, date and checksum. `supplemental survey` validates local CSV, GPX or GeoJSON using `--file`, `--format` and `--sha256`. Structured PDF text requires `pdfinfo` and `pdftotext`. Scanned PDFs use the optional `--ocr eng`, `--ocr hin` or `--ocr eng+hin` path with local Poppler rendering and Tesseract. OCR outputs are review leads.

Search plans are network-free. Use `--boundary-revision` for an eligible registered ward polygon, `--reference-envelope` for licensed review without a ward coverage denominator, or `--fixture-boundary` for synthetic verification. `--graph-revision` adds a verified locality graph. Plans live under `managed/work/search` and attempts, results and audits under `managed/work/search_runs`. Exit 0 identifies a completed configured frontier, exit 3 a partial run, exit 4 a policy or source block, and exit 5 an execution failure.

```powershell
.\Run-Geo.ps1 taxonomy list --offline
.\Run-Geo.ps1 taxonomy classify --source approved_directory --type library --role PLACE --offline
.\Run-Geo.ps1 taxonomy variants --name '<source name>' --locality '<observed locality>' --offline
.\Run-Geo.ps1 taxonomy coverage --bundle <licensed-bundle> --plan <plan-id> --offline
.\Run-Geo.ps1 resolution build --bundle <licensed-bundle> --bundle <locality-graph> --plan <plan-id> --offline
.\Run-Geo.ps1 resolution inspect --entity <uuid> --offline
.\Run-Geo.ps1 resolution history --offline
.\Run-Geo.ps1 verify --bundle <identity-revision-folder> --offline
```

The taxonomy retains original source types, prioritised labels, role restrictions and a bilingual glossary. Mapping edits replace the reviewed CSV mapping table. Use `taxonomy review` to see the active version, `taxonomy apply --file … --expected … --actor … --reason …` to publish a reviewed table, and `taxonomy rollback --revision … --expected … --actor … --reason …` to restore an archived version. The versioned YAML export uses JSON-compatible YAML 1.2 and local CSV remains the edit format.

Identity snapshots separate field evidence, members, aliases, coordinate candidates, match decisions and recovery queries. Use `resolution split --entity … --observation-id … --expected … --actor … --reason …`, `resolution merge --entity … --other … --expected … --actor … --reason …`, or `resolution rollback --revision … --expected … --actor … --reason …` for reversible review decisions. Synthetic review uses `--fixture --observations … --fixture-boundary …` and a separate state folder. Ward 01 licensed observations are review evidence and its missing official polygon keeps actual point selection blocked. Even a corroborated synthetic pin stays outside Places import.

[Runbook and implementation status](../../context/1MORE_Geospatial_Data_Engine_Implementation_Runbook.md) · [Step checklist](docs/IMPLEMENTATION_BOARD.md)

Use coverage plan with an explicit fixture boundary, categories and task budget to write a deterministic CSV frontier. Coverage audit reports successful, verified-empty, failed, pending, and budget-skipped tasks separately. Resolution review proposes links from local observations without merging them. Places preview accepts a verified synthetic bundle and writes a rejection report with zero eligible rows.

For live, explicitly unclassified POI candidates in the official Ward 01 reference rectangle:

```powershell
.\Run-Geo.ps1 ward extent --ulb 249630 --ward 01
.\Run-Geo.ps1 candidates collect --ulb 249630 --ward 01
.\Run-Geo.ps1 places preview --candidate-bundle <bundle-path> --offline
```

If the bounded Overpass query is unavailable, the candidate command also accepts a dated Geofabrik Eastern Zone PBF with `--extract` and its published `--publisher-md5`. That path scans selected public nodes and ways whose vertices all fall in the rectangle. It marks way centres as representative. Both paths produce a distinct ODbL candidate bundle. The preview records rejection for unverified ward membership, with no Places import CSV.

The Ward 01 pilot also used the [Overture CLI](https://docs.overturemaps.org/getting-data/overturemaps-py/) with the reference rectangle and release `2026-12-16.0`. Import such a capture with `candidates import-overture --ulb 249630 --ward 01 --file <geojson> --sha256 <capture-hash>`. The candidate reader retains place names, categories, coordinates and source licences and drops contact fields. Use `candidates verify --bundle <path> --offline` to verify its CSV and manifest.

`candidates reference --bundle <path>` performs up to 50 public count-only checks for published Overture points. `places preview --candidate-bundle <path> --reference-bundle <path> --offline` produces the local review list and full rejection report. An intersection includes a possible edge hit. The reference report keeps all rows ineligible for app import until the official polygon revision and reuse gate are resolved.

## Spatial and survey review

For integrated quality export, resume, scheduler use and captured terminal sessions, see the [operator quick reference](docs/OPERATIONS.md).

For the security, performance and independent Ward 01 checks, see the [P15 and P16 acceptance record](docs/ACCEPTANCE.md).

For multi-ward planning, team kits and cross-ward comparison, see [multi-ward operations](docs/MULTI_WARD.md).

Run `spatial build --identity-bundle PATH --offline` with an immutable resolution revision. Add `--boundary-revision ID` for a registered official polygon, `--neighbour WARD=ID` for each approved neighbour and `--band-m 15` to configure the 10–25 m review band. Add `--graph PATH` to preserve eligible original features and create separate clips. For reference-only replay, supply `--references PATH --candidate-bundle PATH`. `spatial inspect --bundle PATH --offline` checks the current permissions, hashes and summary. Outputs are in `managed/output/spatial_qa`.

Optional `--road-id ID` uses `config/spatial_road_inputs.csv`. Put the exact permitted WGS84 GeoJSON in `managed/incoming/spatial/` and register its SHA-256 and source field. Roads must be line features with unique `id`, explicit `access`, `motor_vehicle`, `barrier` and `level` properties. Unknown access, barriers, level conflicts and competing segments withhold a snap. Observed and proposed snap coordinates occupy separate columns.

```powershell
.\Run-Geo.ps1 survey plan --spatial-bundle $spatialBundle --offline
.\Run-Geo.ps1 survey export --offline
.\Run-Geo.ps1 review list --offline
.\Run-Geo.ps1 review inspect --case $caseId --offline
.\Run-Geo.ps1 survey sample --offline
```

Scope defaults to Bhagalpur Ward 01. Supply `--ulb` and `--ward` together for another scope. Use `--fixture` only with synthetic spatial evidence. Planning emits a locality-grouped operating sheet and blank observation template under `managed/output/survey`. Once Q52 and Q55 are recorded, configure approved local Windows principals and their roles in `config/survey_roles.csv`. Record the approval evidence and expiry in `config/survey_policy.csv`. Each scoped actor has a distinct Windows principal. Field admission, catalogue use, pickup use and independent sampling have their own policy flags.

```powershell
.\Run-Geo.ps1 survey assign --case $caseId --actor $owner --assignee $surveyor --expected $revision --reason 'Approved ward survey' --offline
.\Run-Geo.ps1 survey export --assignee $surveyor --actor $owner --offline
.\Run-Geo.ps1 survey import --file $observations --format csv --sha256 $sha256 --actor $surveyor --expected $revision --dry-run --offline
.\Run-Geo.ps1 survey import --file $observations --format csv --sha256 $sha256 --actor $surveyor --expected $revision --offline
.\Run-Geo.ps1 review decide --case $caseId --observation-id $observationId --decision accept --actor $reviewer --evidence-id $observationId --reason 'Public signage and role verified' --expected $revision --offline
.\Run-Geo.ps1 survey apply --case $caseId --actor $owner --expected $revision --offline
```

Set `$revision` to the current revision before each change. Use the same observation schema for CSV and GeoJSON properties. GeoJSON supplies coordinates in Point geometry. GPX 1.1 supplies coordinates in standalone waypoints, UTC time and name in waypoint fields, and remaining attributes in `urn:1more:survey:1` extensions. Report the observed public name and explicit catalogue category code. Accuracy is optional and given in metres. Keep evidence references opaque and redacted. Structural decisions use repeatable `--case` arguments and selected-case evidence. `review rollback --revision ID --expected ID --actor OWNER --reason TEXT` restores an ancestor as a new revision with audit history. Applied changes and identity-linked field observations are saved separately from the original licensed inputs.
## Release and Places handoff

Use the [local release guide](docs/LOCAL_RELEASE.md) for portable kit checks, second-root transfer, rollback and current readiness gates. The [Places contract](docs/PLACES_CONTRACT.md) documents the offline `places handoff` and `places simulate` commands.
