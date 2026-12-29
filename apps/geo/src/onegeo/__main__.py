"""PowerShell launcher entry point."""

import argparse
import csv
import json
import platform
import shutil
import ssl
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))

import terminal
from fixture import create_run, execute, find_run, matching_runs, plan_fixture, status, verify_bundle
from boundary_policy import BoundaryConflict, SourceBlocked, eligible_input
from geometry_runtime import enable_geometry
from registry import source_rows, ward_rows
from run_ledger import pin_inputs
from storage import Busy, InvalidData, local_path, managed_root, read_json, safe_id, ward_lock
from taxonomy import classify, load_taxonomy


APP = Path(__file__).resolve().parents[2]
FIXTURE = APP / "tests" / "fixtures" / "observations.csv"
CONFIG = APP / "config"


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InvalidData(message)


def common(parser):
    parser.add_argument("--root", "--workspace", type=Path, default=argparse.SUPPRESS)
    parser.add_argument("--config", type=Path, default=argparse.SUPPRESS)
    for flag in ("offline", "no-color", "quiet", "verbose", "non-interactive"):
        parser.add_argument("--" + flag, action="store_true", default=argparse.SUPPRESS)


def cli(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    display_format = "json"
    filtered = []
    iterator = iter(argv)
    for item in iterator:
        if item == "--":
            filtered.extend([item, *iterator])
            break
        if item == "--format":
            value = next(iterator, "")
            if value in {"json", "jsonl", "text"} or value == "csv" and "logs" in argv:
                display_format = value
                continue
            filtered.extend([item, value])
        elif item.startswith("--format=") and (item.split("=", 1)[1] in {"json", "jsonl", "text"} or
                                                item == "--format=csv" and "logs" in argv):
            display_format = item.split("=", 1)[1]
        else:
            filtered.append(item)
    parent = Parser(add_help=False, allow_abbrev=False)
    common(parent)
    parser = Parser(prog="onegeo", parents=[parent], allow_abbrev=False,
                    epilog="Use --format json, jsonl or text for results. Logs additionally support --format csv.")
    parser.add_argument("--version", action="version", version="onegeo 0.1.0")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", parents=[parent])
    check = commands.add_parser("check", parents=[parent])
    check.add_argument("--live", action="store_true")
    for name in ("plan", "run", "refresh"):
        command = commands.add_parser(name, parents=[parent])
        command.add_argument("--ulb")
        command.add_argument("--ward")
        command.add_argument("--profile", choices=("fast", "standard", "exhaustive"))
        command.add_argument("--fixture", action="store_true")
        command.add_argument("--spatial-bundle", type=Path)
        command.add_argument("--survey-bundle", type=Path)
        command.add_argument("--search-plan")
        command.add_argument("--fixture-boundary", type=Path)
        command.add_argument("--observations", type=Path)
        command.add_argument("--category", action="append", default=[])
    state = commands.add_parser("state", parents=[parent])
    state.add_argument("action", choices=("inspect", "locate", "backup", "restore", "rollback", "migrate", "spreadsheet"))
    state.add_argument("--ulb", required=True)
    state.add_argument("--ward", required=True)
    state.add_argument("--revision")
    state.add_argument("--incoming")
    state.add_argument("--manifest-sha256")
    state.add_argument("--table", default="entities")
    state.add_argument("--bbox", type=float, nargs=4, metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    state.add_argument("--limit", type=int, default=100)
    batch = commands.add_parser("batch", parents=[parent])
    batch.add_argument("--ulb")
    batch.add_argument("--wards", help="Explicit ward IDs and ranges, such as 01-03,07")
    batch.add_argument("--resume-batch")
    batch.add_argument("--refresh-batch")
    batch.add_argument("--selection", type=Path)
    batch.add_argument("--plan-only", action="store_true")
    batch.add_argument("--workers", type=int)
    batch.add_argument("--max-seconds", type=int, default=3600)
    batch.add_argument("--max-storage-mib", type=int, default=16384)
    batch.add_argument("--profile", choices=("fast", "standard", "exhaustive"), default="exhaustive")
    batch.add_argument("--fixture", action="store_true")
    cohort = commands.add_parser("cohort", parents=[parent])
    cohort.add_argument("--bundle", action="append", type=Path, required=True)
    cohort.add_argument("--benchmark-bundle", action="append", type=Path, default=[])
    cohort.add_argument("--batch-bundle", type=Path)
    cohort.add_argument("--seed", default="ward-cohort-v1")
    team = commands.add_parser("team", parents=[parent])
    team.add_argument("action", choices=("package", "verify"))
    team.add_argument("--bundle", type=Path)
    regional = commands.add_parser("regional", parents=[parent])
    regional.add_argument("--file", required=True, type=Path)
    regional.add_argument("--sha256", required=True)
    for name in ("resume", "status", "inspect", "export", "validate"):
        command = commands.add_parser(name, parents=[parent])
        command.add_argument("--run", required=name in {"resume", "status"})
        if name in {"validate", "export"}:
            command.add_argument("--spatial-bundle", type=Path)
            command.add_argument("--survey-bundle", type=Path)
            command.add_argument("--search-plan")
            command.add_argument("--profile", choices=("fast", "standard", "exhaustive"), default="standard")
            command.add_argument("--resume-incomplete", action="store_true")
            command.add_argument("--bundle", type=Path)
        if name == "inspect":
            command.add_argument("--bundle", type=Path)
            command.add_argument("--entity")
            command.add_argument("--category")
            command.add_argument("--status", dest="filter_status")
            command.add_argument("--limit", type=int, default=50)
            command.add_argument("--offset", type=int, default=0)
    for name in ("diff", "benchmark"):
        diff = commands.add_parser(name, parents=[parent])
        diff.add_argument("--before", required=name == "diff", type=Path)
        diff.add_argument("--after", required=name == "diff", type=Path)
        if name == "benchmark":
            diff.add_argument("--run")
            for flag in ("bundle", "baseline", "baseline-review", "historical-boundary", "adjudications"):
                diff.add_argument("--" + flag, type=Path)
            for flag in ("baseline-sha256", "review-sha256", "boundary-sha256", "adjudications-sha256"):
                diff.add_argument("--" + flag)
            diff.add_argument("--seed", default="ward-pilot-v1")
            diff.add_argument("--sample-size", type=int, default=16)
    lookup = commands.add_parser("lookup", parents=[parent])
    lookup.add_argument("--bundle", type=Path, required=True)
    lookup.add_argument("--query", required=True)
    lookup.add_argument("--category")
    lookup.add_argument("--limit", type=int, default=25)
    lookup.add_argument("--offset", type=int, default=0)
    logs = commands.add_parser("logs", parents=[parent])
    logs.add_argument("--run", required=True)
    logs.add_argument("--stage", choices=sorted(terminal.ALLOWED_STAGES))
    logs.add_argument("--source")
    logs.add_argument("--status", dest="filter_status")
    logs.add_argument("--since")
    logs.add_argument("--limit", type=int, default=50)
    logs.add_argument("--offset", type=int, default=0)
    logs.add_argument("--tail", action="store_true")
    shell = commands.add_parser("shell", parents=[parent])
    shell.add_argument("--ulb", default="249630")
    shell.add_argument("--ward", default="01")
    verify = commands.add_parser("verify", parents=[parent])
    verify.add_argument("--bundle", type=Path, required=True)
    spatial = commands.add_parser("spatial", parents=[parent])
    spatial.add_argument("action", choices=("build", "inspect"))
    for flag in ("bundle", "identity-bundle", "graph", "references", "candidate-bundle", "fixture-boundary"):
        spatial.add_argument(f"--{flag}", type=Path)
    spatial.add_argument("--boundary-revision")
    spatial.add_argument("--neighbour", action="append", default=[])
    spatial.add_argument("--road-id", default="")
    spatial.add_argument("--band-m", type=int, default=15)
    for name, actions in (("survey", ("plan", "assign", "priority", "export", "import", "apply", "sample")),
                          ("review", ("list", "inspect", "decide", "reopen", "rollback"))):
        operation = commands.add_parser(name, parents=[parent])
        operation.add_argument("action", choices=actions)
        operation.add_argument("--ulb", default="249630")
        operation.add_argument("--ward", default="01")
        operation.add_argument("--fixture", action="store_true")
        operation.add_argument("--spatial-bundle", type=Path)
        operation.add_argument("--file", type=Path)
        operation.add_argument("--format", choices=("csv", "gpx", "geojson"))
        operation.add_argument("--dry-run", action="store_true")
        operation.add_argument("--case", action="append", default=[])
        operation.add_argument("--observation-id")
        operation.add_argument("--evidence-id")
        operation.add_argument("--expected")
        operation.add_argument("--revision")
        operation.add_argument("--actor")
        operation.add_argument("--assignee")
        operation.add_argument("--sha256")
        operation.add_argument("--reason")
        operation.add_argument("--priority", type=int)
        operation.add_argument("--decision", choices=("accept", "reject", "defer", "merge", "split", "retire"))
        operation.add_argument("--limit", type=int, default=100)
        operation.add_argument("--offset", type=int, default=0)
        operation.add_argument("--status", dest="filter_status")
    places = commands.add_parser("places", parents=[parent])
    places.add_argument("action", choices=("preview", "handoff", "simulate"))
    place_input = places.add_mutually_exclusive_group()
    place_input.add_argument("--fixture-bundle", type=Path)
    place_input.add_argument("--candidate-bundle", type=Path)
    place_input.add_argument("--ward-bundle", type=Path)
    place_input.add_argument("--simulation-csv", type=Path)
    places.add_argument("--reference-bundle", type=Path)
    places.add_argument("--simulation-sha256")
    places.add_argument("--ulb", default="249630")
    places.add_argument("--ward", default="01")
    places.add_argument("--city", type=Path)
    places.add_argument("--city-sha256")
    places.add_argument("--inventory", type=Path)
    places.add_argument("--mapping", type=Path)
    places.add_argument("--mapping-sha256")
    places.add_argument("--source")
    resolution = commands.add_parser("resolution", parents=[parent])
    resolution.add_argument("action", choices=("review", "build", "inspect", "merge", "split", "rollback", "history"))
    resolution.add_argument("--observations", type=Path)
    resolution.add_argument("--distance-m", type=float, default=50)
    resolution.add_argument("--bundle", type=Path, action="append")
    resolution.add_argument("--fixture", action="store_true")
    resolution.add_argument("--fixture-boundary", type=Path)
    resolution.add_argument("--boundary-revision")
    resolution.add_argument("--plan")
    resolution.add_argument("--ulb", default="249630")
    resolution.add_argument("--ward", default="01")
    resolution.add_argument("--entity")
    resolution.add_argument("--other")
    resolution.add_argument("--observation-id", action="append", default=[])
    resolution.add_argument("--revision")
    resolution.add_argument("--expected")
    resolution.add_argument("--actor")
    resolution.add_argument("--reason")
    candidates = commands.add_parser("candidates", parents=[parent])
    candidates.add_argument("action", choices=("collect", "import-overture", "verify", "reference"))
    candidates.add_argument("--ulb")
    candidates.add_argument("--ward")
    candidates.add_argument("--bundle", type=Path)
    candidates.add_argument("--extract", type=Path)
    candidates.add_argument("--publisher-md5")
    candidates.add_argument("--file", type=Path)
    candidates.add_argument("--sha256")
    boundary = commands.add_parser("boundary", parents=[parent])
    boundary.add_argument("action", choices=("inspect", "sync", "grid", "proximity", "compare", "topology", "references"))
    boundary.add_argument("--file", type=Path)
    boundary.add_argument("--point", type=float, nargs=2, metavar=("LON", "LAT"))
    boundary.add_argument("--source")
    boundary.add_argument("--ulb")
    boundary.add_argument("--ward")
    boundary.add_argument("--source-revision")
    boundary.add_argument("--revision")
    boundary.add_argument("--previous")
    boundary.add_argument("--neighbour", action="append", default=[], metavar="WARD=REVISION")
    boundary.add_argument("--document-url")
    boundary.add_argument("--effective-on")
    boundary.add_argument("--sha256")
    boundary.add_argument("--cell-m", type=int, default=250)
    boundary.add_argument("--max-cells", type=int, default=1000)
    boundary.add_argument("--tolerance-m", type=float, default=25)
    taxonomy = commands.add_parser("taxonomy", parents=[parent])
    taxonomy.add_argument("action", choices=("list", "classify", "review", "apply", "rollback", "variants", "coverage"))
    taxonomy.add_argument("--type", action="append")
    taxonomy.add_argument("--source")
    taxonomy.add_argument("--role")
    taxonomy.add_argument("--file", type=Path)
    taxonomy.add_argument("--bundle", type=Path)
    taxonomy.add_argument("--revision")
    taxonomy.add_argument("--expected")
    taxonomy.add_argument("--actor")
    taxonomy.add_argument("--reason")
    taxonomy.add_argument("--name")
    taxonomy.add_argument("--address", default="")
    taxonomy.add_argument("--locality", default="")
    taxonomy.add_argument("--lane", default="")
    taxonomy.add_argument("--plan")
    government = commands.add_parser("government", parents=[parent])
    government.add_argument("action", choices=("list", "probe"))
    government.add_argument("--layer")
    browser = commands.add_parser("browser", parents=[parent])
    browser.add_argument("action", choices=("list", "run"))
    browser.add_argument("--flow")
    discovery = commands.add_parser("discovery", parents=[parent])
    discovery.add_argument("action", choices=("run",))
    discovery.add_argument("--ulb", default="249630")
    discovery.add_argument("--ward", default="01")
    discovery.add_argument("--boundary-revision")
    discovery.add_argument("--layer", action="append", default=[])
    supplemental = commands.add_parser("supplemental", parents=[parent])
    supplemental.add_argument("action", choices=("list", "collect", "survey"))
    supplemental.add_argument("--ulb", default="249630")
    supplemental.add_argument("--ward", default="01")
    supplemental.add_argument("--ocr", choices=("eng", "hin", "eng+hin"))
    supplemental.add_argument("--file", type=Path)
    supplemental.add_argument("--format", choices=("csv", "gpx", "geojson"))
    supplemental.add_argument("--sha256")
    search = commands.add_parser("search", parents=[parent])
    search.add_argument("action", choices=("plan", "run", "resume", "status"))
    search.add_argument("--plan")
    search.add_argument("--ulb", default="249630")
    search.add_argument("--ward", default="01")
    search.add_argument("--profile", choices=("fast", "standard", "exhaustive"), default="standard")
    search.add_argument("--category", action="append")
    search.add_argument("--fixture-boundary", type=Path)
    search.add_argument("--boundary-revision")
    search.add_argument("--graph-revision")
    search.add_argument("--reference-envelope", action="store_true")
    search.add_argument("--margin-m", type=int, default=0)
    coverage = commands.add_parser("coverage")
    operations = coverage.add_subparsers(dest="action", required=True)
    coverage_plan = operations.add_parser("plan", parents=[parent])
    coverage_plan.add_argument("--fixture-boundary", required=True, type=Path)
    coverage_plan.add_argument("--category", required=True, action="append")
    coverage_plan.add_argument("--cell-m", type=int, default=250)
    coverage_plan.add_argument("--max-cells", type=int, default=1000)
    coverage_plan.add_argument("--budget", type=int, default=100)
    coverage_audit = operations.add_parser("audit", parents=[parent])
    coverage_audit.add_argument("--bundle", type=Path, required=True)
    coverage_audit.add_argument("--results", type=Path)
    for name, selectors in (
        ("source", ("--id",)), ("ward", ("--ulb",)), ("jurisdiction", ("--district",)),
    ):
        command = commands.add_parser(name, parents=[parent])
        actions = {"source": ("list", "probe", "expire"), "ward": ("list", "sync", "probe", "extent", "point"),
                   "jurisdiction": ("list",)}
        command.add_argument("action", choices=actions[name])
        for selector in selectors:
            command.add_argument(selector)
        if name == "source":
            command.add_argument("--field")
            command.add_argument("--key")
        if name == "ward":
            command.add_argument("--ward")
            command.add_argument("--point", nargs=2, type=float, metavar=("LON", "LAT"))
    defaults = argparse.Namespace(root=APP / "managed", config=CONFIG / "default.json", offline=False, no_color=False,
                                  quiet=False, verbose=False, non_interactive=False, display_format=display_format)
    globals_only = Parser(add_help=False, allow_abbrev=False)
    common(globals_only)
    prefix, _ = globals_only.parse_known_args(filtered)
    flags = {"--root", "--workspace", "--config", "--offline", "--no-color", "--quiet", "--verbose", "--non-interactive"}
    # Normalize the position of global options before subcommands, including nested subparsers.
    positionals = []
    scan = iter(filtered)
    for value in scan:
        flag = value.split("=", 1)[0]
        if value == "--":
            positionals.extend([value, *scan])
            break
        if flag in flags:
            if "=" not in value and flag in {"--root", "--workspace", "--config"}:
                next(scan, None)
        else:
            positionals.append(value)
    vars(defaults).update(vars(prefix))
    if defaults.quiet and defaults.verbose:
        raise InvalidData("Choose either quiet or verbose output.")
    return parser.parse_args(positionals or ["run"], namespace=defaults)


def progress(message):
    if terminal.active is not None:
        terminal.active.message(message)
    else:
        print(terminal.safe_display(message), file=sys.stderr, flush=True)


def fixture_batch(root, args):
    from local_batch import plan_batch, run_batch

    advanced = (not args.fixture and not args.resume_batch or args.selection or args.refresh_batch or args.plan_only
                or args.workers is not None or args.max_seconds != 3600 or args.max_storage_mib != 16384
                or args.wards and "-" in args.wards or (args.resume_batch or "").startswith("ward-batch-"))
    if advanced:
        from fleet import create, plan, run

        if args.resume_batch and (args.selection or args.ulb or args.wards or args.refresh_batch or args.plan_only
                                  or args.workers is not None or args.max_seconds != 3600 or args.max_storage_mib != 16384):
            raise InvalidData("Resume uses the saved batch scope and limits.")
        managed_root(root)
        enable_geometry(APP, args.offline or args.plan_only, progress)
        engine = engine_version()
        batch_id = args.resume_batch
        if not batch_id:
            args.workers = 1 if args.workers is None else args.workers
            contract = plan(root, CONFIG, args, engine)
            batch_id = create(root, contract)
            if args.plan_only:
                return 0, {"outcome": "BATCH_PLANNED", "batch_id": batch_id, "contract": contract,
                           "network_attempted": False}
        result = run(root, APP, batch_id, engine=engine)
        return result["exit_code"], result
    if args.resume_batch:
        result = run_batch(root, args.resume_batch, progress)
        return (0 if result["outcome"] == "FIXTURE_COMPLETE" else 3), result
    if not args.ulb or not args.wards:
        raise InvalidData("Batch requires --ulb and --wards or a saved --resume-batch.")
    ulb = safe_id(args.ulb)
    wards = [safe_id(ward.strip()) for ward in args.wards.split(",")]
    if len(wards) > 20 or len({ward.casefold() for ward in wards}) != len(wards):
        raise InvalidData("Select up to 20 distinct ward IDs.")
    if not args.fixture:
        return 4, {"outcome": "SOURCE_BLOCKED", "ulb": ulb, "wards": wards,
                   "reason": "Live collection is unavailable."}
    managed_root(root)
    batch_id = plan_batch(root, ulb, wards, args.profile, plan_fixture(FIXTURE))
    progress(f"Saved batch {batch_id}")
    result = run_batch(root, batch_id, progress)
    return (0 if result["outcome"] == "FIXTURE_COMPLETE" else 3), result


def run_command(args):
    root = local_path(args.root)
    args.root = root
    if terminal.active is not None:
        terminal.active.root = root
    from source_transport import ACTIVE, Transport

    context = ACTIVE.set(None if args.offline else Transport(root))
    try:
        return dispatch_command(args, root)
    finally:
        ACTIVE.reset(context)


def engine_version():
    from storage import digest
    from ward_state import fingerprint

    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=APP, capture_output=True, text=True, check=False)
        checkout = commit.stdout.strip() if commit.returncode == 0 else ""
    except FileNotFoundError:
        checkout = ""
    return {"version": "0.1.0", "checkout": checkout,
            "code": fingerprint({file.name: digest(file) for file in sorted(Path(__file__).parent.glob("*.py"))}),
            "runtime": platform.python_version(),
            "launcher_and_locks": {file.name: digest(file) for file in (APP / "Run-Geo.ps1", *sorted(APP.glob("*.lock.json")))},
            "config": fingerprint({file.name: digest(file) for file in sorted(CONFIG.iterdir()) if file.is_file()})}


def dispatch_command(args, root):
    if args.command == "cohort":
        enable_geometry(APP, args.offline, progress)
        from cohort import compare
        result = compare(managed_root(root), CONFIG, args.bundle, args.benchmark_bundle, args.batch_bundle, args.seed)
        return 3, result
    if args.command == "team":
        from distribution import package, verify_package
        if args.action == "verify":
            if not args.bundle:
                raise InvalidData("Team verification requires --bundle.")
            return 0, verify_package(args.bundle)
        if args.bundle:
            raise InvalidData("Team packaging writes to the selected local workspace.")
        return 0, package(managed_root(root), APP, engine_version())
    if args.command == "regional":
        from distribution import register_regional
        return 0, register_regional(managed_root(root), CONFIG, "osm_eastern_zone", "named_features",
                                    args.sha256, local_path(args.file))
    if args.command == "logs":
        return 0, terminal.history(root, args.run, stage=args.stage, source=args.source, status=args.filter_status,
                                   since=args.since, limit=args.limit, offset=args.offset, tail=args.tail)
    if args.command == "shell":
        from operator_shell import shell
        return shell(args, cli, run_command)
    integrated = args.command in {"run", "plan", "refresh"} and (args.spatial_bundle or args.fixture_boundary)
    known_run = getattr(args, "run", None)
    if known_run:
        safe_id(known_run)
        if known_run.startswith("ward-batch-") and args.command in {"status", "inspect"}:
            from fleet import run
            return 0, run(root, APP, known_run, status_only=True)
        if args.command in {"validate", "export"} and (args.spatial_bundle or args.bundle or args.survey_bundle
                                                        or args.search_plan or args.resume_incomplete):
            raise InvalidData("Choose a run or explicit quality inputs.")
        if args.command == "inspect" and args.bundle:
            raise InvalidData("Choose a run or export bundle.")
    quality_job = known_run and local_path(root / "work" / "quality_jobs" / known_run / "plan.json").is_file()
    if args.command == "benchmark" and (args.bundle or args.run):
        if bool(args.bundle) == bool(args.run) or args.before or args.after:
            raise InvalidData("Select one pilot run or quality export bundle.")
        enable_geometry(APP, args.offline, progress)
        from pilot_benchmark import run
        if args.run:
            from quality_jobs import process
            selected = process(root, CONFIG, "status", run_id=args.run)
            if not selected.get("result"):
                raise InvalidData("The pilot run has no committed export.")
            args.bundle = Path(selected["result"]["bundle"])
        result = run(managed_root(root), CONFIG, local_path(args.bundle), args)
        return 3, result
    if integrated or quality_job and args.command in {"resume", "inspect", "status", "export", "validate"}:
        enable_geometry(APP, args.offline or args.command == "plan", progress)
        from quality_jobs import plan_options, process
        engine = engine_version()
        spec = plan_options(root, CONFIG, args, engine) if integrated else None
        result = process(managed_root(root) if integrated else root, CONFIG, args.command,
                         spec=spec, run_id=known_run, engine=engine, progress=progress)
        return (3 if result["outcome"] == "PARTIAL_WITH_GAPS" and args.command not in {"inspect", "status"} else 0), result
    if args.command in {"run", "plan", "refresh"} and (args.observations or args.survey_bundle or args.search_plan or args.category):
        raise InvalidData("Additional workflow inputs require a spatial bundle or fixture boundary.")
    if args.command in {"benchmark", "diff", "lookup"} or args.command == "inspect" and not args.run:
        enable_geometry(APP, args.offline, progress)
        if args.command in {"benchmark", "diff"}:
            from ward_export import compare
            if args.before is None or args.after is None:
                raise InvalidData("Supply both comparison exports, or select a pilot run or bundle.")
            result = compare(local_path(args.before), local_path(args.after))
            if args.command == "benchmark":
                from collections import Counter
                result.update(outcome="LOCAL_COMPARISON", totals=dict(Counter(
                    value for row in result["changes"] for value in row["changes"])), physical_accuracy="UNMEASURED")
            return 0, result
        if not args.bundle:
            raise InvalidData("Inspect requires --run or --bundle.")
        from quality_jobs import inspect_export
        return 0, inspect_export(local_path(args.bundle), query=getattr(args, "query", ""),
                                 entity=getattr(args, "entity", None), category=args.category,
                                 status=getattr(args, "filter_status", None), limit=args.limit, offset=args.offset, config=CONFIG)
    if args.command in {"validate", "export"} and not args.run:
        enable_geometry(APP, args.offline, progress)
        from ward_export import publish, verify
        if args.bundle and args.command == "validate" and not args.spatial_bundle:
            manifest, _, _, summary = verify(local_path(args.bundle))
            return 0, {"outcome": "VERIFIED", "revision": manifest["revision"], "summary": summary}
        if not args.spatial_bundle or args.bundle:
            raise InvalidData("Use --spatial-bundle for quality operations or validate --bundle for integrity.")
        result = publish(managed_root(root), CONFIG, local_path(args.spatial_bundle),
                         local_path(args.survey_bundle) if args.survey_bundle else None, args.profile, args.search_plan,
                         write=args.command == "export", resume=args.resume_incomplete, offline=args.offline,
                         progress=progress, engine=engine_version())
        return (0 if result["outcome"] == "COMPLETE" else 3), result
    if args.command in {"spatial", "survey", "review"}:
        enable_geometry(APP, args.offline, progress)
        if args.command != "spatial":
            from survey_state import dispatch
            answer = dispatch(root, CONFIG, args)
            if args.command == "review" and args.action == "list":
                if not 1 <= args.limit <= 500 or not 0 <= args.offset <= 100_000:
                    raise InvalidData("Review requires a bounded page.")
                rows = [row for row in answer["cases"] if not args.filter_status or row["state"] == args.filter_status]
                answer.update(total=len(rows), offset=args.offset, cases=rows[args.offset:args.offset + args.limit])
            return 0, answer
        from spatial_state import evaluate, report, verify
        if args.action == "inspect":
            if args.bundle is None:
                raise InvalidData("Spatial inspect requires --bundle.")
            bundle = local_path(args.bundle)
            manifest, tables = verify(bundle, CONFIG, root)
            return 0, report(bundle, manifest["revision"], manifest["contract"],
                             tables["ward_assignments.csv"], tables["access_points.csv"], tables["non_point.csv"])
        if args.identity_bundle is None or (args.fixture_boundary and args.boundary_revision):
            raise InvalidData("Spatial build requires --identity-bundle and at most one boundary selector.")
        neighbours = {}
        for value in args.neighbour:
            code, sep, revision = value.partition("=")
            if not sep or not revision or code in neighbours:
                raise InvalidData("Specify each neighbour once as WARD=REVISION or WARD=FIXTURE_PATH.")
            neighbours[code] = str(local_path(Path(revision))) if args.fixture_boundary else revision
        options = {"fixture": bool(args.fixture_boundary), "boundary": str(local_path(args.fixture_boundary))
                   if args.fixture_boundary else args.boundary_revision or "", "neighbours": neighbours,
                   "band_m": args.band_m, "graph": str(local_path(args.graph)) if args.graph else "",
                   "references": str(local_path(args.references)) if args.references else "",
                   "candidates": str(local_path(args.candidate_bundle)) if args.candidate_bundle else "",
                   "road_id": args.road_id}
        return 0, evaluate(root, CONFIG, local_path(args.identity_bundle), options)
    if args.command == "supplemental":
        enable_geometry(APP, args.offline, progress)
        from supplemental import checked_bytes, pilot, registry, survey_rows
        from source_transport import ACTIVE

        if args.action == "list":
            return 0, {"sources": registry(CONFIG)}
        if args.action == "survey":
            if not all((args.file, args.sha256, args.format)):
                raise InvalidData("Survey review requires a local file, format and exact SHA-256.")
            rows, rejected = survey_rows(checked_bytes(args.file, args.sha256), args.format)
            return (3 if rejected else 0), {"outcome": "SURVEY_REVIEW", "source_sha256": args.sha256,
                                             "format": args.format, "accepted": len(rows), "rejected_rows": rejected,
                                             "import_ready": 0}
        result = pilot(root, CONFIG, args.ulb, args.ward, ocr=args.ocr, client=ACTIVE.get())
        return (0 if result["observations"] else 3), result
    if args.command == "search":
        # Search planning is network-free, including dependency preparation.
        enable_geometry(APP, True if args.action == "plan" else args.offline, progress)
        from search_plan import build_plan
        from search_run import execute as execute_search, status as search_status

        plan_id = args.plan
        if args.action == "status":
            if not plan_id:
                raise InvalidData("Search status requires --plan.")
            return 0, search_status(root, CONFIG, plan_id)
        if args.action == "resume" and not plan_id:
            raise InvalidData("Search resume requires --plan.")
        if args.action == "plan" and plan_id:
            raise InvalidData("Search planning requires a scope instead of an existing --plan.")
        if not plan_id:
            result = build_plan(root, CONFIG, args.ulb, args.ward, profile=args.profile, categories=args.category,
                                fixture_boundary=args.fixture_boundary, boundary_revision=args.boundary_revision,
                                reference=args.reference_envelope, graph_revision=args.graph_revision,
                                online=not args.offline, margin_m=args.margin_m)
            if args.action == "plan":
                return 0, result
            plan_id = result["plan_id"]
        terminal.bind(plan_id)
        result = execute_search(root, CONFIG, plan_id, offline=args.offline)
        if result["outcome"] == "FAILED":
            return (5 if result["counts"].get("FAILED") else 4), result
        return (0 if result["outcome"] == "COMPLETE" else 3), result
    if args.command in {"government", "browser", "discovery"}:
        from source_transport import ACTIVE

        client = ACTIVE.get()
        if args.command == "government":
            from government import layer_row, layer_rows, probe

            if args.action == "list":
                return 0, {"layers": layer_rows(CONFIG)}
            if not args.layer:
                raise InvalidData("A government probe requires --layer.")
            layer = layer_row(CONFIG, args.layer)
            if client is None:
                return 4, {"outcome": "OFFLINE", "layer": layer, "network_attempted": False}
            enable_geometry(APP, False, progress)
            return 0, probe(client, layer)
        if args.command == "browser":
            from browser_flows import flows, run_flow

            if args.action == "list":
                return 0, {"flows": list(flows(CONFIG).values())}
            if not args.flow:
                raise InvalidData("Browser run requires --flow.")
            selected = flows(CONFIG).get(args.flow)
            if client is not None and selected and selected["status"] == "ELIGIBLE":
                enable_geometry(APP, False, progress)
            result = run_flow(client, root, CONFIG, args.flow)
            return (0 if result["outcome"] in {"PUBLIC_REFERENCE_VERIFIED", "PUBLIC_DOWNLOAD_VERIFIED"} else 4), result
        if client is None:
            return 4, {"outcome": "OFFLINE", "network_attempted": False}
        from browser_flows import run_flow
        from geometry_runtime import enable_wheels

        google = run_flow(None, root, CONFIG, "google_collection")
        enable_geometry(APP, False, progress)
        enable_wheels(APP, "osmium", False, progress)
        from discovery import discover

        result = discover(root, CONFIG, client, args.ulb, args.ward,
                          boundary_revision=args.boundary_revision, layers=args.layer)
        result["optional_browser_source"] = google
        return 0, result
    if args.command == "doctor":
        nearest = next(path for path in (root, *root.parents) if path.is_dir())
        import ctypes

        filesystem = ctypes.create_unicode_buffer(261)
        ctypes.windll.kernel32.GetVolumeInformationW(
            nearest.anchor, None, 0, None, None, None, filesystem, len(filesystem))
        return 0, {"python": platform.python_version(), "interpreter": sys.executable,
                   "platform": platform.platform(), "architecture": platform.machine(),
                   "filesystem": filesystem.value or "UNKNOWN",
                   "root": str(root), "free_bytes": shutil.disk_usage(nearest).free,
                   "fixture": FIXTURE.is_file(), "live_ready": False, "openssl": ssl.OPENSSL_VERSION,
                   "bootstrap": "WORKSPACE_LOCAL" if (APP / ".runtime") in Path(sys.executable).parents else "INSTALLED",
                   "public_reference_check": "check --live", "field_verification": "NOT_MEASURED",
                   "browser": "CHECK_REGISTERED_FLOW"}
    if args.command == "check":
        if args.live and args.offline:
            raise InvalidData("Choose either live or offline verification.")
        enable_geometry(APP, args.offline, progress)
        result = subprocess.run(
            [sys.executable, "-I", "-m", "unittest", "discover", "-s", str(APP / "tests"), "-v"],
            stdout=sys.stderr, stderr=sys.stderr,
        )
        if result.returncode:
            return 3, {"outcome": "CHECK_FAILED", "fixture_suite": "FAILED"}
        evidence = {"outcome": "CHECK_PASSED", "fixture_suite": "PASSED", "live": "NOT_REQUESTED"}
        if args.live:
            from arcgis import probe, probe_ward
            from delimitation import form6_reference

            defaults = read_json(CONFIG / "default.json")
            form6 = form6_reference(CONFIG, defaults["ulb"], defaults["ward"])
            evidence.update({"live": "PUBLIC_REFERENCE_ONLY", "layer": probe(),
                             "ward": probe_ward(defaults["ulb"], defaults["ward"]),
                             "delimitation": {"source": form6["document_url"],
                                              "direction_count": len(form6["references"]),
                                              "response_sha256": form6["sha256"]}})
        return 0, evidence
    if args.command == "verify":
        args.bundle = local_path(args.bundle)
        manifest = read_json(args.bundle / "manifest.json")
        if isinstance(manifest, dict) and manifest.get("kind") == "ward-cohort":
            enable_geometry(APP, args.offline, progress)
            from cohort import verify_cohort
            return 0, {"outcome": "VERIFIED", "cohort": verify_cohort(args.bundle)}
        if isinstance(manifest, dict) and manifest.get("kind") == "ward-batch-export":
            enable_geometry(APP, args.offline, progress)
            from fleet import verify_summary
            return 0, {"outcome": "VERIFIED", "batch": verify_summary(args.bundle, root)}
        if isinstance(manifest, dict) and manifest.get("kind") == "pilot-benchmark":
            enable_geometry(APP, args.offline, progress)
            from pilot_benchmark import verify_benchmark
            verified, report = verify_benchmark(args.bundle)
            return 0, {"outcome": "VERIFIED", "revision": verified["revision"], "benchmark": report["outcome"]}
        if isinstance(manifest, dict) and manifest.get("kind") == "places-handoff":
            enable_geometry(APP, args.offline, progress)
            from places_handoff import verify_handoff
            verified, summary = verify_handoff(args.bundle)
            return 0, {"outcome": "VERIFIED", "revision": verified["revision"], "summary": summary}
        if isinstance(manifest, dict) and manifest.get("kind") == "ward-quality-export":
            enable_geometry(APP, args.offline, progress)
            from ward_export import verify
            verified, _, _, summary = verify(args.bundle)
            return 0, {"outcome": "VERIFIED", "revision": verified["revision"], "summary": summary}
        if isinstance(manifest, dict) and manifest.get("kind") in {"spatial-qa", "survey-revision", "survey-export"}:
            enable_geometry(APP, args.offline, progress)
            if manifest["kind"] == "spatial-qa":
                from spatial_state import verify
                verified, _ = verify(args.bundle, CONFIG, root)
            else:
                from survey_state import verify
                verified, _ = verify(args.bundle)
            return 0, {"outcome": "VERIFIED", "revision": verified["revision"], "kind": verified["kind"]}
        if isinstance(manifest, dict) and manifest.get("kind") == "identity-revision":
            enable_geometry(APP, args.offline, progress)
            from identity_state import read_revision, report

            loaded, tables = read_revision(local_path(args.bundle), CONFIG)
            return 0, {**report(local_path(args.bundle), loaded, tables), "outcome": "IDENTITY_REVISION_VERIFIED"}
        if isinstance(manifest, dict) and manifest.get("kind") == "supplemental-evidence":
            enable_geometry(APP, args.offline, progress)
            from supplemental import verify

            return 0, verify(args.bundle, CONFIG)
        if isinstance(manifest, dict) and manifest.get("kind") == "locality-graph":
            enable_geometry(APP, args.offline, progress)
            from locality_graph import verify_graph

            return 0, verify_graph(args.bundle, CONFIG)
        if isinstance(manifest, dict) and manifest.get("kind") == "ward-state":
            from ward_state import load_revision

            info, tables = load_revision(args.bundle, eligible=True)
            return 0, {"revision": info["revision"], "csv_schema": info["csv_schema"],
                       "rows": {name: len(rows) for name, rows in tables.items()}}
        return 0, verify_bundle(args.bundle)
    if args.command == "candidates":
        if args.action == "reference":
            if args.offline or not args.bundle:
                raise InvalidData("Online reference checking requires --bundle.")
            enable_geometry(APP, False, progress)
            from reference_checks import collect_references

            return collect_references(root, args.bundle)
        if args.action == "verify":
            if not args.bundle:
                raise InvalidData("Candidate verification requires --bundle.")
            manifest = read_json(args.bundle / "manifest.json")
            if isinstance(manifest, dict) and manifest.get("kind") == "overture-envelope-candidates":
                from overture_candidates import verify_overture

                manifest, rows = verify_overture(args.bundle)
            else:
                from candidate_schema import verify_candidates

                manifest, rows = verify_candidates(args.bundle)
            return 0, {"outcome": "CANDIDATES_VERIFIED", "rows": len(rows),
                       "scope": manifest["scope"]["scope"], "import_ready": 0,
                       "source_snapshot": manifest["source_snapshot"]}
        if not args.ulb or not args.ward:
            raise InvalidData("Candidate collection requires --ulb and --ward.")
        matches = [row for row in ward_rows(CONFIG) if (row["ulb_code"], row["ward_no"]) == (args.ulb, args.ward)]
        if args.offline or len(matches) != 1 or matches[0]["source_id"] != "bihar_ward_layer":
            raise SourceBlocked("Candidate scans require a registered online Ward extent.")
        enable_geometry(APP, False, progress)
        if args.action == "import-overture":
            if not args.file or not args.sha256:
                raise InvalidData("Overture import requires --file and --sha256.")
            from arcgis import ward_extent
            from overture_candidates import commit_overture

            scope = ward_extent(args.ulb, args.ward)
            return 0, commit_overture(root, args.file, args.sha256, scope, args.ulb, args.ward)
        from osm_candidates import collect, collect_extract
        if args.extract is not None or args.publisher_md5 is not None:
            if args.extract is None or args.publisher_md5 is None:
                raise InvalidData("Dated extract collection requires both --extract and --publisher-md5.")
            from geometry_runtime import enable_wheels

            enable_wheels(APP, "osmium", False, progress)
            return 0, collect_extract(root, args.ulb, args.ward, args.extract, args.publisher_md5)

        return 0, collect(root, args.ulb, args.ward)
    if args.command == "places":
        if args.action != "preview":
            if args.fixture_bundle or args.candidate_bundle or args.reference_bundle:
                raise InvalidData("Use the existing preview action for fixture and reference envelopes.")
            enable_geometry(APP, True, progress)
            from places_handoff import run_handoff
            return 0, run_handoff(root, CONFIG, args)
        from places_preview import envelope_preview, fixture_preview

        contract = APP / "docs" / "PLACES_CONTRACT.md"
        if not (args.fixture_bundle or args.candidate_bundle):
            raise InvalidData("Preview requires --fixture-bundle or --candidate-bundle.")
        if args.candidate_bundle:
            return 0, envelope_preview(root, args.candidate_bundle, contract, args.reference_bundle)
        if args.reference_bundle:
            raise InvalidData("Synthetic exports cannot use official point reference evidence.")
        return 0, fixture_preview(root, args.fixture_bundle, contract)
    if args.command == "resolution":
        enable_geometry(APP, args.offline, progress)
        if args.action == "review":
            if not args.observations:
                raise InvalidData("The legacy review requires --observations.")
            from resolution import proposals

            return 0, proposals(args.observations, args.distance_m)
        from identity_state import build, edit, folder, inspect, read_revision

        if args.action == "build":
            if args.fixture:
                if not args.observations or args.bundle or args.boundary_revision:
                    raise InvalidData("Fixture resolution requires --observations and optional --fixture-boundary.")
            elif not args.bundle or args.observations or args.fixture_boundary:
                raise InvalidData("Live resolution requires a verified licensed --bundle and optional --boundary-revision.")
            return 0, build(root, CONFIG, args.ulb, args.ward, source=args.observations or args.bundle,
                            synthetic=args.fixture, boundary=args.fixture_boundary or args.boundary_revision,
                            search_plan=args.plan)
        if args.action == "inspect":
            return 0, inspect(root, CONFIG, args.ulb, args.ward, synthetic=args.fixture, entity=args.entity)
        if args.action == "history":
            base = folder(root, args.ulb, args.ward, args.fixture)
            rows = []
            for target in sorted((base / "revisions").glob("*")):
                if len(target.name) != 64 or not target.is_dir():
                    continue
                manifest, _ = read_revision(target, CONFIG)
                trace = manifest["contract"]
                rows.append({"revision": manifest["revision"], "parent": trace["parent"],
                             "action": trace["action"], "actor": trace.get("actor"), "reason": trace.get("reason")})
            return 0, {"revisions": rows}
        if not all((args.expected, args.actor, args.reason, args.revision if args.action == "rollback" else args.entity)):
            raise InvalidData("Review changes require expected head, reviewer, reason and target.")
        return 0, edit(root, CONFIG, args.ulb, args.ward, synthetic=args.fixture, action=args.action,
                       expected=args.expected, actor=args.actor, reason=args.reason, entity=args.entity,
                       other=args.other, selected=args.observation_id, revision=args.revision)
    if args.command == "coverage":
        enable_geometry(APP, args.offline, progress)
        from coverage import audit_coverage, plan_coverage

        if args.action == "audit":
            report = audit_coverage(args.bundle, args.results)
            return (0 if report["frontier_complete"] else 3), report
        return 0, plan_coverage(root, args.fixture_boundary, CONFIG / "taxonomy.csv",
                                args.cell_m, args.max_cells, args.budget, args.category)
    if args.command == "taxonomy":
        from taxonomy_store import Rules, change, current, load, validated, revision

        taxonomy_path = CONFIG / "taxonomy.csv"
        active_revision, data = current(root, CONFIG)
        rules = Rules(data)
        if args.action == "classify":
            if not args.type:
                raise InvalidData("Taxonomy classification requires a source --type.")
            if args.source:
                return 0, {**rules.classify(args.source, args.type, args.role), "taxonomy_revision": active_revision}
            if len(args.type) != 1:
                raise InvalidData("Legacy alias classification accepts one --type.")
            return 0, classify(taxonomy_path, args.type[0])
        if args.action == "review":
            proposed = load(args.bundle) if args.bundle else validated(CONFIG)
            return 0, {"active_revision": active_revision, "reviewed_revision": revision(proposed), **proposed}
        if args.action in {"apply", "rollback"}:
            if not all((args.actor, args.reason, args.expected,
                        args.file if args.action == "apply" else args.revision)):
                raise InvalidData("Taxonomy changes need actor, reason, expected revision and proposed input.")
            return 0, change(root, CONFIG, actor=args.actor, reason=args.reason, expected=args.expected,
                             incoming=args.file if args.action == "apply" else None,
                             rollback=args.revision if args.action == "rollback" else None)
        if args.action == "variants":
            if not args.name:
                raise InvalidData("Variants require a source name.")
            from names import address_parts, normalize_name, variants

            address = address_parts(args.address, locality=args.locality, lane=args.lane)
            return 0, {"name": normalize_name(args.name), "address": address, "taxonomy_revision": active_revision,
                       "variants": variants(args.name, address, glossary=rules.glossary, key=active_revision)}
        if args.action == "coverage":
            if not args.bundle:
                raise InvalidData("Taxonomy coverage requires a verified source bundle.")
            enable_geometry(APP, args.offline, progress)
            from taxonomy_coverage import coverage

            return 0, coverage(root, CONFIG, local_path(args.bundle), rules, active_revision, args.plan)
        return 0, {"categories": load_taxonomy(taxonomy_path)[0], "catalog": data["categories"],
                   "taxonomy_revision": active_revision}
    if args.command == "boundary":
        if args.action == "references":
            from delimitation import FORM6_SOURCE, form6_reference, read_references

            if args.source == FORM6_SOURCE and not args.file and args.ulb and args.ward:
                if args.offline:
                    return 4, {"outcome": "SOURCE_BLOCKED", "network_attempted": False}
                enable_geometry(APP, False, progress)
                return 0, form6_reference(CONFIG, args.ulb, args.ward)
            if not all((args.file, args.source, args.document_url, args.effective_on, args.ulb,
                        args.ward, args.sha256)):
                raise InvalidData("Boundary references require a reviewed file, URL, source, scope, date and SHA-256.")
            return 0, read_references(CONFIG, args.file, source=args.source, document_url=args.document_url,
                                      effective_on=args.effective_on, ulb=args.ulb, ward=args.ward,
                                      expected_sha256=args.sha256)
        if args.action == "sync":
            if not all((args.source, args.ulb, args.ward)) or args.point is not None:
                raise InvalidData("Boundary sync requires source, ULB and ward.")
            if not args.source_revision:
                return 4, {"outcome": "BOUNDARY_UNAVAILABLE", "network_attempted": False,
                           "reason": "A documented effective and eligible source revision is required."}
            policy, selected = eligible_input(CONFIG, args.source, args.ulb, args.ward, args.source_revision)
            from source_policy import authorize

            for operation in ("acquire", "process", "retain"):
                authorize(args.source, "geometry", operation, config=CONFIG)
            if not args.file and (args.offline or args.source != "bihar_ward_layer"):
                raise SourceBlocked("Selected boundary revision requires an approved local file.")
            enable_geometry(APP, args.offline, progress)
            from boundary import commit_boundary
            from boundary_analysis import boundary_provenance

            provenance = boundary_provenance(CONFIG, selected)
            raw = None
            if not args.file:
                from arcgis import fetch_boundary

                raw = fetch_boundary(root, args.ulb, args.ward, provenance, selected["file_sha256"])
            return 0, commit_boundary(root, args.file, policy, selected, provenance=provenance, payload=raw)
        if args.action in {"compare", "topology"}:
            if not all((args.ulb, args.ward, args.revision)):
                raise InvalidData("Boundary comparison requires ULB, ward and registered revision.")
            enable_geometry(APP, args.offline, progress)
            from boundary_analysis import metric_difference, registered_geometry, topology

            current = registered_geometry(root, CONFIG, args.ulb, args.ward, args.revision)
            if args.action == "compare":
                if not args.previous:
                    raise InvalidData("Boundary compare requires a previous revision.")
                previous = registered_geometry(root, CONFIG, args.ulb, args.ward, args.previous)
                return 0, {"revision": args.revision, "previous": args.previous, **metric_difference(current, previous)}
            neighbours = {}
            for value in args.neighbour:
                ward, separator, revision = value.partition("=")
                if not separator or ward in neighbours or ward == args.ward:
                    raise InvalidData("Use distinct neighbouring WARD=REVISION pairs from the selected ULB.")
                neighbours[ward] = registered_geometry(root, CONFIG, args.ulb, ward, revision)
            if not neighbours:
                raise SourceBlocked("Selected ward has no eligible neighbouring revisions for comparison.")
            return 0, {"revision": args.revision, **topology(current, neighbours.items())}
        if args.file is None:
            raise InvalidData("Boundary action requires --file.")
        enable_geometry(APP, args.offline, progress)
        if args.action == "grid":
            from grid import make_grid

            return 0, make_grid(args.file, args.cell_m, args.max_cells)
        if args.action == "proximity":
            from grid import near_boundary

            if args.point is None:
                raise InvalidData("Boundary proximity requires a point.")
            return 0, near_boundary(args.file, args.point, args.tolerance_m)
        from boundary import inspect_boundary

        return 0, inspect_boundary(args.file, args.point)
    if args.command == "batch":
        return fixture_batch(root, args)
    if args.command == "source":
        from source_policy import capabilities

        rows = [row for identity, row in capabilities(CONFIG).items() if not args.id or identity == args.id]
        if args.action == "expire":
            from source_snapshots import expire

            if not args.id or not rows or not args.field or not args.key:
                raise InvalidData("Source expiry requires a registered --id and explicit --field and --key.")
            return 0, expire(root, CONFIG, args.id, args.field, args.key)
        if args.action == "probe":
            if not args.id or not rows:
                raise InvalidData("Select a registered --id to inspect source readiness.")
            if args.id in {"bihar_ward_layer", "bihar_sec_form6"} and not args.offline:
                enable_geometry(APP, False, progress)
                if args.id == "bihar_sec_form6":
                    from delimitation import form6_reference

                    result = form6_reference(CONFIG, "249630", "01")
                    return 0, {"source_id": args.id, "status": result["outcome"], "url": result["document_url"],
                               "direction_count": len(result["references"]), "response_sha256": result["sha256"]}
                from arcgis import probe

                result = probe()
                expected = read_json(CONFIG / "source_schemas.json")[args.id]
                changed = result["schema_sha256"] != expected
                return (4 if changed else 0), {**result, "health": "SCHEMA_CHANGED" if changed else "REFERENCE_OK",
                                                 "expected_schema_sha256": expected}
            return 4, {"outcome": "SOURCE_BLOCKED", "network_attempted": False, "sources": rows}
        return 0, {"sources": rows}
    if args.command in {"ward", "jurisdiction"}:
        rows = ward_rows(CONFIG)
        if args.command == "ward":
            if args.action == "sync":
                from jurisdiction import jurisdiction_rows, sync_wards

                if args.ward or not any(row["ulb_code"] == args.ulb for row in jurisdiction_rows(CONFIG)):
                    raise InvalidData("Ward sync requires a registered --ulb and enumerates its complete list.")
                if args.offline:
                    return 4, {"outcome": "SOURCE_BLOCKED", "network_attempted": False}
                enable_geometry(APP, False, progress)
                result = sync_wards(root, CONFIG, args.ulb)
                return (0 if result["outcome"] == "OFFICIAL_WARDS_OBSERVED" else 4), result
            selection = [row for row in rows if (not args.ulb or row["ulb_code"] == args.ulb)
                         and (not args.ward or row["ward_no"] == args.ward)]
            if args.action in {"probe", "extent", "point"}:
                if not args.ulb or not args.ward or len(selection) != 1 or selection[0]["source_id"] != "bihar_ward_layer":
                    raise InvalidData("Ward probe requires one registered --ulb/--ward pair.")
                if args.offline:
                    return 4, {"outcome": "SOURCE_BLOCKED", "network_attempted": False, "wards": selection}
                enable_geometry(APP, False, progress)
                from arcgis import point_reference, probe_ward, ward_extent

                if args.action == "point":
                    if args.point is None:
                        raise InvalidData("Ward point reference requires --point LON LAT.")
                    return 0, point_reference(args.ulb, args.ward, *args.point)
                return 0, (ward_extent if args.action == "extent" else probe_ward)(args.ulb, args.ward)
            from jurisdiction import saved_wards

            if args.ulb and (saved := saved_wards(root, CONFIG, args.ulb)) is not None:
                wards = saved["wards"]
                return 0, {**saved, "wards": [row for row in wards if not args.ward or row["WARD_NO"] == args.ward]}
            return 0, {"wards": selection, "scope": "PINNED_SEED"}
        from jurisdiction import jurisdiction_rows

        return 0, {"jurisdictions": [row for row in jurisdiction_rows(CONFIG)
                                      if not args.district or row["district"].casefold() == args.district.casefold()]}
    if args.command in {"resume", "status", "inspect", "export", "validate"}:
        run = find_run(root, args.run)
        if args.command in {"status", "inspect", "validate"}:
            result = status(root, run)
            if args.command == "inspect":
                if args.bundle or args.entity or args.category or not 1 <= args.limit <= 500 or not 0 <= args.offset <= 100_000:
                    raise InvalidData("Fixture run inspection supports task status and a bounded page.")
                page = [row for row in result.get("task_events", []) if not args.filter_status or row["state"] == args.filter_status]
                result.update(task_events=page[args.offset:args.offset + args.limit], event_total=len(page))
            return 0, result
        terminal.bind(run.name)
        result = execute(root, run, progress, export_only=args.command == "export")
        return (4 if result["outcome"] == "SOURCE_BLOCKED" else 0), result
    if args.command == "state":
        from ward_state import (commit, current, load_revision, portable_copy, restore,
                                revisions, select, spreadsheet_view, ward_root)

        folder = ward_root(root, args.ulb, args.ward)
        if args.action == "inspect":
            candidates = revisions(folder)
            try:
                head = current(folder)
            except InvalidData as error:
                return 3, {"head": None, "error": str(error), "revisions": list(candidates)}
            return 0, {"head": head, "revisions": list(candidates)}
        if args.action == "locate":
            from ward_state import spatial_lookup

            revision = args.revision or current(folder)
            if not revision or args.bbox is None:
                raise InvalidData("State locate requires a saved revision and --bbox WEST SOUTH EAST NORTH.")
            enable_geometry(APP, args.offline, progress)
            return 0, spatial_lookup(folder / "revisions" / safe_id(revision), args.bbox, args.limit)
        managed_root(root)
        if args.action == "restore":
            if not args.incoming or not args.manifest_sha256:
                raise InvalidData("Restore requires --incoming and --manifest-sha256.")
            result = restore(root, args.ulb, args.ward, args.incoming, args.manifest_sha256)
            return (3 if result["outcome"] == "CONFLICT" else 0), result
        with ward_lock(folder / ".coordinator.lock", args.action):
            revision = args.revision or current(folder)
            if not revision:
                raise InvalidData("Select a ward revision.")
            src = folder / "revisions" / safe_id(revision)
            if args.action == "rollback":
                if not args.revision:
                    raise InvalidData("Rollback requires an explicit --revision.")
                select(folder, revision)
                return 0, {"head": revision}
            if args.action == "backup":
                target = root / "backups" / revision
                checksum = portable_copy(src, target)
                return 0, {"bundle": str(target), "manifest_sha256": checksum}
            if args.action == "spreadsheet":
                return 0, {"view": spreadsheet_view(root, src, args.table)}
            info, tables = load_revision(src, eligible=True)
            if info["csv_schema"] == 2:
                return 0, {"head": revision, "outcome": "ALREADY_CURRENT_SCHEMA"}
            if current(folder) != revision:
                raise InvalidData("Only the active revision can be migrated.")
            sidecars = {name: read_json(src / name) for name in info["files"] if name.endswith(".geojson")}
            result = commit(folder, "migration-" + uuid4().hex, tables, info["pins"],
                            synthetic=info["synthetic"], sidecars=sidecars)
            return 0, {"head": result, "outcome": "MIGRATED", "previous": revision}

    defaults = read_json(local_path(args.config))
    ulb = safe_id(args.ulb or defaults["ulb"])
    ward = safe_id(args.ward or defaults["ward"])
    profile = args.profile or defaults["profile"]
    mode = "fixture" if args.fixture else defaults.get("mode", "live")
    if profile not in {"fast", "standard", "exhaustive"} or mode not in {"fixture", "live"}:
        raise InvalidData("Invalid configured mode or profile.")
    if mode == "live":
        candidates = [row for row in ward_rows(CONFIG)
                      if (row["ulb_code"], row["ward_no"]) == (ulb, ward)]
        if not candidates:
            return 4, {"outcome": "SOURCE_BLOCKED", "ulb": ulb, "ward": ward,
                       "reason": "The requested ward is absent from the local registry."}
        rows = []
    else:
        rows = plan_fixture(FIXTURE)
    if args.command == "plan":
        return 0, {"mode": mode, "ulb": ulb, "ward": ward, "profile": profile,
                   "eligible_to_dispatch": mode == "fixture",
                   "tasks": [row["task_id"] for row in rows]}
    managed_root(root)
    pins = pin_inputs(root, CONFIG, args.config)
    with ward_lock(root / "work" / ulb / ward / ".selection.lock", "select-run"):
        matches = [] if args.command == "refresh" else matching_runs(root, ulb, ward, profile, rows, pins, mode)
        if len(matches) > 1:
            return 3, {"outcome": "MULTIPLE_RESUMABLE_RUNS", "runs": [path.name for path in matches]}
        run = matches[0] if matches else create_run(root, ulb, ward, profile, rows, pins=pins, mode=mode)
    progress(f"{'Resuming' if matches else 'Started'} {run.name}")
    terminal.bind(run.name)
    result = execute(root, run, progress)
    return (4 if result["outcome"] == "SOURCE_BLOCKED" else 0), result


def main():
    mode = "json"
    terminal.install_signals()
    try:
        args = cli()
        mode = args.display_format
        if mode == "csv" and args.command != "logs":
            raise InvalidData("Terminal CSV format is available for logs.")
        terminal.active = terminal.Terminal(args)
        code, result = run_command(args)
    except KeyboardInterrupt:
        code, result = 130, {"outcome": "INTERRUPTED"}
        if terminal.active is not None and terminal.active.run_id:
            run_id = terminal.active.run_id
            terminal.progress("job", "INTERRUPTED")
            result["run_id"] = run_id
    except Busy as error:
        code, result = 3, {"outcome": "WORKSPACE_BUSY", "reason": terminal.safe_display(error)}
    except BoundaryConflict as error:
        code, result = 4, {"outcome": "BOUNDARY_CONFLICT", "reason": terminal.safe_display(error),
                           "competing_records": error.records}
    except SourceBlocked as error:
        code, result = 4, {"outcome": "SOURCE_BLOCKED", "reason": terminal.safe_display(error)}
    except (InvalidData, csv.Error, ValueError) as error:
        code, result = 2, {"outcome": "INVALID_INPUT", "reason": terminal.safe_display(error)}
    except (KeyError, TypeError):
        code, result = 2, {"outcome": "INVALID_INPUT", "reason": "The selected configuration or artifact has an invalid shape."}
    except OSError as error:
        code, result = 5, {"outcome": "ENGINE_FAILURE", "reason": terminal.safe_display(error)}
    if terminal.active is not None:
        terminal.active.finish_line()
    if code in terminal.ERRORS:
        kind, action = terminal.ERRORS[code]
        result = {**result, "error_code": kind, "next_action": action}
        if result.get("reason") or code == 130:
            progress(result.get("reason", action))
    terminal.emit(result, "json" if mode == "csv" and code else mode)
    return code


if __name__ == "__main__":
    sys.exit(main())
