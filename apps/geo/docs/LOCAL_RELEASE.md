# Local release and operational handoff

OneGeo runs from a local Windows x64 NTFS folder with `Run-Geo.ps1`. The portable kit holds the source, launcher, runtime and wheel locks, CSV contracts, policy, documentation, and tests. A short local path keeps room for immutable revision directories. Use a distinct managed root on each PC. The release uses CSV tables, GeoJSON geometry, and JSON manifests.

## Set up and check a local copy

From the producer's checkout run `.\Run-Geo.ps1 team package --offline --non-interactive`. Record the bundle revision and the SHA-256 of `kit.json`. Copy that directory into a short path on the receiving PC. Compare the copied `kit.json` checksum with the expected value before launching. Use one directory for the kit and another for data.

```powershell
.\Run-Geo.ps1 doctor --workspace C:\OneGeoData --non-interactive
.\Run-Geo.ps1 team verify --bundle . --offline --non-interactive
.\Run-Geo.ps1 doctor --workspace C:\OneGeoData --offline --non-interactive
.\Run-Geo.ps1 run --fixture --workspace C:\OneGeoData --offline --non-interactive
.\Run-Geo.ps1 export --run <run-id> --workspace C:\OneGeoData --offline --non-interactive
.\Run-Geo.ps1 verify --bundle <absolute-bundle> --workspace C:\OneGeoData --offline --non-interactive
```

The first online launch prepares the locked interpreter on systems that need it. A clean geometry command may fetch its locked wheels. In an offline workspace, use the verified runtime and geometry cache from an authorized local copy. Preserve the locks and verify file hashes. The fixture checks can run while production runtime acceptance is open.

## Resume, refresh and recover

- Keep the JSON run ID. Ctrl+C exits with 130. Use `resume --run <run-id> --offline` in the same root, then verify the resulting manifest. A second launcher on the same coordinator may report exit 3. Inspect the existing run with `status --run <run-id>`; preserve the lock and accepted output while work is active.
- Exit 2 identifies invalid inputs or tampering. Compare the expected checksums and rerun with a known source. Exit 4 records an authority or source decision. Read the gap ledger and source policy before retrying. Exit 5 calls for checking the runtime, disk space, access, and terminal diagnostics. Keep quarantined files with their receipts for review.
- Use `state backup --ulb 249630 --ward 01 --revision <revision> --offline` to get the eligible bundle and manifest checksum. Copy it to the second root's `incoming` folder with its revision directory name intact. Use `state restore --ulb 249630 --ward 01 --incoming <revision> --manifest-sha256 <hash> --offline` and inspect the selected head. Restore parent then child to rehearse a two-revision transfer. Use `state rollback --ulb 249630 --ward 01 --revision <parent> --offline`, verify the head, and restore the child to recover. Apply this to a fixture before handling real data and check onward-sharing rights before moving a real bundle.
- Check authority and permission expiry before each live run. Check for a new approved boundary or source revision monthly, and refresh for a newly published approved release or approved field evidence. Use explicit ward scope and pinned inputs. Compare the new export against the prior verified one. Keep the accepted revision until its successor passes verification. This is a proposed local operating cadence. A disposable Windows scheduled task completed and verified an offline two-row fixture with overlapping starts set to IgnoreNew. The test task was removed.
- Limit each Places upload review to 250 rows and one approved source profile. Keep previews, incoming packages and every batch on authorized local disks. The batch route uses bounded workers, time, storage and source limits. A 100-ward synthetic projection supports capacity planning. The real data rollout requires independent pilot acceptance.

See the [launcher guide](../README.md), [multi-ward guide](MULTI_WARD.md) and [Places contract](PLACES_CONTRACT.md).

## Pilot evidence and release inventory

| Scope | Evidence | Result |
|---|---|---|
| Ward 01 reference | [Quality export](../managed/output/p16_acceptance/249630/01/4b51d8d52b037c87c5d6e5674ce63b3be0999de7f4630cf8d519c9b18c7338eb/manifest.json) and [benchmark](../managed/output/p16_acceptance/249630/01/1f1a7f1825d4e53717d8b909bb78ed26c6d40d50a8f394e86d2ce246953babe3/manifest.json) | 141 reference tasks, 36 catalogue rows, and 68 historical dispositions. Official count-only queries intersected 14 named points and found 21 disjoint. Exact authoritative coverage, verified establishment points, import-ready and pickup-ready rows, and physical accuracy require further evidence. |
| Dense and residential additional pilots | [Three-scope fixture comparison](../managed/output/p17_acceptance/655f2358a94d59f37b53e873b79fd9f4378374e5abbf5369506b8410f7c6817a/manifest.json) and [Ward 05/32 admission](../managed/output/ward_batches/ward-batch-b24b2795fcd14a92a8a6ec50f0b6fcc3/b2e3eeb62677a06a046e78c6bfa13431df28e0877734a2beda437226d4b3f6c3/manifest.json) | The fixture comparison verified. Both proposed real wards stopped at admission before provider requests. Current reusable polygons, survey data and reviewed denominators remain unavailable. |
| Places | [Ward 01 preview](../managed/output/places_handoffs/1a365c083a062972117cc5be3b5194204ec839ed9a08f3b870886ea42e4cc85e/manifest.json) and [launcher replay evidence](../managed/output/p19_acceptance/launcher_checks.json) | Thirty-six live-reference rows withheld. Fifteen synthetic decisions and three parser-compatible sample rows verified. Actual app import candidates and app writes both total zero. |
| Release | [Local acceptance receipt](../managed/output/p20_acceptance/checks.json) and [preserved fixture manifests](../managed/output/p20_acceptance/fixture_evidence.json) | Read the kit revision, executed commands, exit codes, measured timings, full-suite result and two-root recovery receipts together. These receipts are generated on the local test PC. |

## Phase closure

| Phase | Verified scope and remaining work |
|---|---|
| P01 | Single local launcher, pinned interpreter, fixture run and resume. |
| P02 | Folder and CSV schemas, atomic state, recovery and scoped transfer. |
| P03 | Official city identity and ward enumeration verified. Effective reusable polygons are unavailable for the selected pilots. |
| P04 | Governed source transport and policy verified. Source-specific rights and expiry control live features. |
| P05 | Open-map reference evidence and official booth metadata verified. Official canonical feature reuse remains blocked. |
| P06 | Approved public browser tasks verified. Google extraction and reuse remain blocked. |
| P07 | Supplemental adapters and licensed reference intake verified. Other unapproved intake stays withheld. |
| P08 | Search planning, bounded recovery and reference task reconciliation verified. Authoritative coverage remains unknown. |
| P09 | Taxonomy, multilingual variants and local evidence mapping verified. |
| P10 | Identity resolution, observation lineage and coordinate recovery verified in fixtures and licensed reference data. |
| P11 | Spatial and pickup rules verified on fixtures. Live establishment and pickup verification remain open. |
| P12 | Survey workflow verified. Independent sampling and adjudication remain unmeasured. |
| P13 | Quality, CSV and immutable output contracts verified. Ward 01 remains partial. |
| P14 | Terminal, structured exit, native Ctrl+C and unattended recovery verified. |
| P15 | QA, fault tests and the app-local security runtime upgrade verified. |
| P16 | Real Ward 01 reference and historical triage verified. Authoritative comparison remains inconclusive. |
| P17 | Dense and residential synthetic comparison verified. Two real pilot scopes remain held at admission. |
| P18 | Team kit, local coordination and synthetic batch verified. Real collection remains blocked before admission. |
| P19 | Local compatibility preview verified against app parser and planner. Real import requires an official complete ward and an approved current app comparison. |
| P20 | Portable local acceptance and recovery evidence in the receipt. Production data readiness retains the gates below. |

## Acceptance gates

| Gate | Outcome | Evidence and remaining dependency |
|---|---|---|
| G0 | Recorded | Local-only storage and provider rules in the runbook. |
| G1 | Passed | Isolated native launcher and folder state. [Foundation checks](../../../TEST_REPORT.md#geospatial-g1-foundation--2026-12-28) |
| G2 | Unavailable for authoritative collection | Official ward identities and reference extents verified. Need dated authoritative polygon and durable reuse evidence. |
| G3 | Source-specific | Approved reference sources demonstrated. Canonical provider, Google and other restricted channels stay gated by rights. [Source register](SOURCE_REGISTER.md) |
| G4 | Passed for fixtures and reference | Search tasks and identity recovery reconcile. Canonical coverage remains unmeasured. |
| G5 | Passed for fixtures | Export, spatial and survey gates verified. Independent field performance and live eligible output remain pending. |
| G6 | Passed for the upgraded local release | CPython 3.14.11, Node 24.24.0 and OpenSSL 3.5.10 verified. [Reliability acceptance](ACCEPTANCE.md) |
| G7 | Inconclusive | Ward 01 reference quality and historical dispositions verified. Need authoritative geometry, admitted historical controls and independent field comparison. |
| G8 | Open | Need the two approved real wards, reusable polygons, actual batch execution and independent quality measurement. |
| G9 | Local preview passed | Synthetic fixture passed the actual parser and planner. Live import candidate acceptance requires authorized source, current city inventory and official Ward quality. |
| G10 | Local operational checks | The isolated Windows drill verifies package, launcher, export and recovery. Broad local rollout still depends on G7, G8 and live data acceptance. |

## Inputs for the live acceptance

- **Official ward geometry.** Request the current machine-readable polygons for Bhagalpur Nagar Nigam, ULB 249630, wards 01, 05 and 32. The issuing office needs to identify the effective date and revision or notification, CRS, and what local retention, spatial processing, derived CSV export and transfer between approved local PCs it permits. The Municipal Commissioner contact is published by the district. Ward 05 and Ward 32 remain provisional pilot selections. [District directory](https://bhagalpur.nic.in/telephone-directory/)
- **Independent field evidence.** Obtain approved ward assignments and separate operator and reviewer roles for the calibration and frozen holdout cases. The survey intake needs attributable same-role observations, observation times, device accuracy, and an independent decision. The historical benchmark also needs row-level source reuse approval before historical positives enter the denominator.
- **Places intake.** Obtain an explicitly approved local app city boundary and a current inventory CSV containing app-owned identifiers and versions. Follow the checksum, approval and expiry fields in the [Places contract](PLACES_CONTRACT.md). App snapshots stay in the approved local folder.

The public Bihar GIS portal still offers a signed-out official identity service. Its [layer download page](https://gis.bihar.gov.in/DEPTS/GisLogin.aspx) requires credentials. The [State GIS Portal](https://stategisportal.nic.in/stategisportal/Home/Map/10) describes its product as reference material, and the [NMCG ward map](https://nmcg.nic.in/action_plan/urmp/Bhagalpur_Draft_URMP_200726.pdf#page=25) is a draft illustration. The [latest boundary and batch checks](../managed/output/open_gates/boundary_admission.json) record the resulting scope decisions.
