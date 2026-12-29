"""Coordinate and lifecycle review with original evidence retained."""

import math
import re
from datetime import date
from decimal import Decimal

from pyproj import Geod
from shapely import Point, box


GEOD = Geod(ellps="WGS84")
POINT_ROLES = {"ESTABLISHMENT_PIN", "OFFICIAL_POINT", "FIRST_PARTY_GPS", "ENTRANCE"}
REFERENCE_ROLES = {"SURVEY_ANCHOR", "BUILDING_CENTROID", "LOCALITY_REFERENCE", "VIEWPORT", "CAMERA",
                   "ROAD_LINE", "POLYGON", "ADDRESS_CODE_AREA", "SOURCE_POINT", "UNKNOWN", ""}
BASES = {"PUBLIC_OFFICIAL", "NAMED_SOURCE", "VERIFIED_FIRST_PARTY", "PUBLISHED_CODE", "REFERENCE", "UNKNOWN"}
STATUS = {"OPEN", "CLOSED", "TEMPORARILY_CLOSED", "MOVED", "NOT_OBSERVED", "UNKNOWN", ""}
ACTUAL_ROLES = POINT_ROLES - {"ENTRANCE"}
NON_POINT_FEATURES = {"AREA", "ROAD", "LOCALITY", "WATERWAY"}
ALPHABET = "23456789CFGHJMPQRVWX"
CODE = re.compile(rf"[{ALPHABET}]{{8}}\+[{ALPHABET}]{{2,7}}")


def distance(left, right):
    return abs(GEOD.inv(*left, *right)[2])


def plus_area(value):
    """Decode complete, unpadded high-precision Open Location Codes to a cell."""
    code = value.strip().upper()
    if not CODE.fullmatch(code):
        return None
    code = code.replace("+", "")
    latitude, longitude = Decimal(-90), Decimal(-180)
    step = Decimal(20)
    for index in range(0, 10, 2):
        latitude += ALPHABET.index(code[index]) * step
        longitude += ALPHABET.index(code[index + 1]) * step
        if index < 8:
            step /= 20
    height = width = step
    for character in code[10:]:
        row, column = divmod(ALPHABET.index(character), 4)
        height /= 5
        width /= 4
        latitude += row * height
        longitude += column * width
    if not (-90 <= latitude < 90 and -180 <= longitude < 180 and latitude + height <= 90 and longitude + width <= 180):
        return None
    return tuple(map(float, (longitude, latitude, longitude + width, latitude + height)))


def evidence(row, boundary, expected_ward, *, code_allowed=False):
    role = row["coordinate_role"]
    result = {"point": None, "accuracy": None, "status": "MISSING", "code_bbox": None}
    if row["plus_code"]:
        bounds = plus_area(row["plus_code"]) if code_allowed and row["identity_basis"] == "PUBLISHED_CODE" else None
        valid = bounds is not None and boundary is not None and boundary.covers(box(*bounds))
        result["code_bbox"] = bounds if valid else None
        result["status"] = "CODE_AREA_REFERENCE" if valid else "PLUS_CODE_REVIEW"
    lon, lat = row["longitude"], row["latitude"]
    if not lon and not lat:
        return result
    if not lon or not lat:
        return {**result, "status": "INCOMPLETE_COORDINATE"}
    if row["crs"] != "EPSG:4326":
        return {**result, "status": "CRS_UNVERIFIED"}
    try:
        point = float(lon), float(lat)
        accuracy = float(row["accuracy_m"]) if row["accuracy_m"] else None
    except ValueError:
        return {**result, "status": "INVALID_COORDINATE"}
    if (not all(math.isfinite(item) for item in point) or not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90)
            or point == (0, 0) or (accuracy is not None and not 0 < accuracy <= 10_000)):
        return {**result, "status": "OUT_OF_RANGE_OR_PLACEHOLDER"}
    if role in REFERENCE_ROLES:
        return {**result, "status": "REFERENCE_ROLE_ONLY"}
    if row["feature_role"] in NON_POINT_FEATURES:
        return {**result, "status": "NON_POINT_ROLE"}
    permitted_basis = {
        "ESTABLISHMENT_PIN": {"NAMED_SOURCE", "PUBLIC_OFFICIAL", "VERIFIED_FIRST_PARTY"},
        "OFFICIAL_POINT": {"PUBLIC_OFFICIAL"},
        "FIRST_PARTY_GPS": {"VERIFIED_FIRST_PARTY"},
        "ENTRANCE": {"PUBLIC_OFFICIAL", "VERIFIED_FIRST_PARTY"},
    }
    if row["identity_basis"] not in permitted_basis.get(role, set()):
        return {**result, "status": "UNSUPPORTED_IDENTITY_OR_ROLE"}
    if boundary is None:
        return {**result, "status": "BOUNDARY_UNAVAILABLE"}
    if not boundary.covers(Point(*point)):
        swapped = -90 <= point[0] <= 90 and boundary.covers(Point(point[1], point[0]))
        status = "AXIS_ORDER_SUSPECT" if swapped else "WARD_CONFLICT" if row["ward_declaration"] else "OUTSIDE_SCOPE"
        return {**result, "status": status}
    declared = row["ward_declaration"]
    if declared and int(declared) != int(expected_ward):
        return {**result, "status": "WARD_CONFLICT"}
    if accuracy and accuracy > 50:
        return {**result, "status": "LOW_PRECISION"}
    return {**result, "point": point, "accuracy": accuracy, "status": "ELIGIBLE_POINT"}


def select_point(rows):
    if all(row["feature_role"] in NON_POINT_FEATURES for row in rows):
        return None, "NON_POINT_FEATURE"
    eligible = [row for row in rows if row["location"]["point"] is not None]
    # Pick only among observed points. Separate entrances from establishment pins.
    actual = [row for row in eligible if row["coordinate_role"] in ACTUAL_ROLES]
    if not actual:
        issues = {row["location"]["status"] for row in rows}
        if "WARD_CONFLICT" in issues or "AXIS_ORDER_SUSPECT" in issues:
            return None, "WARD_OR_AXIS_CONFLICT"
        if "BOUNDARY_UNAVAILABLE" in issues:
            return None, "BOUNDARY_UNAVAILABLE"
        if "LOW_PRECISION" in issues:
            return None, "LOW_PRECISION"
        return None, "MISSING_ACTUAL"
    if any(distance(left["location"]["point"], right["location"]["point"]) > 35
           for index, left in enumerate(actual) for right in actual[index + 1:]):
        return None, "COORDINATE_CONFLICT"
    pool = [row for row in actual if len({peer["source_group"] for peer in actual
            if distance(peer["location"]["point"], row["location"]["point"]) <= 25}) >= 2
            or (row["identity_basis"] == "VERIFIED_FIRST_PARTY" and row["location"]["accuracy"] is not None
                and row["location"]["accuracy"] <= 15)]
    if not pool:
        return None, "NEEDS_INDEPENDENT_POINT_EVIDENCE"
    quality = {"VERIFIED_FIRST_PARTY": 3, "PUBLIC_OFFICIAL": 2, "NAMED_SOURCE": 1}
    chosen = min(pool, key=lambda row: (-quality[row["identity_basis"]], -date.fromisoformat(row["observed_on"]).toordinal(),
                                        row["location"]["accuracy"] or math.inf, row["observation_id"]))
    return chosen, "POINT_CORROBORATED"


def lifecycle(rows, previous, point):
    latest_day = max(date.fromisoformat(row["observed_on"]) for row in rows)
    recent = [row for row in rows if (latest_day - date.fromisoformat(row["observed_on"])).days <= 90]
    for status in ("MOVED", "CLOSED", "TEMPORARILY_CLOSED", "OPEN"):
        support = [row for row in recent if row["lifecycle"] == status]
        if len({row["source_group"] for row in support}) < 2:
            continue
        if any(row["lifecycle"] in {"MOVED", "CLOSED", "TEMPORARILY_CLOSED", "OPEN"} and row["lifecycle"] != status
               and row["observed_on"] >= max(item["observed_on"] for item in support) for row in recent):
            continue
        if status == "MOVED":
            supported_pin = point and point["observation_id"] in {item["observation_id"] for item in support}
            if not (supported_pin and previous and previous.get("longitude") and distance(
                    (float(previous["longitude"]), float(previous["latitude"])), point["location"]["point"]) > 35):
                continue
        return status, "|".join(sorted(row["observation_id"] for row in support))
    if previous and previous.get("lifecycle") in {"MOVED", "CLOSED", "TEMPORARILY_CLOSED", "OPEN"}:
        return previous["lifecycle"], previous["lifecycle_evidence"]
    return ("NOT_OBSERVED" if any(row["lifecycle"] == "NOT_OBSERVED" for row in recent) else "UNKNOWN"), ""
