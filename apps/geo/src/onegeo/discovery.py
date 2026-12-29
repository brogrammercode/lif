"""Locality discovery orchestration and independent fallback coverage."""

from arcgis import ward_extent
from boundary_analysis import registered_geometry
from boundary_policy import SourceBlocked
from civic_documents import DOCUMENT_FIELDS, parse_document, read_document
from government import SOURCE as GOVERNMENT, collect, layer_row, layer_rows
from locality_graph import assemble, commit_graph
from named_osm import SOURCE as OSM, scan
from overture_candidates import verify_overture
from registry import ward_rows
from source_policy import authorize, https_url
from storage import InvalidData, digest, read_csv, safe_id, ward_lock


INPUTS = ("ulb_code", "ward_no", "extract_name", "publisher_md5", "sha256", "source_id", "overture_revision")


def configured_input(root, config, ulb, ward):
    matches = [row for row in read_csv(config / "discovery_inputs.csv", INPUTS)
               if (row["ulb_code"], row["ward_no"]) == (ulb, ward)]
    if len(matches) != 1:
        raise SourceBlocked("No dated licensed extract is pinned for this ward.")
    entry = matches[0]
    filename = entry["extract_name"]
    if "/" in filename or "\\" in filename or entry["source_id"] != OSM:
        raise InvalidData("Discovery input registration is invalid.")
    path = root / "source_scratch" / filename
    if not path.is_file():
        from distribution import verify_regional

        path = verify_regional(root, config, OSM, "named_features", entry["sha256"]) or path
    return path, entry


def discover(root, config, client, ulb, ward, *, boundary_revision=None, layers=()):
    if client is None:
        raise SourceBlocked("Independent discovery requires the official reference scope check.")
    if not any((row["ulb_code"], row["ward_no"]) == (ulb, ward) for row in ward_rows(config)):
        raise InvalidData("Discovery needs one registered ward.")
    with ward_lock(root / "work" / safe_id(ulb) / safe_id(ward) / ".discovery.lock"):
        return collect_graph(root, config, client, ulb, ward, boundary_revision, layers)


def overture_evidence(root, config, ulb, ward, revision, scope):
    source = "overture_places"
    if not revision:
        return {"source": source, "status": "NO_PINNED_EXTRACT"}
    bundle = root / "output" / "overture_candidates" / ulb / ward / safe_id(revision)
    if not bundle.is_dir():
        return {"source": source, "status": "PINNED_EXTRACT_ABSENT"}
    try:
        authorize(source, "poi", "process", config=config)
        authorize(source, "poi", "export", config=config, purpose="reference")
    except SourceBlocked:
        return {"source": source, "status": "POLICY_DENIED"}
    manifest, rows = verify_overture(bundle)
    if manifest["scope"].get("attributes") != scope["attributes"] or manifest["scope"].get("bbox") != scope["bbox"]:
        return {"source": source, "status": "SOURCE_SCOPE_CHANGED"}
    return {"source": source, "status": "LICENSED_EXISTING_CANDIDATES_VERIFIED", "count": len(rows),
            "source_snapshot": manifest["source_snapshot"], "bundle_revision": revision,
            "manifest_sha256": digest(bundle / "manifest.json"), "import_ready": 0}


def collect_graph(root, config, client, ulb, ward, boundary_revision, layers):
    path, input_row = configured_input(root, config, ulb, ward)
    authorize(OSM, "named_features", "acquire", config=config)
    if not path.is_file():
        raise SourceBlocked("The pinned dated extract is absent from the managed source folder.")
    if digest(path) != input_row["sha256"]:
        raise InvalidData("The managed extract differs from its pinned SHA-256.")
    scope = ward_extent(ulb, ward)
    boundary = registered_geometry(root, config, ulb, ward, boundary_revision) if boundary_revision else None
    records, relations, osm = scan(root, config, path, input_row["publisher_md5"], scope["bbox"])
    if osm["sha256"] != input_row["sha256"]:
        raise InvalidData("The managed extract changed before the discovery scan.")
    coverage = [{"source": GOVERNMENT, "layer": row["layer_id"], "status": row["collection_status"]}
                for row in layer_rows(config)]
    coverage += [osm, {"source": "bihar_sec", "status": "POLLING_DOCUMENT_REUSE_UNVERIFIED"},
                 {"source": "bihar_sec_form6", "status": "REFERENCE_ONLY_USE_BROWSER_OR_BOUNDARY_REFERENCES"},
                 {"source": "public_works", "status": "NO_ELIGIBLE_DOCUMENT_VERIFIED"},
                 {"source": "google_maps", "status": "NO_COLLECTION"}]
    coverage.append(overture_evidence(root, config, ulb, ward, input_row["overture_revision"], scope))
    policies = [(OSM, "named_features")]
    seen_documents = set()
    for row in read_csv(config / "civic_documents.csv", DOCUMENT_FIELDS):
        document_id = safe_id(row["document_id"])
        if document_id in seen_documents:
            raise InvalidData("Civic document ID is duplicated.")
        seen_documents.add(document_id)
        if (row["ulb_code"], row["ward_no"]) != (ulb, ward):
            continue
        name = row["filename"]
        if not name or name in {".", ".."} or any(character in name for character in (":", "/", "\\")):
            raise InvalidData("Civic document must name a file in the managed incoming area.")
        rule = authorize(row["source_id"], row["field"], "acquire", config=config)
        if https_url(rule["evidence_url"]).hostname != https_url(row["url"]).hostname:
            raise InvalidData("Civic document origin disagrees with approved source evidence.")
        body, rule = read_document(root / "incoming" / "civic_documents" / name, config,
                                   source=row["source_id"], field=row["field"], checksum=row["sha256"])
        items, links, report = parse_document(body, ulb=ulb, ward=ward, source=row["source_id"], field=row["field"],
                                              document_format=row["format"], source_url=row["url"],
                                              evidence_date=row["observed_on"], effective_on=row["effective_on"],
                                              attribution=rule["attribution"])
        records.extend(items)
        relations.extend(links)
        policies.append((row["source_id"], row["field"]))
        coverage.append({"source": row["source_id"], "document_id": document_id, "sha256": row["sha256"], **report})
    for key in sorted(set(layers)):
        layer = layer_row(config, key)
        metadata, items = collect(client, layer, ulb, ward)
        records.extend(items)
        coverage.append({"source": GOVERNMENT, "layer": key, "status": "FEATURES_VERIFIED",
                         "schema_sha256": metadata["schema_sha256"], "count": len(items)})
    if layers:
        policies.append((GOVERNMENT, "institution"))
    graph = assemble(records, ulb=ulb, ward=ward, extent=scope["bbox"], boundary=boundary,
                     explicit_relations=relations)
    return commit_graph(root, config, graph, {"ulb": ulb, "ward": ward, "boundary_revision": boundary_revision,
                                             "scope": scope, "policies": policies, "coverage": coverage})
