# OneGeo terminal operations

Run these commands from `apps/geo`. The launcher supports `--workspace PATH`, `--config PATH`, `--offline`,
`--non-interactive`, `--no-color`, `--quiet`, `--verbose` and `--format json|jsonl|text`.
The configuration JSON supplies the default scope and profile for direct ward runs. Source rights and runtime
limits come from the checked-in registries. JSON is the default result format on stdout. Progress and error
guidance go to stderr. Non-TTY progress is plain append-only text. The terminal shows progress against the
known tasks, which can increase as the search frontier is refined.

## Plan, run and inspect

```powershell
.\Run-Geo.ps1 doctor --offline
.\Run-Geo.ps1 source list --offline
.\Run-Geo.ps1 jurisdiction list --offline
.\Run-Geo.ps1 ward list --ulb 249630 --offline
.\Run-Geo.ps1 boundary compare --ulb 249630 --ward 01 --revision $newBoundary --previous $oldBoundary --offline
.\Run-Geo.ps1 plan --workspace $workspace --offline --spatial-bundle $spatial --survey-bundle $survey
.\Run-Geo.ps1 run --workspace $workspace --non-interactive --offline --spatial-bundle $spatial --survey-bundle $survey
.\Run-Geo.ps1 status --workspace $workspace --run $runId --offline
.\Run-Geo.ps1 inspect --workspace $workspace --bundle $bundle --entity $entityId --offline
.\Run-Geo.ps1 lookup --workspace $workspace --bundle $bundle --query 'school' --limit 20 --offline
```

Use the `run_id` returned by the coordinator for status, resume and logs. The export also has its own revision
and export run ID. Use `refresh` with the original inputs to create a new run. Select a fresh scope only
after checking the source and boundary results. The optional `shell --offline` exposes the same grammar
through slash commands. `/use 249630 01` changes the shell scope and `/help` lists the available commands.
The shell keeps command input in the session and accepts no arbitrary system commands.

## Quality and audit

```powershell
.\Run-Geo.ps1 validate --workspace $workspace --run $runId --offline
.\Run-Geo.ps1 validate --workspace $workspace --bundle $bundle --offline
.\Run-Geo.ps1 export --workspace $workspace --offline --spatial-bundle $spatial --survey-bundle $survey
.\Run-Geo.ps1 diff --workspace $workspace --before $previousBundle --after $bundle --offline
.\Run-Geo.ps1 logs --workspace $workspace --run $runId --stage discovery --source $source --status RETRYABLE --since $utc --tail --limit 20 --format csv --offline
.\Run-Geo.ps1 review list --workspace $workspace --status PENDING --limit 25 --offset 0 --offline
```

`export` writes immutable revisions under `managed/output/<ULB>/<ward>/quality/revisions/`. The catalogue
uses the historical 31 columns. Aliases use a JSON string array inside one quoted CSV field. Actual coordinates
and survey anchors have distinct columns. The structured JSON uses null for missing coordinates. Open the
dedicated spreadsheet CSV when using spreadsheet software. Use the canonical CSV for machine consumption.
The checksum file covers payloads, and the manifest independently pins role, schema, byte count and hashes.
CSV manifest entries also include row counts. `LATEST_DIAGNOSTIC.json` selects the latest completed export
attempt. The eligible pointer advances for an official-scope export that passes the configured completion gate.

Run-level validation retains the quality outcome. Bundle validation checks integrity and can succeed for a
partial diagnostic bundle. `--resume-incomplete` allows bounded recovery within the saved plan's remaining
authority, time, disk and request budgets. A source block or missing approval appears in the quality report.
Changes to saved discovery or runtime pins can require a refresh. The comparison reports absent rows
without inferring retirement from missing coverage.

## Interrupt and resume

Press Ctrl+C once to stop scheduling and checkpoint. A second interrupt exits immediately. A watchdog bounds
the cleanup interval to eight seconds. Durable results are reused and any interrupted reservation is reconciled
by its ledger before another eligible attempt.

```powershell
.\Run-Geo.ps1 resume --workspace $workspace --run $runId --non-interactive --offline
.\Run-Geo.ps1 search resume --workspace $workspace --plan $searchPlan --non-interactive --offline
.\Run-Geo.ps1 batch --workspace $workspace --fixture --ulb 249630 --wards 01,02 --non-interactive --offline
```

The two-ward fixture command exercises the local scheduler interface and scoped locks. Supported live sources
use registered budgets. Additional live multi-ward acceptance is tracked under P18.

| Exit | Meaning and response |
|---|---|
| 0 | Requested operation met its gate. Inspect the scope and evidence before downstream use. |
| 2 | Correct command input, paths or schema. |
| 3 | Inspect the partial artifact, coverage gaps or competing process. |
| 4 | Check source permissions and availability. |
| 5 | Check local storage or runtime and its last durable checkpoint. |
| 130 | Resume the saved run or search plan. |

## Captured Windows runs

The Ward 01 reference replay on 29 December 2026 emitted these progress lines and used exit 3.

```text
job started | 0.8s
quality running | 0.9s
export partial_with_gaps | 2.0s | 36 canonical
```

Run ID `fa1d04f2afa27892a884c4b8a0c781553f3c38180923e648998a7d1fda2071e2` produced immutable export
`5737ef345d8a4b6f96b330af1b22a98ffcf72da0a37fcaf335f1ae44f715681b`. Bundle validation returned
`VERIFIED`. The 36 rows comprise 35 point references and one non-point geometry. Both readiness counts
are zero.

The isolated standard-profile fixture completed 52 search tasks, saved one corroborated synthetic entity,
and returned exit 0. `validate --run` returned `VERIFIED` and `COMPLETE`. Resuming the same run returned
the identical export revision, and diff returned an empty change list. The native Windows test sent a
console Ctrl+C event to an isolated process, observed exit 130 and a checkpoint, then resumed the same
75-task run and verified that only missing tasks were committed. [Windows console signal API](https://learn.microsoft.com/en-us/windows/console/generateconsolectrlevent)

[Runbook](../../../context/1MORE_Geospatial_Data_Engine_Implementation_Runbook.md#p--p14-terminal-ux-live-progress-safe-interruption-and-operations) ·
[Verification](../../../TEST_REPORT.md#geospatial-p13-and-p14)
