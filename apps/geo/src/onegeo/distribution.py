"""Checksum-verified local team kit and reusable licensed regional snapshots."""

import re
from pathlib import Path

from source_policy import authorize
from storage import (InvalidData, copy_sync, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_json)
from ward_state import fingerprint


def package(root, app, engine):
    single = ("Run-Geo.ps1", "runtime.lock.json", "geometry.lock.json", "osmium.lock.json",
              "browser.lock.json", "pyproject.toml", "README.md")
    paths = [app / name for name in single]
    for folder, suffixes in (("src", {".py", ".js", ".mjs"}), ("config", {".csv", ".json", ".geojson"}),
                             ("docs", {".md"}), ("tests", {".py", ".ps1", ".geojson", ".csv"})):
        paths.extend(path for path in (app / folder).rglob("*") if path.is_file() and path.suffix in suffixes)
    contents = {path.relative_to(app).as_posix(): digest(path) for path in sorted(paths)}
    contract = {"engine": engine, "files": contents}
    revision = fingerprint(contract)
    target = root / "output" / "team_kits" / revision
    with ward_lock(target.parent / ".kits.lock"):
        if not target.exists():
            with staged_directory(target) as stage:
                for path in paths:
                    dest = stage / path.relative_to(app)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    copy_sync(path, dest)
                write_json(stage / "kit.json", {"kind": "onegeo-team-kit", "revision": revision, **contract})
        verify_package(target)
    return {"outcome": "TEAM_KIT_SAVED", "bundle": str(target), "revision": revision, "files": len(contents)}


def verify_package(path):
    path = local_path(path)
    saved = read_json(path / "kit.json")
    expected = {name for name in saved["files"]}
    actual = {item.relative_to(path).as_posix() for item in path.rglob("*")
              if local_path(item).is_file() and item != path / "kit.json" and ".runtime" not in item.relative_to(path).parts
              and "managed" not in item.relative_to(path).parts and "__pycache__" not in item.relative_to(path).parts}
    if (saved["kind"] != "onegeo-team-kit" or
            fingerprint({"engine": saved["engine"], "files": saved["files"]}) != saved["revision"] or actual != expected):
        raise InvalidData("Toolkit manifest differs from its inventory.")
    for name, checksum in saved["files"].items():
        if name.startswith("/") or ":" in name or chr(92) in name or ".." in name.split("/"):
            raise InvalidData("Unsafe toolkit path.")
        if digest(path / name) != checksum:
            raise InvalidData("Toolkit file differs from its locked bytes.")
    return {"outcome": "TEAM_KIT_VERIFIED", "revision": saved["revision"], "files": len(expected)}


def regional_path(root, config, source, field, checksum):
    for operation in ("process", "retain", "derive"):
        authorize(source, field, operation, config=config)
    if not re.fullmatch(r"[a-f0-9]{64}", checksum):
        raise InvalidData("A regional snapshot needs its exact SHA-256.")
    return local_path(root / "sources" / "regional_snapshots" / safe_id(source) / safe_id(field) / checksum)


def verify_regional(root, config, source, field, checksum):
    folder = regional_path(root, config, source, field, checksum)
    if not folder.is_dir():
        return None
    saved = verify_directory(folder, {"extract.osm.pbf": None}, "regional-snapshot")
    if (saved["source"], saved["field"], saved["files"]["extract.osm.pbf"]["sha256"]) != (source, field, checksum):
        raise InvalidData("Regional snapshot disagrees with its pinned source or digest.")
    return folder / "extract.osm.pbf"


def register_regional(root, config, source, field, checksum, path):
    authorize(source, field, "acquire", config=config)
    if (source, field) != ("osm_eastern_zone", "named_features") or path.suffix != ".pbf":
        raise InvalidData("Use the registered regional OSM geometry extract.")
    if not any(row["source_id"] == source and row["sha256"] == checksum
               for row in read_csv(config / "discovery_inputs.csv")):
        raise InvalidData("The snapshot digest must be in the approved discovery register.")
    folder = regional_path(root, config, source, field, checksum)
    if digest(path) != checksum:
        raise InvalidData("The regional snapshot does not match the supplied digest.")
    with ward_lock(folder.parent / ".cache.lock"):
        existing = verify_regional(root, config, source, field, checksum)
        if existing is None:
            with staged_directory(folder) as stage:
                copy_sync(path, stage / "extract.osm.pbf")
                evidence = manifest_file(stage / "extract.osm.pbf")
                if evidence["sha256"] != checksum:
                    raise InvalidData("The source changed during the regional cache copy.")
                write_json(stage / "manifest.json", {"schema": 1, "kind": "regional-snapshot", "source": source,
                    "field": field, "files": {"extract.osm.pbf": evidence}})
        payload = verify_regional(root, config, source, field, checksum)
        return {"outcome": "REGIONAL_SNAPSHOT_REUSED" if existing else "REGIONAL_SNAPSHOT_SAVED",
                "sha256": checksum, "bytes": payload.stat().st_size, "file": str(payload), "network_attempted": False}
