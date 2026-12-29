"""Bounded public POI discovery inside an official reference envelope."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

from arcgis import ward_extent
from boundary import position
from boundary_policy import SourceBlocked
from candidate_schema import ATTRIBUTION, FIELDS, FILES, LICENCE_URL
from source_policy import authorize, capabilities
from storage import (InvalidData, local_path, manifest_file, read_csv, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json, digest)


ENDPOINT = "https://overpass.private.coffee/api/interpreter"
TAGS = {
    "amenity": {
        "school": "EDUCATION", "college": "EDUCATION", "library": "EDUCATION",
        "hospital": "HEALTHCARE", "clinic": "HEALTHCARE", "doctors": "HEALTHCARE",
        "pharmacy": "PHARMACY", "place_of_worship": "RELIGIOUS", "marketplace": "MARKET",
        "restaurant": "FOOD_BEVERAGE", "cafe": "FOOD_BEVERAGE", "fast_food": "FOOD_BEVERAGE",
        "bank": "BANKING", "atm": "BANKING", "post_office": "GOVERNMENT",
        "bus_station": "TRANSPORTATION", "community_centre": "SOCIAL_WELFARE",
    },
    "shop": {"convenience": "GROCERY", "supermarket": "GROCERY", "greengrocer": "GROCERY",
             "clothes": "RETAIL", "bakery": "FOOD_BEVERAGE", "hardware": "HOME_SERVICES"},
    "tourism": {"hotel": "HOSPITALITY", "guest_house": "HOSPITALITY", "museum": "HISTORICAL"},
    "highway": {"bus_stop": "TRANSPORTATION"},
    "leisure": {"park": "RECREATION", "playground": "RECREATION"},
}


def query_for(bbox):
    west, south = position(bbox[:2])
    east, north = position(bbox[2:])
    if not (0 < east - west <= 0.05 and 0 < north - south <= 0.05):
        raise InvalidData("Live candidate scope must fit one small positive-area ward envelope.")
    box = ",".join(f"{part:.9f}" for part in (south, west, north, east))
    selectors = "".join(
        f'nwr["{key}"~"^({"|".join(values)})$"]({box});' for key, values in TAGS.items()
    )
    return f"[out:json][timeout:15][maxsize:16777216];({selectors});out center 501;"


def fetch(bbox):
    from source_transport import ACTIVE, json_object

    client = ACTIVE.get()
    if client is None:
        raise SourceBlocked("Overpass requires governed signed-out transport.")
    body, _ = client.fetch("osm_overpass", "poi", "", {"data": query_for(bbox)}, purpose="canonical")
    return json_object(body)


def label(value):
    if not isinstance(value, str) or len(value) > 120:
        return ""
    value = " ".join(value.split())
    if value.startswith(("=", "+", "-", "@")):
        return ""
    return value


def normalize(document, bbox):
    if not isinstance(document, dict) or document.get("remark"):
        raise SourceBlocked("OSM response was incomplete or carried a server warning.")
    items = document.get("elements")
    data = document.get("osm3s")
    if not isinstance(items, list) or not isinstance(data, dict) or not data.get("timestamp_osm_base"):
        raise InvalidData("OSM response lacks elements or its snapshot time.")
    if len(items) > 500:
        raise SourceBlocked("OSM candidate limit reached. The scan is partial.")
    rows = {}
    seen = set()
    counts = Counter()
    west, south, east, north = bbox
    for item in items:
        if not isinstance(item, dict):
            raise InvalidData("OSM candidate element is invalid.")
        kind, identifier, tags = item.get("type"), item.get("id"), item.get("tags")
        if kind not in ("node", "way", "relation") or type(identifier) is not int or identifier <= 0 or not isinstance(tags, dict):
            raise InvalidData("OSM candidate identity or tag envelope is invalid.")
        key = f"{kind}/{identifier}"
        if key in seen:
            raise InvalidData("OSM candidate response has duplicate element identities.")
        seen.add(key)
        if tags.get("access") in ("private", "no"):
            counts["excluded_nonpublic"] += 1
            continue
        mapped = [(tag, values[tags[tag]]) for tag, values in TAGS.items()
                  if isinstance(tags.get(tag), str) and tags[tag] in values]
        if not mapped:
            counts["excluded_unmapped"] += 1
            continue
        tag, category = mapped[0]
        center = item if kind == "node" else item.get("center")
        if not isinstance(center, dict):
            counts["excluded_no_coordinate"] += 1
            continue
        longitude, latitude = position([center.get("lon"), center.get("lat")])
        if not (west <= longitude <= east and south <= latitude <= north):
            counts["excluded_outside_envelope"] += 1
            continue
        name, hindi = label(tags.get("name")), label(tags.get("name:hi"))
        if not (name or hindi):
            counts["unnamed_candidates"] += 1
        rows[key] = {"source_id": f"osm:{key}", "source_url": f"https://www.openstreetmap.org/{key}",
                     "name": name, "name_hi": hindi, "category": category, "source_type": f"{tag}={tags[tag]}",
                     "latitude": latitude, "longitude": longitude,
                     "coordinate_role": "MAPPED_NODE" if kind == "node" else "REPRESENTATIVE_BBOX_CENTER",
                     "ward_status": "UNVERIFIED_ENVELOPE", "import_ready": "NO"}
    counts["received"] = len(items)
    counts["candidates"] = len(rows)
    return [rows[key] for key in sorted(rows)], dict(counts), data["timestamp_osm_base"]


def collect(root, ulb, ward):
    safe_id(ulb)
    safe_id(ward)
    if capabilities()["osm_overpass"]["status"] != "LIVE_APPROVED":
        raise SourceBlocked("Configured Overpass endpoint is unavailable. A permitted local extract is supported.")
    for operation in ("acquire", "process", "retain"):
        authorize("osm_overpass", "poi", operation)
    scope = ward_extent(ulb, ward)
    document = fetch(scope["bbox"])
    rows, counts, source_time = normalize(document, scope["bbox"])
    return commit_candidates(root, ulb, ward, scope, rows, counts, source_time, ENDPOINT,
                             "OVERPASS_SELECTED_TAGS")


def checked_extract(path, publisher_md5):
    path = local_path(path)
    if not re.fullmatch(r"eastern-zone-[0-9]{6}\.osm\.pbf", path.name, re.ASCII):
        raise InvalidData("Expected a dated Geofabrik Eastern Zone extract.")
    if not re.fullmatch(r"[a-fA-F0-9]{32}", publisher_md5):
        raise InvalidData("Expected the checksum published for the dated extract.")
    if not 0 < path.stat().st_size <= 300 * 1024 * 1024:
        raise InvalidData("Geofabrik extract exceeds the candidate scan budget.")
    with path.open("rb") as stream:
        observed_md5 = hashlib.file_digest(stream, lambda: hashlib.md5(usedforsecurity=False)).hexdigest()
    if observed_md5 != publisher_md5.lower():
        raise InvalidData("Geofabrik file differs from the publisher checksum.")
    return path


def collect_extract(root, ulb, ward, path, publisher_md5):
    import osmium

    for operation in ("acquire", "process", "retain"):
        authorize("osm_eastern_zone", "poi", operation)
    path = checked_extract(path, publisher_md5)
    scope = ward_extent(ulb, ward)
    west, south, east, north = scope["bbox"]
    query_for(scope["bbox"])
    elements = []
    keys = (*TAGS, "name", "name:hi", "access")

    def add_candidate(item, kind, coordinate):
        if len(elements) >= 500:
            raise SourceBlocked("Extract candidate limit reached. The scan is partial.")
        longitude, latitude = coordinate
        geometry = {"lon": longitude, "lat": latitude}
        if kind == "way":
            geometry = {"center": geometry}
        elements.append({"type": kind, "id": item.id, **geometry,
                         "tags": {key: item.tags[key] for key in keys if key in item.tags}})

    def within(location):
        return (location.valid() and west <= location.lon <= east
                and south <= location.lat <= north)

    with osmium.io.Reader(str(path)) as reader:
        replication_time = reader.header().get("osmosis_replication_timestamp")
    if not replication_time:
        raise InvalidData("Dated extract does not declare an OSM replication timestamp.")
    scratch = local_path(root / "source_scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    # Libosmium can keep the mapped index open until Windows tears down the process.
    with TemporaryDirectory(prefix="node-location-", dir=scratch, ignore_cleanup_errors=True) as directory:
        index_path = local_path(directory) / "positions.bin"
        reader = osmium.FileProcessor(str(path), osmium.osm.NODE | osmium.osm.WAY)
        reader.with_locations(f"sparse_file_array,{index_path}")
        reader.with_filter(osmium.filter.TagFilter(
            *((key, value) for key, values in TAGS.items() for value in values)))
        item = None
        try:
            for item in reader:
                if item.is_node():
                    if within(item.location):
                        add_candidate(item, "node", (item.lon, item.lat))
                elif item.nodes and all(within(member.location) for member in item.nodes):
                    longitudes, latitudes = zip(*((member.lon, member.lat) for member in item.nodes))
                    center = (min(longitudes) + max(longitudes)) / 2, (min(latitudes) + max(latitudes)) / 2
                    add_candidate(item, "way", center)
        finally:
            del item, reader
    rows, counts, source_time = normalize(
        {"elements": elements, "osm3s": {"timestamp_osm_base": replication_time}}, scope["bbox"])
    origin = f"https://download.geofabrik.de/asia/india/eastern-zone/{path.name}"
    return commit_candidates(root, ulb, ward, scope, rows, counts, source_time, origin,
                             "GEOFABRIK_SELECTED_TAG_NODES_AND_CONTAINED_WAYS", digest(path))


def commit_candidates(root, ulb, ward, scope, rows, counts, source_time, origin, mode, extract_sha256=None):
    evidence = {"scope": scope, "source_snapshot": source_time, "endpoint": origin,
                "collection_mode": mode, "source_extract_sha256": extract_sha256,
                "licence": "ODbL-1.0", "licence_url": LICENCE_URL, "attribution": ATTRIBUTION,
                "counts": counts, "import_ready": 0}
    revision = hashlib.sha256(json.dumps({"evidence": evidence, "rows": rows}, sort_keys=True).encode()).hexdigest()
    ward_root = root / "output" / "osm_candidates" / ulb / ward
    target = local_path(ward_root / revision)
    with ward_lock(ward_root / ".coordinator.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_csv(stage / "poi_candidates.csv", FIELDS, rows)
                write_json(stage / "manifest.json", {
                    **evidence, "schema": 1, "kind": "osm-envelope-candidates",
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "files": {"poi_candidates.csv": manifest_file(stage / "poi_candidates.csv", csv_file=True)},
                })
        pinned = verify_directory(target, FILES, "osm-envelope-candidates")
        stored = read_csv(target / "poi_candidates.csv", FIELDS)
        if (any(pinned.get(key) != value for key, value in evidence.items())
                or stored != [{key: str(value) for key, value in row.items()} for row in rows]):
            raise InvalidData("Committed OSM candidate bundle differs from the collected evidence.")
    return {"outcome": "LIVE_ENVELOPE_CANDIDATES", "bundle": str(target), **evidence}
