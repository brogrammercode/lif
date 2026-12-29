"""Project governed WGS84 coordinates, classify wards and evaluate access roles."""

import math
import re
from dataclasses import dataclass

from pyproj import Transformer
from shapely import Point, get_parts, segmentize
from shapely.geometry import mapping
from shapely.ops import transform, unary_union
from shapely.prepared import prep

from grid import projected
from storage import InvalidData


def coordinate(x, y, crs, axes):
    """Use explicit X/Y for projected CRS and longitude/latitude for geographic CRS."""
    numeric = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?"
    if any(type(value) not in {int, float, str} or isinstance(value, str) and not re.fullmatch(numeric, value)
           for value in (x, y)):
        raise InvalidData("Coordinate pair is missing or malformed.")
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError, OverflowError) as error:
        raise InvalidData("Coordinate pair is missing or malformed.") from error
    if not math.isfinite(x) or not math.isfinite(y):
        raise InvalidData("Coordinate pair must be finite.")
    if crs in {"EPSG:4326", "OGC:CRS84"}:
        if axes != "LON_LAT":
            raise InvalidData("Geographic input requires explicit longitude/latitude axes.")
        lon, lat = x, y
    else:
        if axes != "EAST_NORTH" or not re.fullmatch(r"EPSG:(?:3857|32[67](?:0[1-9]|[1-5][0-9]|60))", crs):
            raise InvalidData("Unapproved coordinate CRS or projected axes.")
        if crs == "EPSG:3857":
            valid = max(abs(x), abs(y)) <= 20_037_509
        else:
            valid = 100_000 <= x <= 900_000 and 0 <= y <= 10_000_000
        if not valid:
            raise InvalidData("Coordinate pair is outside the supported projected range.")
        lon, lat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(x, y)
    if not (-180 <= lon <= 180 and -90 <= lat <= 90) or (lon, lat) == (0, 0):
        raise InvalidData("Normalized WGS84 location is out of range or a placeholder.")
    return lon, lat


@dataclass(frozen=True)
class Ward:
    code: str
    revision: str
    geometry: object


class Scope:
    def __init__(self, ward, boundary=None, neighbours=(), *, band_m=15, authority="REFERENCE_ONLY"):
        if type(band_m) is not int or not 10 <= band_m <= 25:
            raise InvalidData("Choose a border review band from 10 to 25 metres.")
        self.ward, self.boundary, self.neighbours = ward, boundary, list(neighbours)
        self.authority, self.band_m = authority, band_m
        if boundary:
            self.prepared = prep(boundary.geometry)
            crs, metric, self.forward, _ = projected(boundary.geometry)
            self.edge = metric.boundary
            self.metric_crs = crs.to_string()
            self.adjacent = [item for item in self.neighbours
                             if boundary.geometry.intersects(item.geometry)]
        else:
            self.adjacent = []
            self.metric_crs = ""

    def point(self, lon, lat, declared=""):
        if not self.boundary:
            return {"topology": "UNVERIFIED", "status": "BOUNDARY_UNAVAILABLE", "distance_m": None,
                    "distance_band": "", "owner": "", "neighbour": "", "neighbour_revision": "", "reason": "NO_POLYGON"}
        p = Point(lon, lat)
        inside = self.prepared.contains(p)
        edge = not inside and self.prepared.covers(p)
        topology = "INSIDE" if inside else "ON_BOUNDARY" if edge else "OUTSIDE"
        metric_xy = self.forward.transform(lon, lat)
        d = 0.0 if edge else self.edge.distance(Point(*metric_xy)) if all(map(math.isfinite, metric_xy)) else None
        distance_band = "NEAR_BORDER" if d is not None and d <= self.band_m else ""
        matches = [item for item in self.adjacent if item.geometry.covers(p)]
        owner = self.ward if inside and not matches else ""
        neighbour = ""
        neighbour_revision = ""
        status, reason = topology, topology
        if not inside and not edge and -90 <= lon <= 90 and -180 <= lat <= 180 and self.prepared.covers(Point(lat, lon)):
            status, reason = "AXIS_ORDER_SUSPECT", "SWAPPED_AXES_WOULD_HIT_TARGET"
        elif (inside and matches) or len(matches) > 1:
            status, reason = "BOUNDARY_CONFLICT", "MULTIPLE_POLYGONS_COVER_POINT"
        elif not inside and not edge and len(matches) == 1 and matches[0].geometry.contains(p):
            neighbour, neighbour_revision = matches[0].code, matches[0].revision
            owner = neighbour
            reason = "UNIQUE_INTERIOR_IN_PINNED_NEIGHBOUR"
        if status in {"INSIDE", "OUTSIDE"} and declared and (
                (owner and not same_ward(declared, owner)) or (not owner and same_ward(declared, self.ward))):
            status = "WARD_CONFLICT"
            reason = f"SOURCE_DECLARATION_MISMATCH:{reason}"
        return {"topology": topology, "status": status, "distance_m": round(d, 3) if d is not None else None,
                "distance_band": distance_band, "owner": owner, "neighbour": neighbour,
                "neighbour_revision": neighbour_revision, "reason": reason}

    def feature(self, shape):
        if not self.boundary:
            return "BOUNDARY_UNAVAILABLE", []
        if shape.geom_type in {"LineString", "MultiLineString"}:
            dimension = 1
        elif shape.geom_type in {"Polygon", "MultiPolygon"}:
            dimension = 2
        else:
            raise InvalidData("Non-point feature must be a named line or area.")
        clips = []
        for item in (self.boundary, *self.adjacent):
            clipped = item.geometry.intersection(shape)
            accepted = {"LineString", "MultiLineString"} if dimension == 1 else {"Polygon", "MultiPolygon"}
            clipped = unary_union([part for part in get_parts(clipped) if part.geom_type in accepted])
            if clipped.is_empty:
                continue
            metric = transform(self.forward.transform, segmentize(clipped, 0.001))
            measure = metric.length if dimension == 1 else metric.area
            if measure > 0:
                clips.append({"ward": item.code, "revision": item.revision, "geometry": mapping(clipped),
                              "measure_m": round(measure, 3), "unit": "M" if dimension == 1 else "M2"})
        if len(clips) > 1:
            return "BOUNDARY_SPANNING", clips
        if self.prepared.covers(shape):
            return ("BOUNDARY_TOUCHING_FEATURE" if self.boundary.geometry.boundary.intersects(shape)
                    else "COVERED_NON_POINT"), clips
        if any(clip["ward"] == self.ward for clip in clips):
            return "BOUNDARY_SPANNING", clips
        if self.prepared.intersects(shape):
            return "TOUCHES_ONLY", clips
        return "OUTSIDE", clips


def same_ward(left, right):
    return int(left) == int(right) if left.isascii() and right.isascii() and left.isdigit() and right.isdigit() else left == right


def snap_access(scope, longitude, latitude, level, roads, *, max_m=20):
    if not 1 <= max_m <= 30:
        raise InvalidData("Access snap distance must be between 1 and 30 metres.")
    if not scope.boundary or level == "" or not roads:
        return {"status": "ROAD_OR_LEVEL_UNVERIFIED"}
    projected_point = scope.forward.transform(longitude, latitude)
    if not all(map(math.isfinite, projected_point)):
        return {"status": "ROAD_OR_LEVEL_UNVERIFIED"}
    target = Point(*projected_point)
    candidates = []
    barriers = []
    for road in roads:
        line = transform(scope.forward.transform, segmentize(road["geometry"], 0.001))
        separation = line.distance(target)
        if separation > max_m:
            continue
        permitted = (road["access"], road["motor_vehicle"], road["barrier"], road["level"]) == (
            "PUBLIC", "YES", "CLEAR", level)
        if permitted:
            candidates.append((separation, road["id"], line, road["evidence"]))
        else:
            barriers.append(separation)
    candidates.sort(key=lambda entry: (entry[0], entry[1]))
    if not candidates:
        return {"status": "NO_ELIGIBLE_ROAD"}
    separation, identifier, line, evidence = candidates[0]
    if any(blocked <= separation + 3 for blocked in barriers) or (
            len(candidates) > 1 and candidates[1][0] - separation <= 3):
        return {"status": "ACCESS_ROUTE_AMBIGUOUS"}
    snapped = line.interpolate(line.project(target))
    inverse = Transformer.from_crs(scope.metric_crs, "EPSG:4326", always_xy=True)
    lon, lat = inverse.transform(snapped.x, snapped.y)
    return {"status": "ROAD_SNAP_CANDIDATE", "road_id": identifier, "road_evidence": evidence,
            "snap_distance_m": round(separation, 3), "snap_longitude": lon, "snap_latitude": lat}


def readiness(*, authority, location, row, point_eligible, policy, access_ok=False):
    gates = {
        "BOUNDARY_AUTHORITY": authority == "OFFICIAL",
        "TARGET_INTERIOR": location["status"] == "INSIDE" and not location["distance_band"],
        "COORDINATE_EVIDENCE": point_eligible,
        "IDENTITY": row["status"] == "IDENTITY_RESOLVED",
        "TAXONOMY": row["category"] != "UNKNOWN" and row.get("taxonomy_review", "MAPPED") == "MAPPED",
        "LIFECYCLE": row["lifecycle"] == "OPEN",
        "POLICY": policy,
    }
    failures = [gate for gate, passed in gates.items() if not passed]
    return {"catalogue_import_ready": not failures, "pickup_ready": not failures and access_ok,
            "reasons": failures + ([] if access_ok else ["ACCESS_UNVERIFIED"])}
