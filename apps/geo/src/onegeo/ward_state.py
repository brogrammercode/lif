"""Immutable ward snapshots, HEAD, migration and portable copies."""

import hashlib
import json
from datetime import datetime, timezone

from state_schema import TABLES, fields_for, read_tables, timestamp, validate
from storage import (InvalidData, atomic_json, copy_sync, digest, local_path, manifest_file, read_csv, read_json,
                     safe_id, staged_directory, verify_directory, ward_lock, write_csv, write_json)

CHECKSUM_FIELDS = ("file", "sha256", "bytes")


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def ward_root(root, ulb, ward):
    return local_path(root / "state" / safe_id(ulb) / safe_id(ward))


def load_revision(path, *, eligible=False):
    manifest = read_json(path / "manifest.json")
    if not isinstance(manifest, dict) or manifest.get("kind") != "ward-state":
        raise InvalidData("Expected a ward-state manifest.")
    for field in ("ulb", "ward", "revision", "run_id"):
        if not isinstance(manifest.get(field), str):
            raise InvalidData(f"Ward state manifest lacks {field}.")
        safe_id(manifest[field])
    if path.name != manifest["revision"] and not path.name.startswith(".pending-"):
        raise InvalidData("Ward revision does not match its directory.")
    schemas = fields_for(manifest.get("csv_schema"))
    if not isinstance(manifest.get("files"), dict):
        raise InvalidData("Ward snapshot has no file manifest.")
    checksum_schema = {"checksums.csv": CHECKSUM_FIELDS} if "checksums.csv" in manifest["files"] else {}
    extras = set(manifest["files"]) - set(schemas) - set(checksum_schema)
    input_files = {name for name in extras if name.startswith("input-")}
    sidecars = extras - input_files
    for name in sidecars:
        if not name.endswith(".geojson"):
            raise InvalidData("Unexpected ward snapshot sidecar.")
        safe_id(name.removesuffix(".geojson"))
    verify_directory(path, {**schemas, **checksum_schema, **dict.fromkeys(extras)}, "ward-state")
    if checksum_schema and read_csv(path / "checksums.csv", CHECKSUM_FIELDS) != [
        {"file": name, "sha256": record["sha256"], "bytes": str(record["bytes"])}
        for name, record in sorted(manifest["files"].items()) if name != "checksums.csv"
    ]:
        raise InvalidData("Ward snapshot checksum list does not reconcile.")
    expected_inputs = {}
    for group, pin in manifest.get("pins", {}).items():
        if group not in {"registry", "sources", "inputs"}:
            continue
        for name, record in pin["files"].items():
            safe_id(name.rsplit(".", 1)[0])
            expected_inputs[f"input-{group}-{name}"] = record
    if input_files != set(expected_inputs) or any(digest(path / name) != record["sha256"]
                                                  for name, record in expected_inputs.items()):
        raise InvalidData("Ward snapshot is missing a pinned input dependency.")
    tables = read_tables(path, manifest["csv_schema"], manifest["ulb"], manifest["ward"], sidecars)
    if sidecars != {row["sidecar"] for row in tables["geometries.csv"]}:
        raise InvalidData("Ward snapshot sidecar references do not reconcile.")
    metadata = {key: manifest[key] for key in
                ("ulb", "ward", "run_id", "parent", "pins", "csv_schema", "synthetic")}
    geometries = {name: read_json(path / name) for name in sidecars}
    if fingerprint({"metadata": metadata, "tables": tables, "sidecars": geometries}) != manifest["revision"]:
        raise InvalidData("Ward state revision fingerprint does not reconcile.")
    if eligible and any(row["expires_at"] and timestamp(row["expires_at"]) <= datetime.now(timezone.utc)
                        for row in tables["evidence.csv"]):
        raise InvalidData("Snapshot source policy has expired. Regenerate from eligible inputs.")
    return manifest, tables


def revisions(folder):
    valid = {}
    for path in sorted((folder / "revisions").glob("*")):
        if path.name.startswith(".") or not path.is_dir():
            continue
        try:
            info, _ = load_revision(path)
            if (info["ulb"], info["ward"]) == (folder.parent.name, folder.name):
                valid[path.name] = info
        except (OSError, ValueError):
            continue
    return valid


def current(folder):
    head = folder / "HEAD.json"
    if not head.exists():
        return None
    try:
        value = read_json(head)
        revision = safe_id(value["revision"])
        path = folder / "revisions" / revision
        if digest(path / "manifest.json") != value["manifest_sha256"]:
            raise InvalidData("HEAD checksum mismatch.")
        info, _ = load_revision(path)
        if (info["ulb"], info["ward"]) != (folder.parent.name, folder.name):
            raise InvalidData("HEAD points to another ward.")
        return revision
    except (KeyError, TypeError, OSError, ValueError) as error:
        raise InvalidData(f"Unreadable ward HEAD. Inspect and explicitly select one of {list(revisions(folder))}.") from error


def select(folder, revision, *, eligible=True):
    revision = safe_id(revision)
    path = folder / "revisions" / revision
    info, _ = load_revision(path, eligible=eligible)
    if (info["ulb"], info["ward"]) != (folder.parent.name, folder.name):
        raise InvalidData("Selected revision belongs to another ward.")
    atomic_json(folder / "HEAD.json", {"revision": revision, "manifest_sha256": digest(path / "manifest.json")})


def commit(folder, run_id, tables, pins, *, synthetic, sidecars=None, schema=2, parent=None):
    sidecars = sidecars or {}
    ulb, ward = folder.parent.name, folder.name
    validate(tables, ulb, ward, sidecars)
    parent = current(folder) if parent is None else parent
    body = {"ulb": ulb, "ward": ward, "run_id": run_id, "parent": parent, "pins": pins,
            "csv_schema": schema, "synthetic": synthetic}
    revision = fingerprint({"metadata": body, "tables": tables, "sidecars": sidecars})
    path = folder / "revisions" / revision
    schemas = fields_for(schema)
    if not path.exists():
        with staged_directory(path) as stage:
            for name, fields in schemas.items():
                write_csv(stage / name, fields, [{key: row[key] for key in fields} for row in tables[name]])
            for name, geometry in sidecars.items():
                if not name.endswith(".geojson"):
                    raise InvalidData("Geometry sidecar must be GeoJSON.")
                safe_id(name.removesuffix(".geojson"))
                write_json(stage / name, geometry)
            dependencies = []
            for group, pin in pins.items():
                if group not in {"registry", "sources", "inputs"}:
                    continue
                workspace = folder.parents[2]
                source_root = workspace / ("sources" if group == "inputs" else group) / safe_id(pin["revision"])
                for name in pin["files"]:
                    safe_id(name.rsplit(".", 1)[0])
                    filename = f"input-{group}-{name}"
                    copy_sync(source_root / name, stage / filename)
                    dependencies.append(filename)
            files = {name: manifest_file(stage / name, csv_file=name in schemas)
                     for name in (*schemas, *sidecars, *dependencies)}
            write_csv(stage / "checksums.csv", CHECKSUM_FIELDS,
                      [{"file": name, "sha256": record["sha256"], "bytes": record["bytes"]}
                       for name, record in sorted(files.items())])
            files["checksums.csv"] = manifest_file(stage / "checksums.csv", csv_file=True)
            write_json(stage / "manifest.json", {
                "schema": 1, "kind": "ward-state", "revision": revision, **body,
                "files": files,
            })
            load_revision(stage, eligible=True)
    info, observed = load_revision(path, eligible=True)
    if observed != tables or any(info.get(key) != value for key, value in body.items()):
        raise InvalidData("Committed ward snapshot differs from its input.")
    select(folder, revision)
    return revision


def portable_copy(src, dst):
    info, _ = load_revision(src, eligible=True)
    if info.get("synthetic") is not True:
        raise InvalidData("Portable copies require recorded onward-transfer rights. Only synthetic foundation data is enabled.")
    origin = digest(src / "manifest.json")
    if not dst.exists():
        with staged_directory(dst) as stage:
            for name in (*info["files"], "manifest.json"):
                copy_sync(src / name, stage / name)
            load_revision(stage, eligible=True)
    load_revision(dst, eligible=True)
    if digest(dst / "manifest.json") != origin:
        raise InvalidData("Copied manifest differs from the originating snapshot.")
    return origin


def spreadsheet_view(root, src, table):
    info, tables = load_revision(src, eligible=True)
    name = f"{safe_id(table)}.csv"
    if name not in TABLES:
        raise InvalidData("Choose a canonical state table.")
    fields = TABLES[name]
    numeric = {"latitude", "longitude", "accuracy_m", "attempt", "sequence", "requests", "bytes", "result_count"}
    rows = [{key: ("'" + value if key not in numeric and (
        value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))
    ) else value) for key, value in row.items()} for row in tables[name]]
    target = local_path(root / "output" / "state_views" / info["revision"] / table)
    with ward_lock(target.parent / ".coordinator.lock", "spreadsheet"):
        if not target.exists():
            with staged_directory(target) as stage:
                write_csv(stage / name, fields, rows)
                write_json(stage / "manifest.json", {"schema": 1, "kind": "spreadsheet-view",
                    "source_manifest_sha256": digest(src / "manifest.json"),
                    "files": {name: manifest_file(stage / name, csv_file=True)}})
        info = verify_directory(target, {name: fields}, "spreadsheet-view")
        if info.get("source_manifest_sha256") != digest(src / "manifest.json") or read_csv(target / name, fields) != rows:
            raise InvalidData("Spreadsheet view differs from the pinned ward revision.")
    return str(target / name)


def spatial_lookup(src, bounds, limit):
    from shapely import Point, STRtree, box
    from shapely.geometry import shape

    west, south, east, north = bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90 and 1 <= limit <= 1000):
        raise InvalidData("Invalid WGS84 search box or spatial result limit.")
    info, tables = load_revision(src, eligible=True)
    observations = {row["observation_id"]: row["entity_id"] for row in tables["observations.csv"]}
    items = [({"id": row["coordinate_id"], "entity_id": observations[row["observation_id"]],
               "role": row["role"], "eligible": row["eligible"]},
              Point(float(row["longitude"]), float(row["latitude"])))
             for row in tables["coordinates.csv"]]
    for row in tables["geometries.csv"]:
        document = read_json(src / row["sidecar"])
        if not isinstance(document, dict) or document.get("type") not in {
            "Point", "MultiPoint", "LineString", "MultiLineString", "Polygon", "MultiPolygon"
        }:
            raise InvalidData("Sidecar must contain a WGS84 GeoJSON geometry.")
        geometry = shape(document)
        if geometry.is_empty or not geometry.is_valid or geometry.has_z:
            raise InvalidData("Invalid or non-planar geometry sidecar.")
        x0, y0, x1, y1 = geometry.bounds
        if not (-180 <= x0 <= x1 <= 180 and -90 <= y0 <= y1 <= 90):
            raise InvalidData("Geometry sidecar lies outside WGS84.")
        items.append(({"id": row["geometry_id"], "entity_id": row["entity_id"], "role": row["role"],
                       "eligible": row["eligible"]}, geometry))
    index = STRtree([geometry for _, geometry in items])
    matched = sorted((items[int(index_id)][0] for index_id in index.query(
        box(west, south, east, north), predicate="intersects")), key=lambda item: (item["entity_id"], item["id"]))
    return {"revision": info["revision"], "indexed_features": len(items), "matches": matched[:limit],
            "truncated": len(matched) > limit}


def restore(root, ulb, ward, name, checksum):
    folder = ward_root(root, ulb, ward)
    src = local_path(root / "incoming" / safe_id(name))
    with ward_lock(folder / ".coordinator.lock", "restore"):
        if digest(src / "manifest.json") != checksum:
            raise InvalidData("Incoming manifest does not match the expected originating checksum.")
        info, _ = load_revision(src, eligible=True)
        if (info["ulb"], info["ward"]) != (ulb, ward):
            raise InvalidData("Incoming bundle is for another ward.")
        head = current(folder)
        revision = info["revision"]
        if head == revision:
            return {"outcome": "ALREADY_IMPORTED", "revision": revision}
        if head is not None and head != info["parent"]:
            target = root / "quarantine" / f"conflict-{fingerprint([head, revision])}"
            if not target.exists():
                with staged_directory(target) as stage:
                    write_csv(stage / "conflict.csv", ("accepted_revision", "incoming_revision", "reason"),
                              [{"accepted_revision": head, "incoming_revision": revision, "reason": "DIVERGED_PARENT"}])
            return {"outcome": "CONFLICT", "report": str(target)}
        portable_copy(src, folder / "revisions" / revision)
        select(folder, revision)
        return {"outcome": "RESTORED", "revision": revision}
