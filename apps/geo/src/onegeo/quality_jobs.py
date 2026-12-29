"""Run-level orchestration of immutable discovery, identity, spatial and output stages."""

from pathlib import Path
from uuid import uuid4

import terminal
from identity_state import build
from search_plan import build_plan
from search_run import execute
from spatial_state import evaluate, verify as verify_spatial
from storage import InvalidData, atomic_json, digest, local_path, read_json, safe_id, ward_lock
from survey_queue import CASE
from ward_export import publish, verify as verify_export
from ward_state import fingerprint


def plan_options(root, config, args, engine):
    bundle = str(local_path(args.spatial_bundle)) if args.spatial_bundle else ""
    boundary = str(local_path(args.fixture_boundary)) if args.fixture_boundary else ""
    observations = str(local_path(args.observations)) if args.observations else ""
    survey = str(local_path(args.survey_bundle)) if args.survey_bundle else ""
    if bool(bundle) == bool(boundary) or (boundary and (not observations or not args.fixture or survey or args.search_plan)):
        raise InvalidData("Use a spatial bundle or an isolated --fixture --fixture-boundary with --observations.")
    if bundle and (observations or args.category):
        raise InvalidData("Spatial-bundle workflows already have pinned identity observations and categories.")
    defaults = read_json(local_path(args.config))
    default_profile, search = "standard", args.search_plan or ""
    if bundle:
        from identity_state import read_revision
        from search_plan import load_plan
        pinned, _ = verify_spatial(Path(bundle), config, root)
        scope = pinned["contract"]
        for key in ("ulb", "ward"):
            requested = getattr(args, key)
            if requested and safe_id(requested) != scope[key]:
                raise InvalidData("Requested scope differs from the spatial revision.")
        identity, _ = read_revision(Path(scope["identity_bundle"]), config)
        search = search or identity["contract"].get("search_plan") or ""
        if search:
            plan, _ = load_plan(root / "work" / "search" / safe_id(search), config, check_current=False)
            default_profile = plan["contract"]["profile"]
        ulb, ward = scope["ulb"], scope["ward"]
    else:
        ulb, ward = safe_id(args.ulb or defaults["ulb"]), safe_id(args.ward or defaults["ward"])
    return {"ulb": ulb, "ward": ward, "profile": args.profile or default_profile, "engine": engine,
            "spatial": bundle, "survey": survey, "search": search, "fixture_boundary": boundary, "observations": observations,
            "categories": sorted(set(args.category)), "offline": args.offline,
            "pins": {kind: digest(Path(path) / "manifest.json" if kind in {"spatial", "survey"} else Path(path))
                     for kind, path in (("spatial", bundle), ("survey", survey), ("boundary", boundary), ("identity", observations)) if path},
            "refresh": uuid4().hex if args.command == "refresh" else ""}


def process(root, config, command, *, spec=None, run_id=None, engine=None, progress=None):
    parent = root / "work" / "quality_jobs"
    if spec is not None:
        run_id = fingerprint(spec)
        folder = parent / run_id
        with ward_lock(parent / ".plans.lock"):
            folder.mkdir(exist_ok=True)
            if not (folder / "plan.json").is_file():
                atomic_json(folder / "plan.json", spec)
    else:
        folder = parent / safe_id(run_id)
    stored = read_json(folder / "plan.json")
    if fingerprint(stored) != run_id or spec is not None and spec != stored:
        raise InvalidData("Quality job plan changed.")
    spec = stored
    if command == "plan":
        return {"outcome": "PLANNED", "run_id": run_id, "scope": [spec["ulb"], spec["ward"]],
                "stages": ["discovery", "identity", "spatial", "quality", "export"],
                "profile": spec["profile"], "network_attempted": False}
    state_path = folder / "state.json"
    if command in {"status", "inspect", "validate"}:
        state = read_json(state_path) if state_path.is_file() else {"outcome": "PLANNED"}
        if command == "validate":
            if not state.get("result"):
                return {"run_id": run_id, "outcome": "PARTIAL_WITH_GAPS", "reason": "The job has no committed quality export."}
            manifest, _, _, summary = verify_export(Path(state["result"]["bundle"]))
            if state["result"]["revision"] != manifest["revision"]:
                raise InvalidData("Job status points to a different quality export.")
            return {"run_id": run_id, "outcome": summary["completion"]["state"], "integrity": "VERIFIED",
                    "revision": manifest["revision"], "summary": summary}
        return {"run_id": run_id, **state, "profile": spec["profile"]}
    if engine != spec["engine"]:
        raise InvalidData("Job engine or configuration changed. Use refresh with the same inputs to create a new plan.")
    terminal.bind(run_id)
    with ward_lock(folder / ".job.lock", run_id):
        state = read_json(state_path) if state_path.is_file() else {}

        def save(stage, **values):
            state.update(stage=stage, **values)
            atomic_json(state_path, state)
            terminal.checkpoint()

        try:
            for kind, path in (("spatial", spec["spatial"]), ("survey", spec["survey"]),
                               ("boundary", spec["fixture_boundary"]), ("identity", spec["observations"])):
                if path and digest(Path(path) / "manifest.json" if kind in {"spatial", "survey"} else Path(path)) != spec["pins"][kind]:
                    raise InvalidData("An immutable input changed. Refresh the saved job.")
            search = spec["search"] or state.get("search_plan")
            if command == "export" and not (spec["spatial"] or state.get("spatial_bundle")):
                return {"run_id": run_id, "outcome": "PARTIAL_WITH_GAPS", "reason": "Resume discovery and spatial validation first."}
            if spec["spatial"]:
                path = Path(spec["spatial"])
                manifest, _ = verify_spatial(path, config, root)
                if any(spec[field] and spec[field] != manifest["contract"][field] for field in ("ulb", "ward")):
                    raise InvalidData("Requested scope differs from the saved spatial revision.")
            else:
                boundary = Path(spec["fixture_boundary"])
                if not search:
                    terminal.progress("discovery", "PLANNING")
                    search = build_plan(root, config, spec["ulb"], spec["ward"], profile=spec["profile"],
                                        categories=spec["categories"], fixture_boundary=boundary)["plan_id"]
                    save("discovery", search_plan=search)
                if not state.get("spatial_bundle"):
                    terminal.progress("discovery", "RUNNING")
                    execute(root, config, search, offline=True)
                    save("identity")
                    terminal.progress("identity", "RUNNING")
                    identity = build(root, config, spec["ulb"], spec["ward"], source=Path(spec["observations"]),
                                     synthetic=True, boundary=boundary)
                    terminal.progress("identity", "COMPLETE", observations=identity["observations"], canonical=identity["entities"])
                    save("spatial", identity_bundle=identity["bundle"])
                    spatial = evaluate(root, config, Path(identity["bundle"]), {
                        "fixture": True, "boundary": str(boundary), "neighbours": {}, "band_m": 15, "graph": "",
                        "references": "", "candidates": "", "road_id": ""})
                    save("quality", spatial_bundle=spatial["bundle"])
                path = Path(state["spatial_bundle"])
            terminal.progress("quality", "RUNNING")
            output = publish(root, config, path, Path(spec["survey"]) if spec["survey"] else None, spec["profile"],
                             search, write=True, resume=command != "export", offline=spec["offline"], progress=progress,
                             engine=engine)
            terminal.progress("export", output["outcome"], canonical=output["summary"]["master_rows"])
            save("export", outcome=output["outcome"], result=output)
            return {**output, "export_run_id": output["run_id"], "run_id": run_id}
        except KeyboardInterrupt:
            atomic_json(state_path, {**state, "outcome": "INTERRUPTED"})
            raise


def inspect_export(bundle, *, query="", entity=None, category=None, status=None, limit=50, offset=0, config=None):
    import json
    from boundary_policy import SourceBlocked
    from names import comparison_key
    from storage import read_csv
    from ward_export import permitted

    if not 1 <= limit <= 500 or not 0 <= offset <= 100_000 or len(query) > 120:
        raise InvalidData("Use a bounded inspection page and a query up to 120 characters.")
    if entity:
        safe_id(entity)
    key = comparison_key(query)
    if query and not key:
        raise InvalidData("Lookup requires a literal name or address fragment.")
    manifest, rows, details, summary = verify_export(bundle)
    if config and manifest["contract"]["scope"] != "FIXTURE":
        inputs = manifest["contract"]["inputs"]
        if (inputs["source_pins"]["policy"] != digest(config / "field_policies.csv")
                or any(not permitted(config, source, False) for source in inputs.get(
                    "observation_sources", sorted({row["source_id"] for row in rows})))):
            raise SourceBlocked("Output source permissions changed. Rebuild from currently eligible evidence.")
    auxiliary = {}
    if entity:
        path = bundle / f"ward_{manifest['contract']['ward']}_survey_queue.csv"
        auxiliary["survey_cases"] = [item for item in read_csv(path, CASE) if item["entity_id"] == entity]
        inputs = manifest["contract"]["inputs"]
        if config and inputs.get("identity_path"):
            from identity_state import read_revision
            identity, source = read_revision(local_path(Path(inputs["identity_path"])), config)
            if identity["revision"] != inputs["identity"]:
                raise InvalidData("Inspector identity evidence differs from the saved revision.")
            ids = {row["observation_id"] for row in source["members.csv"] if row["entity_id"] == entity}
            auxiliary["point_candidates"] = [{key: row[key] for key in ("observation_id", "role", "status", "selected")}
                                              for row in source["point_candidates.csv"] if row["entity_id"] == entity]
            auxiliary["identity_decisions"] = [
                {key: row[key] for key in ("left", "right", "rule", "result", "contradictions")}
                for row in source["decisions.csv"] if ids.intersection((row["left"], row["right"]))][:limit]
        if inputs.get("survey_path"):
            from survey_state import verify
            survey = local_path(Path(inputs["survey_path"]))
            if digest(survey / "manifest.json") != inputs["survey_manifest"]:
                raise InvalidData("Inspector survey evidence differs from the saved revision.")
            _, survey_tables = verify(survey)
            ids = {row["case_id"] for row in survey_tables["cases.csv"] if row["entity_id"] == entity}
            auxiliary["survey_decisions"] = [{key: row[key] for key in ("action", "recorded_at", "evidence_id", "after")}
                                              for row in survey_tables["events.csv"]
                                              if ids.intersection(row["case_ids"].split("|"))][:limit]
    selected = [{"catalogue": row, "evidence": detail} for row, detail in zip(rows, details, strict=True)
                if (not entity or row["poi_id"] == entity) and (not category or row["category"] == category)
                and (not status or status in {row["ward_status"], detail["identity_status"], detail["quantity_basis"]})
                and (not key or any(key in comparison_key(text) for text in
                                    (row["name"], row["name_hi"], row["address"], *json.loads(row["aliases"]))))]
    return {"outcome": "INSPECTED", "revision": manifest["revision"], "total": len(selected), "offset": offset,
            "summary": summary, "records": selected[offset:offset + limit], **auxiliary}
