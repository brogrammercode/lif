"""Scoped Bihar public-institution layer metadata and typed page reconciliation."""

import math
import re
from datetime import datetime, timezone

from boundary_policy import SourceBlocked
from source_policy import authorize, capabilities
from source_transport import json_object
from storage import InvalidData, read_csv, safe_id
from ward_state import fingerprint


SOURCE = "bihar_public_layers"
FIELDS = ("layer_id", "path", "category", "geometry", "name_field", "code_field", "ward_field",
          "ulb_field", "locality_field", "collection_status")
ATTRIBUTES = ("name_field", "code_field", "ward_field", "ulb_field", "locality_field")


def layer_rows(config):
    rows = read_csv(config / "government_layers.csv", FIELDS)
    seen = set()
    for row in rows:
        key = safe_id(row["layer_id"])
        if (key in seen or (row["path"] and not re.fullmatch(r"/[A-Za-z0-9_]+/[A-Za-z0-9_]+/MapServer/[0-9]+", row["path"]))
                or any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", row[key]) for key in ATTRIBUTES if row[key])
                or row["collection_status"] not in {"RIGHTS_REVIEW", "WRONG_JURISDICTION", "METADATA_REVIEW",
                                                    "NO_LAYER_VERIFIED", "APPROVED"}):
            raise InvalidData("Invalid government layer registration.")
        seen.add(key)
    return rows


def layer_row(config, key):
    selection = [row for row in layer_rows(config) if row["layer_id"] == key]
    if len(selection) != 1:
        raise InvalidData("Select a registered government layer ID.")
    return selection[0]


def validate_request(config, field, suffix, parameters):
    query = suffix.endswith("/query")
    path = suffix.removesuffix("/query")
    match = [row for row in layer_rows(config) if row["path"] and row["path"] == path]
    if len(match) != 1:
        raise InvalidData("Government request path is outside the layer catalogue.")
    layer = match[0]
    if not query and field == "metadata" and parameters == {"f": "json"}:
        return
    if (not query or field != "institution" or layer["collection_status"] != "APPROVED"
            or not all(layer[key] for key in ("ulb_field", "ward_field", "name_field"))):
        raise SourceBlocked("Government features are unavailable under this layer policy.")
    where = rf"{layer['ulb_field']} = [0-9]{{1,9}} AND {layer['ward_field']} (?:= [0-9]{{1,4}}|IN \('[0-9]{{1,4}}'(?:,'[0-9]{{1,4}}'){{0,2}}\))"
    if parameters.get("f") != "json" or not re.fullmatch(where, parameters.get("where", "")):
        raise InvalidData("Government query must be bound to a typed ULB and ward.")
    query_keys = set(parameters) - {"f", "where"}
    if query_keys in ({"returnCountOnly", "returnGeometry"}, {"returnIdsOnly", "returnGeometry"}):
        if parameters["returnGeometry"] == "false" and any(
                parameters.get(key) == "true" for key in ("returnCountOnly", "returnIdsOnly")):
            return
    expected = {"OBJECTID", *(layer[key] for key in ATTRIBUTES if layer[key])}
    if (query_keys == {"objectIds", "outFields", "returnGeometry", "outSR"}
            and re.fullmatch(r"[1-9][0-9]{0,11}(?:,[1-9][0-9]{0,11}){0,19}", parameters["objectIds"])
            and parameters["returnGeometry"] == "true" and parameters["outSR"] == 4326
            and set(parameters["outFields"].split(",")) == expected):
        return
    raise InvalidData("Government query requests unapproved attributes or geometry scope.")


def probe(client, layer):
    authorize(SOURCE, "metadata", "export", purpose="reference", config=client.config)
    if not layer["path"]:
        return {"layer": layer["layer_id"], "status": layer["collection_status"], "network_attempted": False}
    payload, _ = client.fetch(SOURCE, "metadata", layer["path"], {"f": "json"})
    document = json_object(payload)
    fields = {field["name"]: field["type"] for field in document.get("fields", [])}
    crs = document.get("extent", {}).get("spatialReference", {})
    expected = {"OBJECTID", *(layer[key] for key in ATTRIBUTES if layer[key])}
    limit = document.get("maxRecordCount")
    if (not expected <= fields.keys() or fields["OBJECTID"] != "esriFieldTypeOID"
            or "Query" not in document.get("capabilities", "").split(",")
            or crs.get("latestWkid", crs.get("wkid")) != 4326
            or (layer["geometry"] and document.get("geometryType") != layer["geometry"])
            or type(limit) is not int or limit < 1):
        raise InvalidData("Government layer no longer matches its approved metadata schema.")
    schema = {"fields": {name: fields[name] for name in sorted(expected)}, "wkid": 4326,
              "layer": layer["layer_id"], "geometry": document.get("geometryType"), "max_records": limit}
    return {**schema, "schema_sha256": fingerprint(schema), "status": layer["collection_status"],
            "source_id": SOURCE, "url": capabilities(client.config)[SOURCE]["url"] + layer["path"]}


def integral(value):
    return type(value) in (int, float) and math.isfinite(value) and value == int(value) and 0 <= value <= 10 ** 15


def collect(client, layer, ulb, ward):
    for operation in ("acquire", "process", "retain", "derive"):
        authorize(SOURCE, "institution", operation, config=client.config)
    if (layer["collection_status"] != "APPROVED" or not all(layer[field] for field in ("ulb_field", "ward_field", "name_field"))
            or layer["geometry"] != "esriGeometryPoint"):
        raise SourceBlocked("Government layer lacks approval or a typed municipality and ward scope.")
    if not re.fullmatch(r"[0-9]{1,9}", ulb) or not re.fullmatch(r"[0-9]{1,4}", ward):
        raise InvalidData("Invalid government institution scope.")
    meta = probe(client, layer)
    types = meta["fields"]
    ulb_field, ward_field = layer["ulb_field"], layer["ward_field"]
    numeric = {"esriFieldTypeDouble", "esriFieldTypeInteger", "esriFieldTypeSmallInteger"}
    if types[ulb_field] not in numeric or types[ward_field] not in numeric | {"esriFieldTypeString"}:
        raise InvalidData("Government layer exposes unsupported scope field types.")
    alternatives = sorted({ward, str(int(ward)), str(int(ward)).zfill(2)})
    values = ",".join(f"'{value}'" for value in alternatives)
    ward_clause = f"IN ({values})" if types[ward_field] == "esriFieldTypeString" else f"= {int(ward)}"
    query = {"f": "json", "where": f"{ulb_field} = {int(ulb)} AND {ward_field} {ward_clause}"}

    def get(**parameters):
        result, _ = client.fetch(SOURCE, "institution", layer["path"] + "/query", {**query, **parameters},
                                 purpose="canonical")
        return json_object(result)

    count = get(returnCountOnly="true", returnGeometry="false").get("count")
    identifiers = get(returnIdsOnly="true", returnGeometry="false")
    ids = identifiers.get("objectIds")
    if ids is None and count == 0:
        ids = []
    if (type(count) is not int or not 0 <= count <= 200 or not isinstance(ids, list)
            or identifiers.get("objectIdFieldName") != "OBJECTID"
            or any(type(oid) is not int or oid < 1 for oid in ids) or len(ids) != count or len(set(ids)) != count):
        raise SourceBlocked("Government object IDs do not match the independent count.")
    records = []
    ordered = sorted(ids)
    chunk = min(meta["max_records"], 20)
    for offset in range(0, count, chunk):
        expected = ordered[offset:offset + chunk]
        page = get(objectIds=",".join(map(str, expected)), outFields=",".join(types), returnGeometry="true", outSR=4326)
        crs = page.get("spatialReference", {})
        features = page.get("features")
        if (crs.get("latestWkid", crs.get("wkid")) != 4326 or not isinstance(features, list)
                or any(not isinstance(feature, dict) or not isinstance(feature.get("attributes"), dict)
                       for feature in features)):
            raise InvalidData("Government feature page has invalid geometry CRS or structure.")
        page_ids = [feature["attributes"].get("OBJECTID") for feature in features]
        if any(type(oid) is not int for oid in page_ids) or sorted(page_ids) != expected:
            raise InvalidData("Government feature page is incomplete or duplicated.")
        for feature in features:
            row = feature["attributes"]
            if set(row) != set(types) or row[ulb_field] != int(ulb):
                raise InvalidData("Government feature returned unapproved fields or a different municipality.")
            declaration = row[ward_field]
            if integral(declaration):
                declaration = str(int(declaration)).zfill(2)
            if not isinstance(declaration, str) or not re.fullmatch(r"[0-9]{1,4}", declaration) or int(declaration) != int(ward):
                raise InvalidData("Government feature returned a different ward.")
            point = feature.get("geometry")
            if point is not None and (not isinstance(point, dict) or set(point) != {"x", "y"}
                                      or any(type(point[key]) not in (int, float) for key in ("x", "y"))
                                      or not (-180 <= point["x"] <= 180 and -90 <= point["y"] <= 90)):
                raise InvalidData("Government feature returned an invalid observed WGS84 point.")
            code = row.get(layer["code_field"])
            if integral(code):
                code = str(int(code))
            records.append({"source_id": SOURCE, "record_id": f"{layer['layer_id']}-{row['OBJECTID']}",
                            "source_url": meta["url"], "kind": layer["category"], "name": row[layer["name_field"]],
                            "official_code": code if isinstance(code, str) else "", "declared_ward": declaration,
                            "locality": row.get(layer["locality_field"]) or "",
                            "observed_on": datetime.now(timezone.utc).date().isoformat(),
                            "geometry": {"type": "Point", "coordinates": [point["x"], point["y"]]} if point else None,
                            "attribution": "Bihar GIS service catalogue"})
    return meta, records
