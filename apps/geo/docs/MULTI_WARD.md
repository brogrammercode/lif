# Multi-ward operations

The launcher runs selected wards on a local PC. Each PC keeps its own managed workspace. The batch reads pinned source snapshots and makes zero provider requests. The governed source commands prepare and verify inputs before batch admission.

## Scope and admission

```powershell
.\Run-Geo.ps1 ward list --ulb 249630 --offline
.\Run-Geo.ps1 batch --ulb 249630 --wards 01-03,07 --plan-only --offline
.\Run-Geo.ps1 batch --selection $selectionCsv --workspace $workspace --non-interactive --offline
.\Run-Geo.ps1 status --run $batchId --workspace $workspace --offline
.\Run-Geo.ps1 batch --resume-batch $batchId --workspace $workspace --non-interactive --offline
.\Run-Geo.ps1 batch --refresh-batch $batchId --selection $refreshedCsv --workspace $workspace --non-interactive --offline
```

The selection CSV header is `ulb,ward,spatial_bundle,survey_bundle,fixture_boundary,observations`. Keep ward IDs as text with the registry's original padding. Live inputs use the official spatial bundle and optional survey revision. Synthetic inputs use a fixture boundary and observation file pair. The explicit list or range form supports up to 100 scopes. Live jobs need a current, scoped row in `config/batch_assignments.csv`, including owner, profile, source permissions, effective boundary revision, priority and approval evidence. Two assignments for one scope fail admission. A live job with missing approvals receives a blocked row.

Batch-wide wall time and storage allocation use `--max-seconds` and `--max-storage-mib`. The planner holds capacity per member, and workers check available disk space before starting. A batch uses local ward locks and the existing search-profile limits. Live execution stays at one worker pending G8. Fixture workloads support `--workers 1` through `4`. Use a separate PowerShell process with `-NoProfile -NonInteractive` for unattended scheduling.

Successful member artifacts survive a partial failure. Resume retries interrupted, busy and recoverable failed members. Refresh takes a new explicit selection and compares each scope against its previous receipt. `refresh_changes.csv` records differences or preserves previous evidence when the source is unavailable. The batch summary has per-ward outcomes, paths and the worst exit code.

## Regional inputs and team kit

```powershell
.\Run-Geo.ps1 regional --file $approvedPbf --sha256 $pbfHash --offline
.\Run-Geo.ps1 team package --offline
.\Run-Geo.ps1 team verify --bundle $copiedKit --offline
.\Run-Geo.ps1 verify --bundle $wardBundle --offline
```

The approved OSM extract is stored once per source, field and SHA-256. The adapter rechecks current source permission and file identity before reuse. The team kit carries the launcher, code, locks, configuration, docs and tests. Copy the kit to a short local directory such as `C:\OneGeo` and supply a separate short `--workspace` path. The kit's hash checks remain valid after the copy is renamed. A short workspace avoids Windows legacy path limits in deeply nested job folders. Keep transferred ward artifacts separate and verify each one before downstream review.

## Pilot comparison and reconciliation

```powershell
.\Run-Geo.ps1 cohort --bundle $ward01 --bundle $commercial --bundle $residential --benchmark-bundle $ward01Benchmark --batch-bundle $batchBundle --workspace $workspace --offline
```

Supply the reference ward first. The cohort compares engine, rules, category coverage, observed aliases, survey localities, source gaps, capped tasks, measured worker time and output bytes. Its review samples keep calibration and holdout partitions distinct. Independent labels and survey effort require field evidence.

Cross-ward output joins by governed stable source identity. A unique current interior can select a surviving entity. Boundary overlaps, conflicting location or lifecycle, and near-same-name branches with different source IDs are held for review. The report preserves source-to-entity redirects and withholds records without a unique eligible owner.

## Current gate

The two real identities used for admission smoke checks are Ward 02, object 1562, and Ward 03, object 1563. Both returned a blocked member row. The run did not establish that either is the approved commercial or residential pilot. G7 remains inconclusive, the effective polygons and selected-team approvals are missing, and no independent sample has been adjudicated.

Ward 05 and Ward 32 are the provisional mixed-use and residential leads for owner review. Their admission check also returned two blocked rows. [P17 selection evidence](../../../context/1MORE_Geospatial_Data_Engine_Implementation_Runbook.md#s--p17-generalization-pilots-dense-commercial-and-residential-ward)

**G8 remains open.** The three-scope comparison and two-workspace kit roundtrip are synthetic or simulated evidence. Use the measured local wall and storage projection only for the captured fixture workflow. Live CPU, throughput and survey-effort estimates need the approved field pilot. [Verification](../../../TEST_REPORT.md#geospatial-p17-and-p18)
