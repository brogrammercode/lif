"""Deterministic, network-free planning and input pinning for adaptive search."""

import json
from pathlib import Path
from collections import defaultdict, deque

from shapely import box
from shapely.geometry import mapping

from boundary import parse_boundary, read_boundary
from boundary_analysis import registered_geometry
from boundary_policy import SourceBlocked
from discovery import INPUTS
from locality_graph import name_key, verify_graph, FEATURES, ALIASES
from search_scope import SpatialScope, fixture_scope
from source_policy import authorize
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from taxonomy import load_taxonomy
from ward_state import fingerprint


APP = Path(__file__).resolve().parents[2]
TASK = ("task_id", "source_id", "mode", "field", "category", "cell_id", "square", "request",
        "query_kind", "variant", "language", "pass_no", "depth", "parent", "plan_status", "required", "cost")
SOURCE = ("source_id", "mode", "request_shape", "categories", "field", "required", "status")
POINTS = ("external_id", "name", "category", "longitude", "latitude")
FILES = {"seed.csv": TASK, "scope.geojson": None, "coverage.geojson": None}
CONFIG_PINS = ("search_profiles.json", "search_sources.csv", "source_capabilities.csv", "field_policies.csv",
               "taxonomy.csv", "wards.csv", "jurisdictions.csv", "boundary_inputs.csv", "boundary_policies.csv",
               "boundary_provenance.csv", "discovery_inputs.csv", "civic_documents.csv",
               "supplemental_sources.csv", "supplemental_documents.csv")
CODE_PINS = ("search_scope.py", "search_plan.py", "search_run.py", "run_ledger.py", "source_policy.py",
             "source_transport.py", "arcgis.py", "overture_candidates.py", "locality_graph.py",
             "supplemental.py", "boundary.py", "boundary_analysis.py", "grid.py", "storage.py")


def current_pins(config):
    return {"config": {name: digest(config / name) for name in CONFIG_PINS},
            "code": {name: digest(Path(__file__).parent / name) for name in CODE_PINS}}


def limits(config, profile):
    result = read_json(config / "search_profiles.json").get(profile)
    maximums = {"cell_m": 2000, "max_cells": 3000, "max_tasks": 3000, "max_attempts": 4, "requests": 500,
                "runtime_s": 900, "disk_mib": 512, "depth": 4, "variants": 12, "passes": 8}
    if (not isinstance(result, dict) or result.keys() != maximums.keys()
            or any(type(value) is not int or not 1 <= value <= maximums[key] for key, value in result.items())
            or result["cell_m"] < 50 or result["disk_mib"] < 8):
        raise InvalidData("Adaptive search profile is unknown or violates its hard limits.")
    return result


def source_rows(config):
    rows = read_csv(config / "search_sources.csv", SOURCE)
    modes = {"fixture": "FIXTURE", "partition": "LOCAL", "graph": "LOCAL", "reference": "LIVE_REFERENCE",
             "government": "UNAVAILABLE", "browser": "UNAVAILABLE"}
    if (len({row["source_id"] for row in rows}) != len(rows)
            or any(row["status"] != modes.get(row["mode"]) or row["required"] not in {"YES", "NO"}
                   or row["request_shape"] not in {"CIRCLE", "RECTANGLE", "PARTITION", "REFERENCE_CHECK"}
                   for row in rows)):
        raise InvalidData("Search source capability matrix is invalid.")
    return rows


def selected_inputs(root, config, ulb, ward, scope_kind, boundary, graph_revision):
    graph = {"graph": str(root / "output" / "locality_graph" / ulb / ward / safe_id(graph_revision))} if graph_revision else {}
    if scope_kind == "FIXTURE":
        fixture = local_path(boundary)
        return {"boundary": str(fixture), "fixture_points": str(APP / "tests" / "fixtures" / "search_points.csv"), **graph}
    rows = read_csv(config / "discovery_inputs.csv", INPUTS)
    registered = [row for row in rows if (row["ulb_code"], row["ward_no"]) == (ulb, ward)]
    if len(registered) != 1:
        raise SourceBlocked("No licensed snapshot is registered for this search scope.")
    row = registered[0]
    results = {"overture": str(root / "output" / "overture_candidates" / ulb / ward / safe_id(row["overture_revision"]))}
    return {**results, **graph}


def pin_files(inputs):
    files = {}
    for kind, value in inputs.items():
        path = local_path(value)
        if kind in {"overture", "graph"}:
            source = path / "manifest.json"
            files[kind] = digest(source) if source.is_file() else "ABSENT"
            continue
        files[kind] = digest(path)
    return files


def variants_from_graph(bundle, maximum):
    features = read_csv(bundle / "features.csv", FEATURES)
    names = defaultdict(set)
    for row in read_csv(bundle / "aliases.csv", ALIASES):
        names[row["feature_id"]].add(row["alias"])
    result, seen = [], set()
    for row in features:
        if row["kind"] not in {"road", "lane", "locality", "junction", "river", "geographic_reference"}:
            continue
        for name in sorted({row["name"], *names[row["feature_id"]]}, key=str.casefold):
            normalized = name_key(name)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            language = "hi" if any("\u0900" <= char <= "\u097f" for char in name) else "und"
            result.append({"value": name, "normalized": normalized, "language": language,
                           "origin": row["feature_id"]})
            if len(result) == maximum:
                return result
    return result


def task_record(seed, source, category, cell, square, request, *, kind="category", variant="", language="und",
                pass_no=1, depth=0, parent="", state="PLANNED"):
    identity = fingerprint({"seed": seed, "source": source["source_id"], "category": category, "cell": cell,
                            "kind": kind, "query": name_key(variant) if variant else "", "language": language})
    values = (identity, source["source_id"], source["mode"], source["field"], category, cell, json.dumps(square),
              json.dumps(request, sort_keys=True), kind, variant, language, pass_no, depth, parent, state,
              source["required"], 1 if source["mode"] == "fixture" else 6 if source["mode"] == "reference" else 0)
    return {key: str(value) for key, value in zip(TASK, values, strict=True)}


def interleave(groups):
    pending = deque(deque(items) for items in groups if items)
    while pending:
        group = pending.popleft()
        yield group.popleft()
        if group:
            pending.append(group)


def build_plan(root, config, ulb, ward, *, profile, categories, fixture_boundary=None,
               boundary_revision=None, reference=False, graph_revision=None, online=False, margin_m=0):
    safe_id(ulb)
    safe_id(ward)
    if sum(bool(value) for value in (fixture_boundary, boundary_revision, reference)) != 1:
        raise SourceBlocked("Choose a registered boundary revision, explicit reference scope or a fixture.")
    known = {item["category"] for item in load_taxonomy(config / "taxonomy.csv")[0]}
    selection = sorted(set(categories or ("EDUCATION", "HEALTHCARE", "RETAIL", "TRANSPORTATION")))
    if set(selection) - known:
        raise InvalidData("Search category is outside the local taxonomy.")
    settings = limits(config, profile)
    kind = "FIXTURE" if fixture_boundary else "REFERENCE_ENVELOPE" if reference else "OFFICIAL_POLYGON"
    inputs = selected_inputs(root, config, ulb, ward, kind, fixture_boundary, graph_revision)
    hashes = pin_files(inputs)
    expected = None
    if fixture_boundary:
        scope = fixture_scope(fixture_boundary, margin_m)
    elif reference:
        if hashes["overture"] == "ABSENT":
            raise SourceBlocked("No verified reference-envelope snapshot is present.")
        from supplemental import extract_rows

        manifest, _ = extract_rows(Path(inputs["overture"]), config)
        expected = manifest["scope"]
        idata = expected["attributes"]
        if (str(idata["ULB_CODE"]), idata["WARD_NO"]) != (ulb, ward):
            raise InvalidData("Reference snapshot is for another ward.")
        scope = SpatialScope.create(box(*expected["bbox"]), kind, hashes["overture"], margin_m)
    else:
        polygon = registered_geometry(root, config, ulb, ward, boundary_revision)
        scope = SpatialScope.create(polygon, kind, boundary_revision, margin_m)
    variants = []
    if graph_revision and hashes.get("graph") != "ABSENT":
        graph_bundle = Path(inputs["graph"])
        verify_graph(graph_bundle, config)
        variants = variants_from_graph(graph_bundle, settings["variants"])
    contract = {"ulb": ulb, "ward": ward, "profile": profile, "limits": settings, "categories": selection,
                "scope": scope.header(), "expected_reference": expected, "inputs": inputs, "sha256": hashes,
                "pinned_versions": current_pins(config), "offline": not online, "variants": variants}
    plan = fingerprint(contract)
    cells = scope.cells(settings["cell_m"], settings["max_cells"]) if kind != "REFERENCE_ENVELOPE" else []
    groups = []
    for source in source_rows(config):
        if (source["mode"] == "fixture") != (kind == "FIXTURE"):
            continue
        mode = source["mode"]
        applicable = set(selection) if source["categories"] == "*" else set(source["categories"].split("|")) & set(selection)
        state = "BLOCKED_SOURCE" if source["status"] == "UNAVAILABLE" else "PLANNED"
        if mode in {"partition", "graph"}:
            artifact = "overture" if mode == "partition" else "graph"
            if hashes.get(artifact, "ABSENT") == "ABSENT":
                state = "BLOCKED_SOURCE"
            else:
                try:
                    authorize(source["source_id"], source["field"], "process", config=config)
                except SourceBlocked:
                    state = "BLOCKED_POLICY"
        if mode == "reference":
            if not online or not expected:
                state = "NOT_APPLICABLE"
            applicable = {"*"}
        excluded = set(selection) - applicable if mode != "reference" else set()
        groups.append([task_record(plan, source, category, "scope", [], {"kind": "NONE"}, state="NOT_APPLICABLE")
                       for category in sorted(excluded)])
        for category in sorted(applicable):
            if mode in {"partition", "graph", "reference", "government", "browser"}:
                groups.append([task_record(plan, source, category, "scope", [], {"kind": source["request_shape"]},
                                           kind=mode, state=state)])
            elif mode == "fixture":
                groups.append([task_record(plan, source, category, cell, square,
                                           scope.request(square, source["request_shape"])) for cell, square in cells])
    tasks = list(interleave(groups))
    if len(tasks) > 12_000:
        raise InvalidData("Search task matrix exceeds its planning limit.")
    active = 0
    for row in tasks:
        if row["plan_status"] == "PLANNED":
            active += 1
            if active > settings["max_tasks"]:
                row["plan_status"] = "BUDGET_STOPPED"
    target = root / "work" / "search" / plan
    with ward_lock(target.parent / ".plan.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_csv(stage / "seed.csv", TASK, tasks)
                write_json(stage / "scope.geojson", mapping(scope.wgs84))
                write_json(stage / "coverage.geojson", {"type": "FeatureCollection", "features": [
                    {"type": "Feature", "id": cell, "geometry": scope.outline(scope.clipped(square)),
                     "properties": {"area_m2": round(scope.clipped(square).area, 6)}} for cell, square in cells]})
                write_json(stage / "manifest.json", {"kind": "adaptive-search-plan", "schema": 1, "plan_id": plan,
                           "contract": contract, "files": {name: manifest_file(stage / name, csv_file=fields is not None)
                                                           for name, fields in FILES.items()}})
        manifest, stored = load_plan(target, config, check_current=True)
        if manifest["contract"] != contract or stored != tasks:
            raise InvalidData("Search plan differs from the pinned deterministic frontier.")
    return {"outcome": "SEARCH_PLANNED", "plan_id": plan, "bundle": str(target), "scope": kind,
            "cells": len(cells), "seed_tasks": len(tasks), "dispatchable": min(active, settings["max_tasks"]),
            "upper_bounds": {"tasks": settings["max_tasks"], "requests": settings["requests"],
                             "runtime_s": settings["runtime_s"], "disk_bytes": settings["disk_mib"] * 1024 ** 2},
            "estimated_initial_requests": sum(int(row["cost"]) for row in tasks if row["plan_status"] == "PLANNED"),
            "network_attempted": False}


def load_plan(target, config, *, check_current):
    manifest = verify_directory(target, FILES, "adaptive-search-plan")
    contract = manifest["contract"]
    if fingerprint(contract) != manifest["plan_id"] or target.name != manifest["plan_id"]:
        raise InvalidData("Search plan identity does not match its pinned contract.")
    if check_current and (current_pins(config) != contract["pinned_versions"]
                          or pin_files(contract["inputs"]) != contract["sha256"]):
        raise SourceBlocked("Search plan inputs or permissions changed. Create a new plan.")
    return manifest, read_csv(target / "seed.csv", TASK)


def saved_scope(target, contract):
    polygon = parse_boundary(read_boundary(target / "scope.geojson"))
    original = contract["scope"]
    result = SpatialScope.create(polygon, original["authority"], original["revision"], original["margin_m"])
    if result.header() != original:
        raise InvalidData("Saved search geometry or metric projection changed.")
    return result
