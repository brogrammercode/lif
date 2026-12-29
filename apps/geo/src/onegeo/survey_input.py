"""Bounded, public first-party survey data from CSV, waypoint GPX or Point GeoJSON."""

import csv
import hashlib
import io
import json
import math
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from names import clean
from spatial_rules import coordinate
from storage import InvalidData, local_path, safe_id


INPUT = ("observation_id", "case_id", "entity_id", "operator", "observed_at", "observed_name", "observed_type",
         "longitude", "latitude", "crs", "axes", "role", "accuracy_m", "observed_status", "mode", "restriction",
         "level", "visibility", "evidence_id", "sample_of")
GPX = "{http://www.topografix.com/GPX/1/1}"
SURVEY = "{urn:1more:survey:1}"
ROLES = {"ESTABLISHMENT", "ENTRANCE", "PUBLIC_PICKUP"}
STATUS = {"OPEN", "TEMPORARILY_CLOSED", "CLOSED", "NOT_OBSERVED", "UNKNOWN"}


def utc(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)", value):
        raise InvalidData("Use an explicit UTC observation timestamp.")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not datetime(2000, 1, 1, tzinfo=timezone.utc) <= stamp <= datetime.now(timezone.utc) + timedelta(minutes=5):
        raise InvalidData("Observation timestamp is outside the accepted time range.")
    return stamp


def public_text(value):
    clean(value, 160)
    if re.search(r"@|https?://|www\.|[\\/]|(?:\d[ .()+-]*){7,}", value, re.I):
        raise InvalidData("Use public signage or category text without personal contacts, links or paths.")
    return value


def checked_row(row):
    if set(row) != set(INPUT) or any(not isinstance(value, str) or len(value) > 160 for value in row.values()):
        raise InvalidData("Observation fields must match the public survey schema.")
    for key in ("observation_id", "case_id", "entity_id", "operator"):
        safe_id(row[key])
    for key in ("evidence_id", "sample_of"):
        if row[key]:
            safe_id(row[key])
    utc(row["observed_at"])
    if not public_text(row["observed_name"]).strip() or not public_text(row["observed_type"]).strip():
        raise InvalidData("Record the public observed name and type.")
    if (row["visibility"] != "PUBLIC" or row["role"] not in ROLES or row["observed_status"] not in STATUS
            or row["mode"] not in {"", "WALKING", "DRIVING", "UNKNOWN"}
            or row["restriction"] not in {"", "PUBLIC_PEDESTRIAN", "PUBLIC_VEHICLE_VERIFIED", "UNKNOWN"}
            or not re.fullmatch(r"(?:-?[0-9]{1,2})?", row["level"])):
        raise InvalidData("Observation is private or has an invalid role, status or access restriction.")
    if row["restriction"] == "PUBLIC_VEHICLE_VERIFIED" and (row["mode"], row["role"]) != ("DRIVING", "PUBLIC_PICKUP"):
        raise InvalidData("Vehicle access evidence must explicitly identify a driving pickup point.")
    if row["accuracy_m"]:
        accuracy = float(row["accuracy_m"])
        if not math.isfinite(accuracy) or not 0 < accuracy <= 1000:
            raise InvalidData("Device accuracy must be blank or a positive number of metres up to 1000.")
    return coordinate(row["longitude"], row["latitude"], row["crs"], row["axes"])


def unique_object(items):
    result = dict(items)
    if len(result) != len(items):
        raise InvalidData("Duplicate JSON field.")
    return result


def geojson_rows(raw):
    parsed = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(parsed, dict) or set(parsed) != {"type", "features"} or parsed["type"] != "FeatureCollection" or not isinstance(parsed["features"], list):
        raise InvalidData("Expected an RFC 7946 FeatureCollection.")
    for feature in parsed["features"]:
        if not isinstance(feature, dict) or set(feature) != {"type", "geometry", "properties"} or feature["type"] != "Feature":
            yield None
            continue
        geom, props = feature["geometry"], feature["properties"]
        allowed = set(INPUT) - {"latitude", "longitude", "crs", "axes"}
        if (not isinstance(geom, dict) or set(geom) != {"type", "coordinates"} or geom["type"] != "Point"
                or not isinstance(geom["coordinates"], list) or len(geom["coordinates"]) != 2
                or any(type(value) not in (float, int) for value in geom["coordinates"])
                or not isinstance(props, dict) or not set(props) <= allowed):
            yield None
            continue
        row = {key: props.get(key, "") for key in allowed}
        lon, lat = geom["coordinates"]
        yield dict(row, longitude=str(lon), latitude=str(lat), crs="EPSG:4326", axes="LON_LAT")


def gpx_rows(raw):
    if "<!" in raw:
        raise InvalidData("GPX declarations and DTDs are unsupported.")
    tree = ET.fromstring(raw)
    if tree.tag != GPX + "gpx" or tree.get("version") != "1.1" or any(node.tag != GPX + "wpt" for node in tree):
        raise InvalidData("Only GPX 1.1 standalone survey waypoints are accepted.")
    allowed = set(INPUT) - {"latitude", "longitude", "crs", "axes", "observed_at", "observed_name"}
    for waypoint in tree:
        row = dict.fromkeys(INPUT, "")
        tags = {node.tag for node in waypoint}
        if (set(waypoint.attrib) != {"lat", "lon"} or len(tags) != len(waypoint)
                or tags != {GPX + "name", GPX + "time", GPX + "extensions"}):
            yield None
            continue
        row.update(latitude=waypoint.get("lat"), longitude=waypoint.get("lon"), crs="EPSG:4326", axes="LON_LAT",
                   observed_at=waypoint.findtext(GPX + "time"), observed_name=waypoint.findtext(GPX + "name"))
        extensions = waypoint.find(GPX + "extensions")
        fields = {node.tag.removeprefix(SURVEY): node.text or "" for node in extensions}
        if (len(fields) != len(extensions) or not set(fields) <= allowed
                or any(node.attrib or len(node) or not node.tag.startswith(SURVEY) for node in extensions)
                or any(node.attrib or len(node) for node in waypoint if node is not extensions)):
            yield None
            continue
        yield {**row, **fields}


def read_input(path, fmt, expected):
    path = local_path(path)
    with path.open("rb") as stream:
        data = stream.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != expected:
        raise InvalidData("Survey input exceeds 2 MiB or differs from its supplied SHA-256.")
    try:
        raw = data.decode("utf-8-sig")
        if fmt == "csv":
            reader = csv.DictReader(io.StringIO(raw, newline=""), strict=True)
            if reader.fieldnames != list(INPUT):
                raise InvalidData("Use the header from observation_template.csv.")
        elif fmt == "geojson":
            reader = geojson_rows(raw)
        elif fmt == "gpx":
            reader = gpx_rows(raw)
        else:
            raise InvalidData("Select CSV, GPX or GeoJSON.")
        rows = list(reader)
    except ET.ParseError as error:
        raise InvalidData("Malformed GPX file.") from error
    if not 1 <= len(rows) <= 1000:
        raise InvalidData("Survey submissions require 1 to 1000 observations.")
    return rows
