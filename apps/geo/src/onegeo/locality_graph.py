"""Evidence-backed features and directed locality relations."""

import json
import re
import unicodedata
from collections import defaultdict
from datetime import date

from shapely.geometry import mapping, shape

from source_policy import authorize, https_url
from storage import (InvalidData, manifest_file, read_csv, read_json, safe_id, staged_directory,
                     verify_directory, ward_lock, write_csv, write_json)
from ward_state import fingerprint


FEATURES = ("feature_id", "kind", "name", "original_name", "official_code", "source_id", "record_id",
            "source_url", "declared_ward", "locality", "geometry_role", "ward_status", "observed_on",
            "effective_on", "valid_to", "attribution")
ALIASES = ("feature_id", "alias", "normalized", "source_id", "record_id")
RELATIONS = ("subject_id", "predicate", "object_id", "source_id", "record_id", "evidence",
             "effective_on", "valid_to")
LEADS = ("feature_id", "reason", "name", "locality", "source_id", "record_id", "source_url")
FILES = {"features.csv": FEATURES, "aliases.csv": ALIASES, "relations.csv": RELATIONS,
         "leads.csv": LEADS, "geometry.geojson": None}
KINDS = {"locality", "road", "lane", "junction", "bridge", "ghat", "river", "geographic_reference",
         "institution", "polling_station", "polling_area", "utility", "ward_development"}
PREDICATES = {"located_in", "along", "connects", "boundary_of", "polling_catchment_of", "catchment_association"}


def text_value(value):
    if not isinstance(value, str):
        raise InvalidData("Feature text must be a string.")
    value = " ".join(unicodedata.normalize("NFKC", value).split())
    if len(value) > 240 or value.startswith(("=", "+", "-", "@")):
        raise InvalidData("Feature text exceeds its sheet-safe bounds.")
    return value


def name_key(value):
    return " ".join("".join(character if unicodedata.category(character)[0] in "LMN" else " "
                            for character in text_value(value).casefold()).split())


def checked_shape(geometry):
    result = shape(geometry)
    if (result.geom_type not in {"Point", "LineString", "MultiLineString", "Polygon", "MultiPolygon"}
            or result.is_empty or not result.is_valid or result.has_z):
        raise InvalidData("Feature geometry is not a valid two-dimensional WGS84 point, line or area.")
    west, south, east, north = result.bounds
    if not (-180 <= west <= east <= 180 and -90 <= south <= north <= 90):
        raise InvalidData("Feature geometry exceeds WGS84 bounds.")
    return result


def relation(subject, predicate, obj, source, record, evidence, effective_on="", valid_to=""):
    if predicate not in PREDICATES or subject == obj:
        raise InvalidData("Invalid directed locality relationship.")
    return dict(zip(RELATIONS, (subject, predicate, obj, source, record, text_value(evidence), effective_on, valid_to)))


def feature_id(source, record):
    return "geo-" + fingerprint({"source_id": safe_id(source), "record_id": text_value(record)})[:24]


def assemble(records, *, ulb, ward, extent, boundary=None, explicit_relations=()):
    by_id, geometries, aliases, leads, edges = {}, {}, [], [], list(explicit_relations)
    localities = defaultdict(set)
    roads = defaultdict(set)
    street_refs = {}
    source_order = sorted(records, key=lambda row: (row["source_id"], row["record_id"]))
    for item in source_order:
        source, record = item["source_id"], text_value(item["record_id"])
        identity = feature_id(source, record)
        kind = item["kind"]
        name = text_value(item["name"])
        if identity in by_id or kind not in KINDS or not record or not name:
            raise InvalidData("Duplicate or incomplete locality feature identity.")
        https_url(item["source_url"])
        observed = date.fromisoformat(item["observed_on"])
        effective = date.fromisoformat(item["effective_on"]) if item.get("effective_on") else None
        expires = date.fromisoformat(item["valid_to"]) if item.get("valid_to") else None
        if (effective and effective > observed) or (effective and expires and expires < effective):
            raise InvalidData("Locality source has inconsistent reference dates.")
        declared = text_value(item.get("declared_ward", ""))
        if declared and not re.fullmatch(r"[0-9]{1,4}", declared):
            raise InvalidData("Source declared a malformed ward identifier.")
        status, role = "BOUNDARY_UNAVAILABLE", "ADDRESS_ONLY"
        geometry = item.get("geometry")
        if geometry is not None:
            geometry = checked_shape(geometry)
            geometries[identity] = geometry
            role = {"Point": "OBSERVED_POINT", "LineString": "OBSERVED_LINE", "MultiLineString": "OBSERVED_LINE",
                    "Polygon": "OBSERVED_AREA", "MultiPolygon": "OBSERVED_AREA"}[geometry.geom_type]
            if boundary is not None:
                if boundary.contains_properly(geometry):
                    status = "INSIDE"
                elif boundary.covers(geometry):
                    status = "ON_BOUNDARY" if geometry.geom_type == "Point" else "INSIDE_TOUCHES_BOUNDARY"
                elif boundary.intersects(geometry):
                    status = "CROSSES_BOUNDARY"
                else:
                    status = "OUTSIDE"
                if declared and ((int(declared) == int(ward) and status == "OUTSIDE")
                                 or (int(declared) != int(ward) and status == "INSIDE")):
                    status = "WARD_CONFLICT"
        else:
            status = "UNLOCATED"
        row = {key: text_value(item.get(key, "")) for key in FEATURES}
        row.update(feature_id=identity, name=name, original_name=text_value(item.get("original_name", item["name"])),
                   geometry_role=role, ward_status=status)
        by_id[identity] = row
        if geometry is None or status == "WARD_CONFLICT":
            leads.append(dict(zip(LEADS, (identity, status, name, row["locality"], source, record, row["source_url"]))))
        if item.get("street"):
            street_refs[identity] = text_value(item["street"])
        names = {name, *(text_value(value) for value in item.get("aliases", []))} - {""}
        for alternate in sorted(names):
            if alternate != name:
                aliases.append(dict(zip(ALIASES, (identity, alternate, name_key(alternate), source, record))))
            if kind == "locality":
                localities[name_key(alternate), declared].add(identity)
            if kind in {"road", "lane"}:
                roads[name_key(alternate), declared].add(identity)
    for identity, street in street_refs.items():
        row = by_id[identity]
        targets = roads.get((name_key(street), row["declared_ward"]), set()) - {identity}
        if len(targets) == 1:
            edges.append(relation(identity, "along", next(iter(targets)), row["source_id"], row["record_id"],
                                  "Source-declared street address", row["effective_on"], row["valid_to"]))
        else:
            reason = "STREET_AMBIGUOUS" if targets else "STREET_UNRESOLVED"
            leads.append(dict(zip(LEADS, (identity, reason, row["name"], street, row["source_id"],
                                         row["record_id"], row["source_url"]))))
    for row in by_id.values():
        if not row["locality"]:
            continue
        targets = localities.get((name_key(row["locality"]), row["declared_ward"]), set()) - {row["feature_id"]}
        if len(targets) == 1:
            edges.append(relation(row["feature_id"], "located_in", next(iter(targets)), row["source_id"],
                                  row["record_id"], "Source-declared locality", row["effective_on"], row["valid_to"]))
        else:
            reason = "LOCALITY_AMBIGUOUS" if targets else "LOCALITY_UNRESOLVED"
            leads.append(dict(zip(LEADS, (row["feature_id"], reason, row["name"], row["locality"], row["source_id"],
                                         row["record_id"], row["source_url"]))))
    for edge in edges:
        if (edge["subject_id"] not in by_id or edge["object_id"] not in by_id or edge["predicate"] not in PREDICATES
                or edge["source_id"] != by_id[edge["subject_id"]]["source_id"]):
            raise InvalidData("Locality relationship has broken source or feature lineage.")
    return {"ulb": ulb, "ward": ward, "extent": extent, "geometry": {"type": "FeatureCollection", "features": [
                {"type": "Feature", "id": key, "geometry": mapping(geometry)}
                for key, geometry in sorted(geometries.items())]},
            "tables": {"features.csv": list(by_id.values()), "aliases.csv": aliases,
                       "relations.csv": sorted(edges, key=lambda row: tuple(row.values())), "leads.csv": leads}}


def commit_graph(root, config, graph, evidence):
    for source, field in evidence["policies"]:
        for operation in ("process", "retain", "derive"):
            authorize(source, field, operation, config=config)
        authorize(source, field, "export", config=config, purpose="reference")
    identity = fingerprint({"graph": graph, "evidence": evidence})
    target = root / "output" / "locality_graph" / safe_id(graph["ulb"]) / safe_id(graph["ward"]) / identity
    evidence = json.loads(json.dumps(evidence))
    count = {name: len(rows) for name, rows in graph["tables"].items()}
    with ward_lock(target.parent / ".graph.lock"):
        if not target.exists():
            with staged_directory(target) as stage:
                for name, rows in graph["tables"].items():
                    write_csv(stage / name, FILES[name], rows)
                write_json(stage / "geometry.geojson", graph["geometry"])
                write_json(stage / "manifest.json", {"kind": "locality-graph", "schema": 1, "revision": identity,
                           "evidence": evidence, "counts": count,
                           "files": {name: manifest_file(stage / name, csv_file=fields is not None)
                                     for name, fields in FILES.items()}})
        manifest = verify_directory(target, FILES, "locality-graph")
        if manifest["revision"] != identity or manifest["evidence"] != evidence or manifest["counts"] != count:
            raise InvalidData("Locality graph disagrees with its recorded inputs.")
    return {"outcome": "LOCALITY_GRAPH_SAVED", "revision": identity, "bundle": str(target),
            "counts": count, "geometry_count": len(graph["geometry"]["features"]),
            "coverage": evidence["coverage"], "import_ready": 0}


def verify_graph(bundle, config):
    manifest = verify_directory(bundle, FILES, "locality-graph")
    evidence = manifest["evidence"]
    for source, field in evidence["policies"]:
        authorize(source, field, "process", config=config)
        authorize(source, field, "retain", config=config)
        authorize(source, field, "export", config=config, purpose="reference")
    tables = {name: read_csv(bundle / name, fields) for name, fields in FILES.items() if fields}
    geometry = read_json(bundle / "geometry.geojson")
    counts = {name: len(rows) for name, rows in tables.items()}
    graph = {"ulb": evidence["ulb"], "ward": evidence["ward"], "extent": evidence["scope"]["bbox"],
             "geometry": geometry, "tables": tables}
    if (manifest["counts"] != counts or fingerprint({"graph": graph, "evidence": evidence}) != manifest["revision"]):
        raise InvalidData("Locality bundle authority, geometry or table content has changed.")
    return {"outcome": "LOCALITY_GRAPH_VERIFIED", "revision": manifest["revision"], "counts": counts,
            "geometry_count": len(geometry["features"]), "import_ready": 0}
