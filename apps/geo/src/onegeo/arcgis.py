"""Public, attribute-only probe of the registered Bihar Ward layer."""

import hashlib
import json
import math
import re
from boundary_policy import BoundaryConflict, SourceBlocked
from source_policy import authorize
from source_transport import ACTIVE, json_object
from storage import InvalidData


SOURCE_ID = "bihar_ward_layer"
LAYER = "https://gisserver.bihar.gov.in/arcgis/rest/services/AdministrativrBoundaries/Ward/MapServer/0"
FIELD_TYPES = {
    "OBJECTID": "esriFieldTypeOID",
    "ULB": "esriFieldTypeString",
    "ULB_CODE": "esriFieldTypeInteger",
    "WARD_NO": "esriFieldTypeString",
    "WARD_NAME": "esriFieldTypeString",
    "WARD_CODE": "esriFieldTypeInteger",
    "DIST_NAME": "esriFieldTypeString",
}
REGISTRY_FIELDS = {**FIELD_TYPES, "DIST_CODE": "esriFieldTypeInteger", "ULB_TYPE": "esriFieldTypeString"}


def validate_request(field, suffix, parameters):
    allowed = {"f", "where", "outFields", "objectIds", "returnGeometry", "returnExtentOnly",
               "returnCountOnly", "returnIdsOnly", "outSR", "resultRecordCount", "geometry",
               "geometryType", "inSR", "spatialRel"}
    if not suffix and field == "metadata" and parameters == {"f": "json"}:
        return
    if (suffix != "/query" or set(parameters) - allowed or parameters.get("f") != "json"
            or not re.fullmatch(r"ULB_CODE = [0-9]{1,9}(?: AND WARD_NO IN \('[0-9]{1,4}'(?:,'[0-9]{1,4}')*\))?",
                                parameters.get("where", ""))
            or set(parameters.get("outFields", "").split(",")) - {"", *REGISTRY_FIELDS}
            or ("objectIds" in parameters
                and not re.fullmatch(r"[0-9]{1,12}(?:,[0-9]{1,12}){0,19}", str(parameters["objectIds"])))):
        raise InvalidData("Ward request exceeds its typed attribute/query scope.")
    if field == "geometry" and parameters.get("returnGeometry") == "true" and parameters.get("outSR") == 4326:
        return
    if field == "extent" and parameters.get("returnExtentOnly") == "true" and parameters.get("outSR") == 4326:
        return
    if field == "point_count" and (parameters.get("returnCountOnly") == "true"
                                   and parameters.get("geometryType") == "esriGeometryPoint"
                                   and parameters.get("returnGeometry") == "false"):
        return
    if (field == "identity" and parameters.get("returnGeometry") == "false"
            and not set(parameters) & {"geometry", "returnExtentOnly", "inSR", "spatialRel", "geometryType"}):
        return
    raise InvalidData("Ward request does not match its approved field scope.")


def fetch_json(suffix, parameters):
    if suffix not in ("", "/query"):
        raise InvalidData("Unsupported Bihar GIS operation.")
    client = ACTIVE.get()
    if client is None:
        raise SourceBlocked("Ward service requires an active governed transport.")
    field = "metadata" if not suffix else "identity"
    if parameters.get("returnGeometry") == "true":
        field = "geometry"
    elif parameters.get("returnExtentOnly") == "true":
        field = "extent"
    elif "geometry" in parameters:
        field = "point_count"
    authorize(SOURCE_ID, field, "export", purpose="reference", config=client.config)
    payload, _ = client.fetch(SOURCE_ID, field, suffix, parameters)
    return json_object(payload)


def fetch_boundary(root, ulb, ward, provenance, expected_sha256):
    from boundary import parse_boundary
    from source_snapshots import replay, snapshot

    client = ACTIVE.get()
    if client is None or provenance["source_url"] != LAYER:
        raise SourceBlocked("Official geometry source is unavailable for governed dispatch.")
    authorize(SOURCE_ID, "geometry", "retain", config=client.config)
    identity = probe_ward(ulb, ward)["attributes"]
    if str(identity["OBJECTID"]) != provenance["object_id"]:
        raise InvalidData("Official object no longer matches the registered boundary provenance.")
    query = {**ward_query(ulb, ward), "objectIds": provenance["object_id"],
             "returnGeometry": "true", "outSR": 4326}
    def validate(payload):
        if hashlib.sha256(payload).hexdigest() != expected_sha256:
            raise InvalidData("Official polygon bytes differ from the registered revision.")
        data = json_object(payload)
        features = data.get("features")
        if (not isinstance(features, list) or len(features) != 1 or not isinstance(features[0], dict)
                or features[0].get("attributes") != identity or "geometry" not in features[0]):
            raise InvalidData("Official polygon does not match its registered ward identity.")
        parse_boundary(payload)

    key = f"{ulb}-{ward}-{expected_sha256[:16]}"
    snapshot(root=root, client=client, source=SOURCE_ID, field="geometry", key=key,
             suffix="/query", parameters=query, schema="esri-ward-wgs84-v1", validate=validate)
    payload = replay(root, client.config, SOURCE_ID, "geometry", key, export=False)
    validate(payload)
    return payload


def metadata_report(result):
    fields = result.get("fields")
    if not isinstance(fields, list) or any(not isinstance(field, dict) for field in fields):
        raise InvalidData("Ward layer has no usable ArcGIS field definition.")
    observed = {field.get("name"): field.get("type") for field in fields}
    if (len(observed) != len(fields) or result.get("geometryType") != "esriGeometryPolygon"
            or any(observed.get(name) != field_type for name, field_type in FIELD_TYPES.items())):
        raise InvalidData("Ward layer geometry or query schema changed.")
    extent = result.get("extent")
    spatial_ref = extent.get("spatialReference") if isinstance(extent, dict) else None
    if not isinstance(spatial_ref, dict) or spatial_ref.get("latestWkid", spatial_ref.get("wkid")) != 4326:
        raise InvalidData("Ward layer does not report WGS84.")
    capabilities = result.get("capabilities")
    if not isinstance(capabilities, str) or "Query" not in capabilities.split(","):
        raise InvalidData("Ward layer does not report query support.")
    report = {"source_id": SOURCE_ID, "endpoint": LAYER, "geometry_type": "esriGeometryPolygon",
              "wkid": 4326, "fields": FIELD_TYPES, "layer_name": result.get("name")}
    fingerprint = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    return {**report, "schema_sha256": fingerprint, "geometry_retention": "REVIEW_REQUIRED"}


def ward_query(ulb, ward):
    if not re.fullmatch(r"[0-9]{1,9}", ulb) or not re.fullmatch(r"[0-9]{1,4}", ward):
        raise InvalidData("Bihar GIS ward probes require numeric ULB and ward IDs.")
    alternatives = sorted({ward, str(int(ward)), str(int(ward)).zfill(2)})
    ward_filter = ",".join(f"'{value}'" for value in alternatives)
    return {"f": "json", "where": f"ULB_CODE = {int(ulb)} AND WARD_NO IN ({ward_filter})",
            "outFields": ",".join(FIELD_TYPES), "returnGeometry": "false", "resultRecordCount": 2}


def ward_identity(result, ulb, ward):
    matches = result.get("features")
    if isinstance(matches, list) and len(matches) > 1:
        raise BoundaryConflict(envelope_rows(result, FIELD_TYPES))
    if not isinstance(matches, list) or len(matches) != 1:
        raise SourceBlocked("The official layer did not identify exactly one ward.")
    feature = matches[0]
    attributes = feature.get("attributes") if isinstance(feature, dict) else None
    if not isinstance(attributes, dict) or "geometry" in feature:
        raise InvalidData("The Ward service returned an unexpected feature envelope.")
    for name, field_type in FIELD_TYPES.items():
        expected = str if field_type == "esriFieldTypeString" else int
        if type(attributes.get(name)) is not expected:
            raise InvalidData(f"The Ward service returned an unexpected {name} value.")
    if set(attributes) != set(FIELD_TYPES):
        raise InvalidData("Ward lookup returned fields outside its reference scope.")
    observed = attributes["WARD_NO"]
    if (attributes["ULB_CODE"] != int(ulb) or not re.fullmatch(r"[0-9]{1,4}", observed)
            or int(observed) != int(ward)):
        raise InvalidData("Returned ward attributes do not match the requested scope.")
    return {name: attributes[name] for name in FIELD_TYPES}


def probe():
    return metadata_report(fetch_json("", {"f": "json"}))


def probe_ward(ulb, ward):
    result = fetch_json("/query", ward_query(ulb, ward))
    return {"source_id": SOURCE_ID, "status": "OFFICIAL_RECORD_OBSERVED",
            "geometry_retention": "REVIEW_REQUIRED", "attributes": ward_identity(result, ulb, ward)}


def ward_extent(ulb, ward):
    identity = probe_ward(ulb, ward)
    query = ward_query(ulb, ward)
    result = fetch_json("/query", {"f": "json", "where": query["where"],
                                   "objectIds": identity["attributes"]["OBJECTID"],
                                   "returnExtentOnly": "true", "outSR": 4326})
    extent = result.get("extent")
    reference = extent.get("spatialReference") if isinstance(extent, dict) else None
    if not isinstance(reference, dict) or reference.get("latestWkid", reference.get("wkid")) != 4326:
        raise InvalidData("Official extent did not declare WGS84.")
    values = [extent.get(key) for key in ("xmin", "ymin", "xmax", "ymax")]
    if any(type(item) not in (int, float) or not math.isfinite(item) for item in values):
        raise InvalidData("Official extent has a missing or non-finite coordinate.")
    west, south, east, north = values
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise InvalidData("Official extent has invalid WGS84 bounds.")
    return {**identity, "bbox": values, "scope": "REFERENCE_ENVELOPE_ONLY"}


def point_reference(ulb, ward, longitude, latitude, identity=None):
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise InvalidData("Reference point must be a finite WGS84 longitude and latitude.")
    observed = identity if identity is not None else probe_ward(ulb, ward)
    query = ward_query(ulb, ward)
    result = fetch_json("/query", {
        "f": "json", "where": query["where"], "objectIds": observed["attributes"]["OBJECTID"],
        "geometry": f"{longitude},{latitude}", "geometryType": "esriGeometryPoint", "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects", "returnCountOnly": "true", "returnGeometry": "false",
    })
    count = result.get("count")
    if type(count) is not int or count not in (0, 1) or "features" in result:
        raise InvalidData("Official point lookup did not return an unambiguous count.")
    return {"status": "INTERSECTS" if count else "DISJOINT", "count": count,
            "source_id": SOURCE_ID, "scope": "POINT_REFERENCE_ONLY", "import_ready": False}


def envelope_rows(document, fields):
    features = document.get("features")
    if not isinstance(features, list):
        raise InvalidData("Ward response has no feature list.")
    rows = []
    for feature in features:
        attributes = feature.get("attributes") if isinstance(feature, dict) else None
        if not isinstance(attributes, dict) or set(feature) != {"attributes"} or set(attributes) != set(fields):
            raise InvalidData("Ward response contains missing or unexpected feature data.")
        for name, field_type in fields.items():
            value = attributes[name]
            expected = str if field_type == "esriFieldTypeString" else int
            if (type(value) is not expected or (expected is int and value <= 0)
                    or (expected is str and (not value or len(value) > 120 or value[0] in "=+-@"
                                             or any(ord(character) < 32 for character in value)))):
                raise InvalidData(f"Ward response contains an invalid {name}.")
        rows.append(attributes)
    return rows


def enumerate_wards(ulb):
    if not re.fullmatch(r"[0-9]{1,9}", ulb):
        raise InvalidData("Ward enumeration requires a numeric ULB code.")
    metadata = fetch_json("", {"f": "json"})
    report = metadata_report(metadata)
    observed = {row["name"]: row["type"] for row in metadata["fields"]}
    cap = metadata.get("maxRecordCount")
    if (any(observed.get(name) != kind for name, kind in REGISTRY_FIELDS.items())
            or type(cap) is not int or cap < 1):
        raise InvalidData("Ward enumeration schema or transfer limit changed.")
    query = {"f": "json", "where": f"ULB_CODE = {int(ulb)}", "returnGeometry": "false"}
    count = fetch_json("/query", {**query, "returnCountOnly": "true"}).get("count")
    identifiers = fetch_json("/query", {**query, "returnIdsOnly": "true"})
    ids = identifiers.get("objectIds")
    if (type(count) is not int or not 0 < count <= 500 or not isinstance(ids, list)
            or identifiers.get("objectIdFieldName") != "OBJECTID"
            or any(type(oid) is not int or oid < 1 for oid in ids)
            or len(ids) != count or len(set(ids)) != count):
        raise SourceBlocked("Official ward count and returned identifiers could not be reconciled.")
    rows = []
    chunk = min(cap, 20)
    for offset in range(0, count, chunk):
        expected = sorted(ids)[offset:offset + chunk]
        data = fetch_json("/query", {**query, "objectIds": ",".join(map(str, expected)),
                                     "outFields": ",".join(REGISTRY_FIELDS)})
        page = envelope_rows(data, REGISTRY_FIELDS)
        if sorted(row["OBJECTID"] for row in page) != expected:
            raise SourceBlocked("Official ward page is incomplete or out of scope.")
        rows.extend(page)
    for row in rows:
        if row["ULB_CODE"] != int(ulb) or not re.fullmatch(r"[0-9]{1,4}", row["WARD_NO"]):
            raise InvalidData("Official ward entry is outside the verified jurisdiction.")
    ward_ids = [int(row["WARD_NO"]) for row in rows]
    ward_codes = [row["WARD_CODE"] for row in rows]
    conflicts = {number for number in ward_ids if ward_ids.count(number) > 1}
    code_conflicts = {code for code in ward_codes if ward_codes.count(code) > 1}
    if conflicts or code_conflicts:
        return {"outcome": "BOUNDARY_CONFLICT", "ulb": ulb,
                "competing_records": [row for row in rows if int(row["WARD_NO"]) in conflicts
                                      or row["WARD_CODE"] in code_conflicts]}
    schema = {"source": report["schema_sha256"], "fields": REGISTRY_FIELDS, "max_records": cap}
    return {"outcome": "OFFICIAL_WARDS_OBSERVED", "source_id": SOURCE_ID, "endpoint": LAYER,
            "schema_sha256": hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest(),
            "count": count, "pages": (count + chunk - 1) // chunk,
            "wards": sorted(rows, key=lambda row: int(row["WARD_NO"]))}
