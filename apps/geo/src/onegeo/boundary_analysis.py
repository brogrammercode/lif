"""Provenance checks and metric comparisons for registered boundaries."""

import re
from datetime import date, datetime, timezone

from shapely import segmentize
from shapely.ops import transform, unary_union

from boundary import geometry_report, parse_boundary, read_boundary
from boundary_policy import SourceBlocked, eligible_input
from grid import projected
from source_policy import authorize, https_url
from storage import InvalidData, read_csv, read_json, safe_id, verify_directory


PROVENANCE = ("source_id", "ulb_code", "ward_no", "source_revision", "source_url",
              "object_id", "original_crs", "released_on", "acquired_on")


def boundary_provenance(config, selected):
    rows = [row for row in read_csv(config / "boundary_provenance.csv", PROVENANCE)
            if all(row[key] == selected[key] for key in PROVENANCE[:4])]
    if len(rows) != 1:
        raise SourceBlocked("Boundary lacks unique official object and revision provenance.")
    row = rows[0]
    today = datetime.now(timezone.utc).date()
    https_url(row["source_url"])
    if (not re.fullmatch(r"[1-9][0-9]{0,11}", row["object_id"])
            or not re.fullmatch(r"EPSG:[1-9][0-9]{0,6}", row["original_crs"])
            or not date.fromisoformat(row["released_on"]) <= date.fromisoformat(row["acquired_on"]) <= today):
        raise InvalidData("Boundary provenance has invalid object, CRS or dates.")
    return row


def metric_report(geometry):
    crs, shape, _, _ = projected(geometry)
    return {"area_m2": round(shape.area, 3), "metric_crs": crs.to_string()}


def registered_geometry(root, config, ulb, ward, revision):
    target = root / "registry" / "boundaries" / safe_id(ulb) / safe_id(ward) / safe_id(revision)
    manifest = read_json(target / "manifest.json")
    registered = manifest.get("input", {})
    policy, selected = eligible_input(config, registered.get("source_id", ""), ulb, ward,
                                      registered.get("source_revision", ""))
    authorize(selected["source_id"], "geometry", "derive", config=config)
    provenance = boundary_provenance(config, selected)
    verify_directory(target, {"boundary.geojson": None, "source.json": None}, "registered-boundary")
    if (manifest.get("revision") != revision or manifest.get("input") != selected
            or manifest.get("policy") != policy or manifest.get("provenance") != provenance
            or manifest["files"]["source.json"]["sha256"] != selected["file_sha256"]):
        raise InvalidData("Boundary revision disagrees with current source evidence.")
    geometry = parse_boundary(read_boundary(target / "boundary.geojson"))
    if geometry_report(geometry) != manifest.get("geometry"):
        raise InvalidData("Boundary revision geometry has changed.")
    return geometry


def metric_difference(current, previous):
    _, first, forward, _ = projected(current)
    projected(previous)
    second = transform(forward.transform, segmentize(previous, 0.001))
    return {"same_geometry": geometry_report(current)["geometry_sha256"] == geometry_report(previous)["geometry_sha256"],
            "added_m2": round(first.difference(second).area, 3),
            "removed_m2": round(second.difference(first).area, 3),
            "intersection_m2": round(first.intersection(second).area, 3)}


def topology(primary, neighbours, coverage=None):
    _, primary_metric, forward, _ = projected(primary)
    result = []
    masks = [primary]
    for identity, adjacent in neighbours:
        projected(adjacent)
        masks.append(adjacent)
        neighbouring_metric = transform(forward.transform, segmentize(adjacent, 0.001))
        # Take the intersection before projection so asymmetric densification cannot hide a shared edge.
        edge = primary.boundary.intersection(adjacent.boundary)
        shared = transform(forward.transform, segmentize(edge, 0.001)).length
        overlap = primary.intersection(adjacent)
        overlap_area = transform(forward.transform, segmentize(overlap, 0.001)).area
        result.append({"ward": identity, "adjacent": shared > 0, "touches": primary.touches(adjacent),
                       "shared_border_m": round(shared, 3), "overlap_m2": round(overlap_area, 3),
                       "distance_m": round(primary_metric.distance(neighbouring_metric), 3)})
    gap = None
    if coverage is not None:
        projected(coverage)
        remainder = coverage.difference(unary_union(masks))
        gap = round(transform(forward.transform, segmentize(remainder, 0.001)).area, 3)
    return {"neighbours": result, "uncovered_m2": gap,
            "coverage_scope": "UNAVAILABLE" if coverage is None else "INPUT_COVERAGE_MASK"}
