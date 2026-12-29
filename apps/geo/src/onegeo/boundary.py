"""Polygon inspection for local GeoJSON and ArcGIS WGS84 fixtures."""

import hashlib
import json
import math
import os

from shapely import MultiPolygon, Point, Polygon, normalize, to_geojson, to_wkb
from shapely.validation import explain_validity

from storage import (InvalidData, local_path, manifest_file, staged_directory,
                     verify_directory, ward_lock, write_json)


def position(value):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(item) not in (int, float) for item in value)):
        raise InvalidData("Expected a two-dimensional position.")
    longitude, latitude = value
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise InvalidData("Position is outside the WGS84 range.")
    return longitude, latitude


def checked(geometry):
    if geometry.is_empty or not geometry.is_valid or geometry.area <= 0:
        raise InvalidData(f"Invalid boundary geometry: {explain_validity(geometry)}")
    west, _, east, _ = geometry.bounds
    if east - west > 180:
        raise InvalidData("Antimeridian-spanning boundaries are unsupported.")
    return geometry


def ring(value):
    if not isinstance(value, list) or len(value) < 4:
        raise InvalidData("A polygon ring requires at least four positions.")
    coordinates = [position(item) for item in value]
    if coordinates[0] != coordinates[-1]:
        raise InvalidData("Polygon ring must be closed.")
    return coordinates


def polygon(value):
    if not isinstance(value, list) or not value:
        raise InvalidData("A polygon requires an exterior ring.")
    exterior, *holes = [ring(item) for item in value]
    return checked(Polygon(exterior, holes))


def geojson_geometry(document):
    if "crs" in document:
        raise InvalidData("Use RFC 7946 GeoJSON without a legacy CRS field.")
    kind = document.get("type")
    if kind == "FeatureCollection":
        features = document.get("features")
        if not isinstance(features, list) or len(features) != 1:
            raise InvalidData("A boundary file must contain exactly one selected feature.")
        feature = features[0]
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise InvalidData("Expected a GeoJSON Feature inside the collection.")
        return geojson_geometry(feature)
    if kind == "Feature":
        geometry = document.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") not in ("Polygon", "MultiPolygon"):
            raise InvalidData("Feature must contain a Polygon or MultiPolygon.")
        return geojson_geometry(geometry)
    coordinates = document.get("coordinates")
    if kind == "Polygon":
        return polygon(coordinates)
    if kind == "MultiPolygon" and isinstance(coordinates, list) and coordinates:
        return checked(MultiPolygon([polygon(item) for item in coordinates]))
    raise InvalidData("Expected an RFC 7946 Polygon or MultiPolygon.")


def esri_geometry(document):
    if "features" in document:
        features = document["features"]
        if not isinstance(features, list) or len(features) != 1 or not isinstance(features[0], dict):
            raise InvalidData("An ArcGIS response must contain exactly one selected feature.")
        geometry = features[0].get("geometry")
    else:
        geometry = document
    if not isinstance(geometry, dict):
        raise InvalidData("ArcGIS feature is missing geometry.")
    references = [value for value in (document.get("spatialReference"), geometry.get("spatialReference"))
                  if value is not None]
    if not references or any(not isinstance(value, dict)
                             or value.get("latestWkid", value.get("wkid")) != 4326
                             for value in references):
        raise InvalidData("ArcGIS geometry must declare WGS84 (WKID 4326).")
    raw = geometry.get("rings")
    if not isinstance(raw, list) or not raw or len(raw) > 128:
        raise InvalidData("Expected between 1 and 128 ArcGIS polygon rings.")
    rings = [ring(item) for item in raw]
    areas = [checked(Polygon(item)) for item in rings]
    parents = {}
    for index, area in enumerate(areas):
        containers = []
        for other_index, other in enumerate(areas):
            if other_index == index:
                continue
            if area.boundary.intersects(other.boundary):
                raise InvalidData("ArcGIS rings intersect or touch.")
            if other.contains(area):
                containers.append(other_index)
        parents[index] = min(containers, key=lambda i: areas[i].area) if containers else None

    def depth(index):
        level = 0
        while parents[index] is not None:
            index = parents[index]
            level += 1
        return level

    parts = [Polygon(exterior, [rings[child] for child, parent in parents.items() if parent == index])
             for index, exterior in enumerate(rings) if depth(index) % 2 == 0]
    return checked(parts[0] if len(parts) == 1 else MultiPolygon(parts))


def read_boundary(path):
    path = local_path(path)
    limit = 4 * 1024 * 1024
    with path.open("rb") as source:
        payload = source.read(limit + 1)
    if len(payload) > limit:
        raise InvalidData("Boundary file exceeds the 4 MiB inspection limit.")
    return payload


def parse_boundary(payload):
    document = json.loads(payload.decode("utf-8"))
    if not isinstance(document, dict):
        raise InvalidData("Boundary file must contain a JSON object.")
    if document.get("exceededTransferLimit") or "error" in document:
        raise InvalidData("ArcGIS returned an incomplete response or error.")
    return geojson_geometry(document) if "type" in document else esri_geometry(document)


def geometry_report(geometry):
    canonical = to_wkb(normalize(geometry), byte_order=1, output_dimension=2)
    return {"geometry_type": geometry.geom_type, "bbox": list(geometry.bounds),
            "geometry_sha256": hashlib.sha256(canonical).hexdigest(), "crs": "EPSG:4326"}


def inspect_boundary(path, coordinates=None):
    geometry = parse_boundary(read_boundary(path))
    result = {**geometry_report(geometry), "authority_status": "UNVERIFIED_LOCAL_INPUT"}
    if coordinates is not None:
        if any(not math.isfinite(item) for item in coordinates):
            raise InvalidData("Point coordinate must be finite.")
        point = Point(position(coordinates))
        if geometry.contains(point):
            result["point_status"] = "INSIDE"
        elif geometry.covers(point):
            result["point_status"] = "ON_BOUNDARY"
        else:
            result["point_status"] = "OUTSIDE"
    return result


def commit_boundary(root, path, policy, selected, *, provenance=None, payload=None):
    if payload is None:
        payload = read_boundary(path)
    if hashlib.sha256(payload).hexdigest() != selected["file_sha256"]:
        raise InvalidData("Boundary file differs from the registered source checksum.")
    geometry = parse_boundary(payload)
    report = geometry_report(geometry)
    evidence = {"policy": policy, "input": selected, "geometry": report}
    files = {"boundary.geojson": None}
    if provenance is not None:
        from boundary_analysis import metric_report

        evidence.update(provenance=provenance, metrics=metric_report(geometry), repair="NONE")
        files["source.json"] = None
    revision = hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()
    ward_root = root / "registry" / "boundaries" / selected["ulb_code"] / selected["ward_no"]
    target = local_path(ward_root / revision)
    with ward_lock(ward_root / ".coordinator.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_json(stage / "boundary.geojson", json.loads(to_geojson(normalize(geometry))))
                if provenance is not None:
                    with (stage / "source.json").open("xb") as stream:
                        stream.write(payload)
                        stream.flush()
                        os.fsync(stream.fileno())
                write_json(stage / "manifest.json", {
                    "schema": 1, "kind": "registered-boundary", "revision": revision, **evidence,
                    "files": {name: manifest_file(stage / name) for name in files},
                })
        manifest = verify_directory(target, files, "registered-boundary")
        if manifest.get("revision") != revision or any(manifest.get(key) != value for key, value in evidence.items()):
            raise InvalidData("Committed boundary manifest disagrees with registered evidence.")
        if geometry_report(parse_boundary(read_boundary(target / "boundary.geojson"))) != report:
            raise InvalidData("Committed geometry disagrees with its registered fingerprint.")
    return {**report, "outcome": "REGISTERED_LOCAL_BOUNDARY", "revision": revision, "bundle": str(target)}
