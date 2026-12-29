"""Immutable, scoped identity state, evidence lineage and reversible review actions."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from uuid import UUID, uuid5

from boundary import parse_boundary, read_boundary
from boundary_analysis import registered_geometry
from boundary_policy import SourceBlocked
from entity_match import RULE, branch_key, cluster, evaluate, source_key
from identity_input import FIELDS, fixture, licensed, normalize, policy_for
from identity_recovery import RECOVERY, open_search, recovery_rows
from location_evidence import ACTUAL_ROLES, distance, lifecycle, select_point
from names import clean
from storage import (InvalidData, atomic_json, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from taxonomy_store import Rules, current as taxonomy_current
from ward_state import fingerprint


ENTITIES = ("entity_id", "anchor_observation_id", "name", "category", "address", "locality", "status",
            "longitude", "latitude", "location_status", "lifecycle", "name_evidence", "category_evidence",
            "address_evidence", "point_evidence", "lifecycle_evidence", "import_ready")
MEMBERS = ("observation_id", "entity_id")
ALIASES = ("entity_id", "observation_id", "namespace", "value", "kind", "evidence")
LINKS = ("entity_id", "observation_id", "kind", "value", "evidence", "coordinate_assignment")
POINTS = ("observation_id", "entity_id", "role", "longitude", "latitude", "accuracy_m", "status",
          "selected", "code_bbox", "evidence")
PAIRS = ("left", "right", "rule", "score", "result", "contradictions", "same_source_id", "name_similarity",
         "observed_alias_match", "address_match", "locality_match", "lane_match", "category_match",
         "independent_sources", "distance_m")
REDIRECTS = ("archived_id", "entity_id", "reason")
REJECTIONS = ("observation_id", "row", "reason")
TYPES = ("observation_id", "source_id", "raw_types", "category", "labels", "unknown", "ambiguous", "status")
SEPARATIONS = ("left", "right")
FILES = {"entities.csv": ENTITIES, "observations.csv": FIELDS, "members.csv": MEMBERS, "aliases.csv": ALIASES,
         "point_candidates.csv": POINTS, "decisions.csv": PAIRS, "redirects.csv": REDIRECTS,
         "input_rejections.csv": REJECTIONS, "type_review.csv": TYPES, "recovery.csv": RECOVERY,
         "separations.csv": SEPARATIONS, "address_links.csv": LINKS}
LEGACY_FILES = {**FILES, "recovery.csv": RECOVERY[:-2]}
NS = UUID("19eff7e0-2bd9-4cdb-b115-533cfbb15664")
RULE_FILES = ("entity_match.py", "identity_input.py", "identity_recovery.py", "identity_state.py",
              "location_evidence.py", "names.py", "taxonomy_store.py")


def rule_revision():
    return fingerprint({name: digest(Path(__file__).parent / name) for name in RULE_FILES})


def folder(root, ulb, ward, synthetic):
    return local_path(root / "state" / safe_id(ulb) / safe_id(ward) /
                      ("identity_fixture" if synthetic else "identity_review"))


def strings(row):
    return {key: (json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (list, dict, tuple))
                  else "" if value is None else str(value)) for key, value in row.items()}


def schema_for(contract):
    return FILES if contract.get("audit_schema") == 2 else LEGACY_FILES


def revision_key(contract, tables, stats):
    contents = {"contract": contract, "tables": tables}
    if contract.get("audit_schema") == 2:
        contents["stats"] = stats
    return fingerprint(contents)


def read_revision(target, config):
    header = read_json(target / "manifest.json")
    schemas = schema_for(header.get("contract", {}))
    manifest = verify_directory(target, schemas, "identity-revision")
    contract = manifest["contract"]
    tables = {name: read_csv(target / name, schema) for name, schema in schemas.items()}
    if (manifest["revision"] != revision_key(contract, tables, manifest["stats"])
            or target.name != manifest["revision"]):
        raise InvalidData("Identity revision content or lineage changed.")
    if not contract["synthetic"]:
        for source in {row["source_id"] for row in tables["observations.csv"]}:
            policy_for(source, config)
    return manifest, tables


def current(base, config):
    pointer = base / "HEAD.json"
    if not pointer.is_file():
        return None, {name: [] for name in FILES}
    key = safe_id(read_json(pointer)["revision"])
    return read_revision(base / "revisions" / key, config)


def stable_ids(groups, records, previous, ulb, ward, synthetic, preferred=None):
    old = {row["entity_id"]: row for row in previous["entities.csv"]}
    membership = {row["observation_id"]: row["entity_id"] for row in previous["members.csv"]}
    pinned = {member: group for group in groups for member in group}
    holds = {entity: pinned[row["anchor_observation_id"]] for entity, row in old.items()
             if row["anchor_observation_id"] in pinned}
    occupied = set(old) | {row["archived_id"] for row in previous["redirects.csv"]}
    result, mapping = {}, {}
    for group in groups:
        prior = sorted(entity for entity, anchor_group in holds.items() if anchor_group == group)
        if prior:
            identity = preferred if preferred in prior else prior[0]
        else:
            identity = str(uuid5(NS, fingerprint([ulb, ward, synthetic, *source_key(records[group[0]])])))
            if identity in occupied or identity in result:
                identity = str(uuid5(NS, fingerprint([identity, group[0]])))
                if identity in occupied or identity in result:
                    raise InvalidData("Identity UUID cannot be assigned uniquely.")
        result[identity] = group
        for key in group:
            mapping[key] = identity
    redirects = {row["archived_id"]: row["entity_id"] for row in previous["redirects.csv"]}
    destinations = defaultdict(set)
    for key, old_id in membership.items():
        if key in mapping:
            destinations[old_id].add(mapping[key])
    for old_id, targets in destinations.items():
        if old_id not in result and len(targets) == 1:
            redirects[old_id] = next(iter(targets))
    for key, destination in list(redirects.items()):
        visited = {key}
        while destination in redirects and destination not in visited:
            visited.add(destination)
            destination = redirects[destination]
        if destination not in result:
            raise InvalidData("Identity redirect no longer resolves.")
        redirects[key] = destination
    return result, [{"archived_id": key, "entity_id": target, "reason": "MERGED_INTO"}
                    for key, target in sorted(redirects.items())]


def relocation_history(records, previous):
    """Carry prior sites forward only when independent, matching refresh evidence proves a move."""
    members = {row["observation_id"]: row["entity_id"] for row in previous["members.csv"]}
    historic = defaultdict(set)
    anchors = {}
    for point in previous["point_candidates.csv"]:
        if point["status"] == "HISTORICAL_POSITION":
            historic[point["entity_id"]].add(point["observation_id"])
    for entity in previous["entities.csv"]:
        if entity["entity_id"] in historic:
            anchors[entity["entity_id"]] = entity["point_evidence"] or entity["anchor_observation_id"]
    source_owners = defaultdict(set)
    past = defaultdict(list)
    for key, owner in members.items():
        if key in records and key not in historic[owner]:
            old = records[key]
            source_owners[source_key(old)].add(owner)
            past[owner].append(old)
    offers = defaultdict(list)
    for key, row in records.items():
        owners = source_owners.get(source_key(row), ())
        if (key in members or row["lifecycle"] != "MOVED" or row["location"]["point"] is None
                or row["coordinate_role"] not in ACTUAL_ROLES or len(owners) != 1):
            continue
        owner = next(iter(owners))
        consistent = [old for old in past[owner] if source_key(old) == source_key(row) and
                      (old["match_names"] & row["match_names"]) and
                      (not branch_key(old) or not branch_key(row) or branch_key(old) == branch_key(row))]
        if consistent and row["observed_on"] > max(item["observed_on"] for item in past[owner]):
            offers[owner].append(row)
    by_id = {row["entity_id"]: row for row in previous["entities.csv"]}
    for entity, candidates in offers.items():
        origin = by_id[entity]
        if not origin["longitude"] or len({row["source_group"] for row in candidates}) < 2:
            continue
        old_point = float(origin["longitude"]), float(origin["latitude"])
        if (any(distance(old_point, row["location"]["point"]) <= 35 for row in candidates)
                or any(evaluate(left, right)["result"] != "STRONG"
                       for index, left in enumerate(candidates) for right in candidates[index + 1:])):
            continue
        candidate_ids = {row["observation_id"] for row in candidates}
        earliest = min(row["observed_on"] for row in candidates)
        if any(row["observed_on"] >= earliest and row["observation_id"] not in candidate_ids
               and source_owners.get(source_key(row)) == {entity} and row["location"]["point"] is not None
               and any(distance(row["location"]["point"], item["location"]["point"]) > 35 for item in candidates)
               for row in records.values()):
            continue
        historic[entity].update(row["observation_id"] for row in past[entity])
        anchors[entity] = min(candidate_ids)
    return {entity: sorted(keys) for entity, keys in historic.items() if keys}, anchors


def status_only_lineage(records, previous):
    members = {row["observation_id"]: row["entity_id"] for row in previous["members.csv"]}
    evidence_by_source = defaultdict(set)
    for key, entity in members.items():
        old = records.get(key)
        if old and (old["longitude"] or old["latitude"] or old["lifecycle"] in ("", "UNKNOWN")):
            evidence_by_source[source_key(old)].add((key, entity))
    result = {}
    for key, row in records.items():
        if (row["longitude"] or row["latitude"]
                or row["lifecycle"] not in {"CLOSED", "TEMPORARILY_CLOSED", "NOT_OBSERVED", "OPEN"}):
            continue
        probable = evidence_by_source.get(source_key(row), ())
        matched = {item for item in probable if item[0] != key and (key not in members or item[1] == members[key])
                   and evaluate(records[item[0]], row)["result"] == "STRONG"}
        if len({entity for _, entity in matched}) == 1:
            result[key] = min(matched)[0]
    return result


def build_tables(records, rejected, old, contract, glossary, search_index, search_plan, *, edit=None):
    bans = {(row["left"], row["right"]) for row in old["separations.csv"]}
    if edit and edit["action"] == "SPLIT":
        bans.update(tuple(sorted((a, b))) for a in edit["selected"] for b in edit["other"])
    elif edit and edit["action"] == "MERGE":
        pairs = [tuple(sorted((a, b))) for a in edit["selected"] for b in edit["other"]]
        if any(evaluate(*[records[key] for key in pair])["result"] != "STRONG" for pair in pairs):
            raise InvalidData("Merge review requires strong evidence and compatibility across both groups.")
        bans.difference_update(pairs)
    historical, location_anchors = relocation_history(records, old)
    old_sites = {key for items in historical.values() for key in items}
    status_only = status_only_lineage(records, old)
    active = {key: value for key, value in records.items() if key not in old_sites and key not in status_only}
    groups, comparisons, holds, capped = cluster(active, prohibited=bans)
    groups = [set(group) for group in groups]
    for identity, sites in sorted(historical.items()):
        active_anchor = location_anchors.get(identity)
        group = next((item for item in groups if active_anchor in item), None)
        for site in sites:
            records[site]["location"] = {**records[site]["location"], "status": "HISTORICAL_POSITION", "point": None}
            if group is not None and not any(tuple(sorted((site, member))) in bans for member in group):
                group.add(site)
            else:
                groups.append({site})
    for evidence_id, anchor in sorted(status_only.items()):
        group = next((item for item in groups if anchor in item), None)
        if group is not None and not any(tuple(sorted((evidence_id, member))) in bans for member in group):
            group.add(evidence_id)
        else:
            groups.append({evidence_id})
    groups = sorted(tuple(sorted(item)) for item in groups)
    by_entity, redirects = stable_ids(groups, records, old, contract["ulb"], contract["ward"], contract["synthetic"],
                                      edit.get("preferred") if edit else None)
    if edit and edit["action"] == "MERGE" and not any(
            set(edit["selected"] + edit["other"]) <= set(group) for group in by_entity.values()):
        raise InvalidData("Reviewed entities remain incompatible with the combined cluster.")
    tables = {name: [] for name in FILES}
    tables["redirects.csv"] = redirects
    tables["input_rejections.csv"] = rejected
    tables["separations.csv"] = [dict(zip(SEPARATIONS, pair, strict=True)) for pair in sorted(bans)]
    tables["observations.csv"] = [{field: records[key][field] for field in FIELDS} for key in sorted(records)]
    held = {tuple(pair) for pair in holds}
    tables["decisions.csv"] = [strings({**row, "result": "CLUSTER_GUARD" if (row["left"], row["right"]) in held
                                                                      else row["result"]}) for row in comparisons]
    ambiguity = {key for row in tables["decisions.csv"] if row["result"] in {"AMBIGUOUS", "CLUSTER_GUARD"}
                 or row["same_source_id"] == "True" and row["result"] == "REJECTED"
                 for key in (row["left"], row["right"])}
    old_entities = {row["entity_id"]: row for row in old["entities.csv"]}
    ambiguous_entities = set()
    for entity, group in sorted(by_entity.items()):
        observations = [records[key] for key in group]
        primary = min(observations, key=lambda row: (-int(row["category"] != "UNKNOWN"), -len(row["display_name"]),
                                                     row["observation_id"]))
        category = min((row for row in observations if row["category"] != "UNKNOWN"),
                       key=lambda row: (row["mapping"]["status"] != "MAPPED", row["observation_id"]), default=primary)
        address = min((row for row in observations if row["address_data"]["comparison"]),
                      key=lambda row: (-len(row["address_data"]["comparison"]), row["observation_id"]), default=None)
        previous = old_entities.get(entity)
        chosen, coordinate_status = select_point(observations)
        life, life_ids = lifecycle(observations, previous, chosen)
        if life == "MOVED" and chosen and chosen["address_data"]["comparison"]:
            address = chosen
        group_ambiguous = bool(set(group) & ambiguity)
        if group_ambiguous:
            ambiguous_entities.add(entity)
        if group_ambiguous:
            chosen = None
            coordinate_status = "IDENTITY_AMBIGUOUS"
        actual = chosen["location"]["point"] if chosen else ("", "")
        row = dict(zip(ENTITIES, (entity, previous["anchor_observation_id"] if previous and
                                 previous["anchor_observation_id"] in group else group[0], primary["display_name"],
                                 category["category"], address["address"] if address else "",
                                 address["locality"] if address else primary["locality"],
                                 "IDENTITY_RESOLVED" if chosen else "REVIEW",
                                 actual[0], actual[1], coordinate_status, life, primary["observation_id"],
                                 category["observation_id"], address["observation_id"] if address else "",
                                 chosen["observation_id"] if chosen else "", life_ids, "NO"), strict=True))
        tables["entities.csv"].append(strings(row))
        for record in observations:
            key = record["observation_id"]
            tables["members.csv"].append({"observation_id": key, "entity_id": entity})
            aliases = [
                (record["source_id"], record["source_record_id"], "SOURCE_ID", record["evidence"]),
                (record["language"], record["name"], "SOURCE_NAME", record["evidence"]),
                *((record["language"], alias["value"], "OBSERVED_ALIAS", alias["evidence"])
                  for alias in record["observed_aliases"]),
            ]
            tables["aliases.csv"].extend(dict(zip(ALIASES, (entity, key, *item), strict=True)) for item in aliases)
            for kind in ("locality", "lane", "postal_code", "district", "branch"):
                value = record["address_data"][kind]
                if value:
                    tables["address_links.csv"].append(dict(zip(LINKS, (entity, key, kind, value,
                                                         record["evidence"], "NO"), strict=True)))
            if record["landmark"]:
                tables["address_links.csv"].append(dict(zip(LINKS, (entity, key, "landmark", record["landmark"],
                                                     record["evidence"], "NO"), strict=True)))
            candidate = record["location"]
            tables["point_candidates.csv"].append(strings(dict(zip(POINTS, (key, entity, record["coordinate_role"],
                record["longitude"], record["latitude"], record["accuracy_m"], candidate["status"],
                "YES" if chosen is record else "NO", candidate["code_bbox"], record["evidence"]), strict=True))))
            mapping = record["mapping"]
            tables["type_review.csv"].append(strings(dict(zip(TYPES, (key, record["source_id"], mapping["raw_types"],
                mapping["category"], mapping["labels"], mapping["unknown"], mapping["ambiguous"], mapping["status"]),
                strict=True))))
    queries, omitted = recovery_rows(tables["entities.csv"], by_entity, records, glossary, search_index,
                                     search_plan, ambiguous_entities)
    tables["recovery.csv"] = queries
    return tables, {"candidate_pairs": len(comparisons), "truncated_blocks": capped, "queries_budget_stopped": omitted}


def scope_geometry(root, config, contract):
    if contract["synthetic"]:
        if not contract["boundary"]:
            return None
        path = local_path(contract["boundary"])
        if digest(path) != contract["boundary_hash"]:
            raise InvalidData("Fixture polygon changed. Start a new fixture review.")
        return parse_boundary(read_boundary(path))
    return registered_geometry(root, config, contract["ulb"], contract["ward"], contract["boundary"]) if contract["boundary"] else None


def commit(base, config, contract, tables, stats):
    schemas = schema_for(contract)
    identity = revision_key(contract, tables, stats)
    target = base / "revisions" / identity
    if not target.is_dir():
        with staged_directory(target) as stage:
            for name, schema in schemas.items():
                write_csv(stage / name, schema, tables[name])
            write_json(stage / "manifest.json", {"kind": "identity-revision", "schema": 1, "revision": identity,
                       "contract": contract, "stats": stats,
                       "files": {name: manifest_file(stage / name, csv_file=True) for name in schemas}})
    manifest, _ = read_revision(target, config)
    atomic_json(base / "HEAD.json", {"revision": identity, "action": contract["action"]})
    return report(target, manifest, tables)


def report(target, manifest, tables):
    entities = tables["entities.csv"]
    return {"outcome": "IDENTITY_REVIEW_SAVED", "revision": manifest["revision"], "bundle": str(target),
            "scope": "FIXTURE" if manifest["contract"]["synthetic"] else
                     "OFFICIAL_REVIEW" if manifest["contract"]["boundary"] else "REFERENCE_ONLY",
            "observations": len(tables["observations.csv"]), "entities": len(entities),
            "merged_memberships": len(tables["observations.csv"]) - len(entities),
            "point_status": dict(Counter(row["location_status"] for row in entities)),
            "decisions": dict(Counter(row["result"] for row in tables["decisions.csv"])),
            "recovery": dict(Counter(row["status"] for row in tables["recovery.csv"])),
            "rejected_inputs": len(tables["input_rejections.csv"]), "import_ready": 0, **manifest["stats"]}


def build(root, config, ulb, ward, *, source, synthetic=False, boundary=None, search_plan=None):
    base = folder(root, ulb, ward, synthetic)
    if synthetic:
        raw, checksum = fixture(local_path(source))
    else:
        paths = sorted({local_path(path) for path in (source if isinstance(source, list) else [source])})
        packages = [licensed(path, config, ulb, ward) for path in paths]
        raw = [row for rows, _ in packages for row in rows]
        if not raw:
            raise SourceBlocked("Selected bundles contain no independent identity observations. Use the original licensed source bundle.")
        hashes = [checksum for _, checksum in packages]
        checksum = hashes[0] if len(hashes) == 1 else fingerprint(sorted(hashes))
    if synthetic and search_plan:
        raise InvalidData("Fixture review cannot use live recovery results.")
    geometry = str(local_path(boundary)) if synthetic and boundary else boundary
    boundary_hash = digest(geometry) if synthetic and geometry else ""
    with ward_lock(base / ".identity.lock"):
        tax_revision, catalog = taxonomy_current(root, config)
        previous, old = current(base, config)
        inputs = {"input_sha256": checksum, "taxonomy_revision": tax_revision, "boundary": geometry,
                  "boundary_hash": boundary_hash, "search_plan": search_plan, "rule": RULE,
                  "rule_revision": rule_revision(), "audit_schema": 2}
        contract = {**inputs, "ulb": ulb, "ward": ward, "synthetic": synthetic, "action": "BUILD",
                    "parent": previous["revision"] if previous else ""}
        shape = scope_geometry(root, config, contract)
        if previous and all(previous["contract"].get(key) == value for key, value in inputs.items()):
            return report(base / "revisions" / previous["revision"], previous, old)
        incoming = {row["observation_id"]: row for row in raw}
        if len(incoming) != len(raw):
            raise InvalidData("Repeated observation identity in source input.")
        combined = {row["observation_id"]: row for row in old["observations.csv"]}
        if any(key in combined and combined[key] != row for key, row in incoming.items()):
            raise InvalidData("Observation IDs are immutable. Assign a new source version ID.")
        combined.update(incoming)
        rules = Rules(catalog)
        records, rejected = normalize(list(combined.values()), rules, config, ward, shape, synthetic=synthetic)
        search_index, ledger = open_search(root, config, search_plan, ulb, ward)
        tables, stats = build_tables(records, rejected, old, contract, rules.glossary, search_index, ledger)
        return commit(base, config, contract, tables, stats)


def edit(root, config, ulb, ward, *, synthetic, action, expected, actor, reason, entity=None,
         other=None, selected=(), revision=None):
    if not clean(actor) or not clean(reason):
        raise InvalidData("Identity review requires a named reviewer and a reason.")
    base = folder(root, ulb, ward, synthetic)
    with ward_lock(base / ".identity.lock"):
        previous, old = current(base, config)
        if not previous or previous["revision"] != expected:
            raise InvalidData("Identity head changed. Inspect the current review before applying a decision.")
        if action == "rollback":
            target = base / "revisions" / safe_id(revision)
            archived, tables = read_revision(target, config)
            contract = {**archived["contract"], "action": "ROLLBACK", "rollback_to": archived["revision"],
                        "parent": expected, "actor": actor, "reason": reason}
            return commit(base, config, contract, tables, archived["stats"])
        members = defaultdict(list)
        for row in old["members.csv"]:
            members[row["entity_id"]].append(row["observation_id"])
        if entity not in members:
            raise InvalidData("Select an existing canonical review ID.")
        if action == "split":
            detached = set(selected)
            existing = set(members[entity])
            if not detached or detached >= existing or not detached <= existing:
                raise InvalidData("Split requires a proper subset of the selected entity's observations.")
            operation = {"action": "SPLIT", "selected": sorted(detached), "other": sorted(existing - detached)}
        else:
            if other == entity or other not in members:
                raise InvalidData("Merge requires two distinct existing review entities.")
            operation = {"action": "MERGE", "selected": members[entity], "other": members[other], "preferred": entity}
        old_contract = previous["contract"]
        tax_revision, catalog = taxonomy_current(root, config)
        if tax_revision != old_contract["taxonomy_revision"] or rule_revision() != old_contract.get("rule_revision"):
            raise InvalidData("Taxonomy or rule revision changed. Refresh identity review before editing clusters.")
        shape = scope_geometry(root, config, old_contract)
        rules = Rules(catalog)
        records, _ = normalize(old["observations.csv"], rules, config, ward, shape, synthetic=synthetic)
        search_index, ledger = open_search(root, config, old_contract["search_plan"], ulb, ward)
        contract = {**old_contract, "action": action.upper(), "parent": expected, "actor": actor,
                    "reason": reason, "review_operation": operation}
        tables, stats = build_tables(records, old["input_rejections.csv"], old, contract,
                                     rules.glossary, search_index, ledger, edit=operation)
        return commit(base, config, contract, tables, stats)


def inspect(root, config, ulb, ward, *, synthetic=False, entity=None):
    base = folder(root, ulb, ward, synthetic)
    manifest, tables = current(base, config)
    if not manifest:
        raise InvalidData("This scope has no saved identity review.")
    result = report(base / "revisions" / manifest["revision"], manifest, tables)
    result["taxonomy_revision"] = manifest["contract"]["taxonomy_revision"]
    if not entity:
        return result
    redirects = {row["archived_id"]: row["entity_id"] for row in tables["redirects.csv"]}
    resolved = redirects.get(entity, entity)
    matches = [row for row in tables["entities.csv"] if row["entity_id"] == resolved]
    if not matches:
        raise InvalidData("Selected identity is not in this revision.")
    ids = {row["observation_id"] for row in tables["members.csv"] if row["entity_id"] == resolved}
    result.update(entity=matches[0], requested_id=entity, resolved_id=resolved,
                  decisions=[row for row in tables["decisions.csv"] if row["left"] in ids or row["right"] in ids],
                  coordinates=[row for row in tables["point_candidates.csv"] if row["entity_id"] == resolved],
                  aliases=[row for row in tables["aliases.csv"] if row["entity_id"] == resolved],
                  address_links=[row for row in tables["address_links.csv"] if row["entity_id"] == resolved],
                  recovery_queries=[row for row in tables["recovery.csv"] if row["entity_id"] == resolved])
    return result
