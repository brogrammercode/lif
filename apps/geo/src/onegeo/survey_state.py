"""Local, versioned survey queue, field intake, reviewer actions and targeted recovery."""

import ctypes
from ctypes import wintypes
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from statistics import median

from boundary_policy import SourceBlocked
from identity_state import read_revision
from location_evidence import distance
from names import comparison_key
from spatial_rules import coordinate
from spatial_state import evaluate, make_row, read_scope, verify as verify_spatial
from storage import (InvalidData, atomic_json, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from survey_input import INPUT, checked_row, public_text, read_input, utc
from survey_queue import CASE, generate
from taxonomy_store import current as taxonomy_current
from ward_state import fingerprint


ROSTER = ("ulb", "ward", "actor", "principal", "role", "expires_on")
POLICY = ("ulb", "ward", "field_authorized", "catalogue_allowed", "pickup_allowed",
          "independent_sample_authorized", "evidence", "expires_on")
OBS = (*INPUT, "source_sha256", "payload_hash", "validation", "normalized_longitude", "normalized_latitude",
       "result", "reviewer", "mapped_category", "reviewed_evidence")
INTAKE = ("source_sha256", "row", "observation_id", "status", "reason")
EVENT = ("event_id", "action", "case_ids", "actor", "recorded_at", "evidence_id", "reason", "before", "after")
DIFF = ("entity_id", "field", "before", "after")
STATE = {"cases.csv": CASE, "observations.csv": OBS, "intake.csv": INTAKE, "events.csv": EVENT, "diff.csv": DIFF}
EXPORT = {"operating_sheet.csv": CASE, "observation_template.csv": INPUT}
ACTIVE = {"PENDING", "ASSIGNED", "SUBMITTED", "DEFERRED"}
STRUCTURAL = {"merge", "split", "retire"}


def verify(bundle):
    bundle = local_path(bundle)
    kind = read_json(bundle / "manifest.json").get("kind")
    if kind not in {"survey-export", "survey-revision"}:
        raise InvalidData("Unknown survey artifact.")
    schemas = EXPORT if kind == "survey-export" else STATE
    manifest = verify_directory(bundle, schemas, kind)
    tables = {name: read_csv(bundle / name, schema) for name, schema in schemas.items()}
    revision = fingerprint([kind, manifest["contract"], tables])
    if revision != bundle.name or revision != manifest["revision"]:
        raise InvalidData("Survey artifact revision does not match its contents.")
    return manifest, tables


def save(target, kind, contract, tables):
    revision = fingerprint([kind, contract, tables])
    bundle = target / revision
    if not bundle.exists():
        with staged_directory(bundle) as stage:
            schemas = EXPORT if kind == "survey-export" else STATE
            for name, schema in schemas.items():
                write_csv(stage / name, schema, tables[name])
            write_json(stage / "manifest.json", {"schema": 1, "kind": kind, "revision": revision, "contract": contract,
                       "files": {name: manifest_file(stage / name, csv_file=True) for name in schemas}})
    verify(bundle)
    return revision, str(bundle)


def roster(config, scope):
    rows = [row for row in read_csv(config / "survey_roles.csv", ROSTER) if (row["ulb"], row["ward"]) == scope]
    actors, principals = {}, set()
    for row in rows:
        actor = safe_id(row["actor"])
        principal = row["principal"].casefold()
        if date.fromisoformat(row["expires_on"]) < date.today():
            continue
        if (actor in actors or not principal or principal in principals
                or row["role"] not in {"OWNER", "SURVEYOR", "REVIEWER"}):
            raise InvalidData("Survey roster requires distinct active actors and Windows principals.")
        actors[actor] = row
        principals.add(principal)
    return actors


def local_principal():
    # GetUserNameW reads the Windows security context rather than environment variables.
    size = wintypes.DWORD(257)
    buffer = ctypes.create_unicode_buffer(size.value)
    if not ctypes.windll.advapi32.GetUserNameW(buffer, ctypes.byref(size)):
        raise SourceBlocked("Cannot identify the local Windows account.")
    return buffer.value


def authorize_actor(rows, actor, role):
    account = rows.get(actor)
    if account is None or account["role"] != role or account["principal"].casefold() != local_principal().casefold():
        raise SourceBlocked(f"An active scoped {role} on the current local account is required.")
    return actor


def field_policy(config, scope, required=True):
    rows = [row for row in read_csv(config / "survey_policy.csv", POLICY) if (row["ulb"], row["ward"]) == scope]
    if len(rows) > 1:
        raise InvalidData("Survey permission is ambiguous.")
    if rows:
        row = rows[0]
        if any(row[field] not in {"YES", "NO"} for field in POLICY[2:6]):
            raise InvalidData("Survey permission flags must be YES or NO.")
        if row["field_authorized"] == "YES" and row["evidence"] and date.fromisoformat(row["expires_on"]) >= date.today():
            safe_id(row["evidence"])
            return {field: row[field] == "YES" for field in POLICY[2:6]} | {"evidence": row["evidence"]}
    if required:
        raise SourceBlocked("Q52 field agreement and an active scoped survey policy are required.")
    return {}


def ordered(cases):
    return sorted(cases, key=lambda row: (-int(row["priority"]), row["locality"], row["case_id"]))


def selected(cases, ids):
    if len(ids) != len(set(ids)) or any(key not in cases for key in ids):
        raise InvalidData("Select distinct known case IDs from this ward.")
    return [cases[key] for key in ids]


def event(tables, action, cases, actor, evidence, reason, before):
    stamp = datetime.now(timezone.utc).isoformat()
    values = dict(action=action, case_ids="|".join(row["case_id"] for row in cases), actor=actor, recorded_at=stamp,
                  evidence_id=evidence, reason=reason, before="|".join(before), after="|".join(row["state"] for row in cases))
    tables["events.csv"].append(make_row(EVENT, event_id=fingerprint(values), **values))


def intake(root, config, contract, tables, cases, args, actor, policy):
    spatial, _ = verify_spatial(Path(contract["base_spatial"]), config, root)
    spec = spatial["contract"]
    scope = read_scope(root, config, args.ulb, args.ward, spec["options"])
    _, identity = read_revision(Path(spec["identity_bundle"]), config)
    aliases = {(row["entity_id"], comparison_key(row["value"])) for row in identity["aliases.csv"]
               if row["kind"] in {"OBSERVED_ALIAS", "SOURCE_NAME"}}
    taxonomy = {row["category"] for row in taxonomy_current(root, config)[1]["categories"]}
    originals = {row["observation_id"]: row for row in tables["observations.csv"]}
    results = []
    for index, row in enumerate(read_input(args.file, args.format, args.sha256), 1):
        identifier, message, status = "", "", "REJECTED"
        try:
            if row is None:
                raise InvalidData("Malformed or unsupported observation geometry or fields.")
            lon, lat = checked_row(row)
            identifier = row["observation_id"]
            key = fingerprint(row)
            if identifier in originals:
                if originals[identifier]["payload_hash"] != key:
                    raise InvalidData("Observation ID already has different immutable evidence.")
                if row["operator"] != actor:
                    raise InvalidData("Observation operator differs from the signed-in local actor.")
                status, message = "DUPLICATE", "Identical observation already preserved."
            else:
                case = cases.get(row["case_id"])
                if (case is None or case["entity_id"] != row["entity_id"] or case["assignee"] != actor
                        or case["state"] not in {"ASSIGNED", "SUBMITTED"} or row["operator"] != actor):
                    raise InvalidData("Unknown case/entity or observation outside your active assignments.")
                if row["sample_of"]:
                    baseline = originals.get(row["sample_of"])
                    if (not policy["independent_sample_authorized"] or baseline is None
                            or baseline["result"] not in {"ACCEPTED", "APPLIED"} or baseline["operator"] == actor
                            or baseline["entity_id"] != row["entity_id"] or baseline["role"] != row["role"]):
                        raise InvalidData("Independent sample lacks team agreement or a comparable independent baseline.")
                hit = scope.point(lon, lat)
                if hit["status"] == "AXIS_ORDER_SUSPECT":
                    raise InvalidData("Reported coordinate axes appear reversed for the pinned ward.")
                issues = []
                if hit["status"] != "INSIDE" or hit["distance_band"]:
                    issues.append(hit["status"] if hit["status"] != "INSIDE" else "NEAR_BORDER")
                if (comparison_key(row["observed_name"]) != comparison_key(case["name"])
                        and (case["entity_id"], comparison_key(row["observed_name"])) not in aliases):
                    issues.append("NAME_CONFLICT")
                category = row["observed_type"].strip().upper()
                if category not in taxonomy or category == "UNKNOWN" or case["category"] not in {category, "UNKNOWN"}:
                    issues.append("TYPE_CONFLICT")
                if ((datetime.now(timezone.utc) - utc(row["observed_at"])).days > 180
                        or row["observed_status"] in {"NOT_OBSERVED", "UNKNOWN"}):
                    issues.append("OBSERVATION_UNCONFIRMED")
                status, message = ("HELD", "|".join(issues)) if issues else ("SUBMITTED", "ELIGIBLE_FOR_REVIEW")
                saved = make_row(OBS, **row, source_sha256=args.sha256, payload_hash=key, validation=message,
                                 normalized_longitude=lon, normalized_latitude=lat, result=status, mapped_category=category)
                tables["observations.csv"].append(saved)
                originals[identifier] = saved
                case["state"] = "SUBMITTED"
        except (ValueError, TypeError, OverflowError) as error:
            message = str(error) if isinstance(error, InvalidData) and not str(error).startswith("Invalid identifier:") else (
                "Invalid measurement, identifier or timestamp.")
        results.append(make_row(INTAKE, source_sha256=args.sha256, row=index, observation_id=identifier,
                                status=status, reason=message))
    seen = {tuple(row.values()) for row in tables["intake.csv"]}
    tables["intake.csv"].extend(row for row in results if tuple(row.values()) not in seen)
    return results


def decide(tables, cases, args, actor):
    rows = selected(cases, args.case)
    decision = args.decision if args.action == "decide" else "reopen"
    if (not rows or decision not in STRUCTURAL | {"accept", "reject", "defer", "reopen"}
            or len(rows) != 1 and decision != "merge" or not args.reason or not args.evidence_id):
        raise InvalidData("Select case IDs, a decision, an evidence ID and a review reason.")
    evidence = safe_id(args.evidence_id)
    reason = public_text(args.reason)
    before = [row["state"] for row in rows]
    row = rows[0]
    observations = tables["observations.csv"]
    observation = next((item for item in observations if item["observation_id"] == args.observation_id), None)
    if decision in STRUCTURAL | {"reopen"}:
        if evidence not in {item["source_evidence"] for item in rows} and not any(
                item["case_id"] in args.case and evidence in {item["reviewed_evidence"], item["evidence_id"], item["observation_id"]}
                for item in observations):
            raise InvalidData("Decision evidence must belong to the selected case.")
        if decision in {"merge", "split", "retire"} and (any(item["state"] not in ACTIVE for item in rows) or any(
                item["case_id"] in args.case and item["result"] in {"SUBMITTED", "HELD", "ACCEPTED"}
                for item in observations)):
            raise InvalidData("Resolve submitted observations before a structural case decision.")
    if decision == "merge":
        if len(rows) < 2 or len({item["entity_id"] for item in rows}) != 1:
            raise InvalidData("Merge distinct cases for the same entity. Cross-entity identity belongs in resolution review.")
        row["reasons"] = "|".join(sorted({reason for item in rows for reason in item["reasons"].split("|")}))
        for peer in rows[1:]:
            peer.update(state="MERGED", related_case=row["case_id"])
    elif decision == "split":
        reasons = row["reasons"].split("|")
        if len(reasons) < 2:
            raise InvalidData("Split requires multiple independent case reasons.")
        row["state"] = "SPLIT"
        for child_reason in reasons:
            key = fingerprint([row["case_id"], child_reason, len(tables["events.csv"])])
            child = dict(row, case_id=key, state="PENDING", reasons=child_reason, assignee="", related_case=row["case_id"])
            cases[key] = child
            rows.append(child)
            before.append("")
    elif decision == "retire":
        row["state"] = "RETIRED"
    elif decision == "reopen":
        if row["state"] not in {"REJECTED", "DEFERRED", "RETIRED", "APPLIED", "ACCEPTED"}:
            raise InvalidData("Only individually resolved cases can be reopened.")
        if row["state"] == "ACCEPTED":
            for item in observations:
                if item["case_id"] == row["case_id"] and item["result"] == "ACCEPTED":
                    item["result"] = "REOPENED"
        row.update(state="PENDING", assignee="")
    else:
        if (row["state"] not in ACTIVE or observation is None or observation["case_id"] != row["case_id"]
                or observation["operator"] == actor or observation["result"] not in {"HELD", "SUBMITTED", "DEFERRED"}
                or evidence not in {observation["evidence_id"], observation["observation_id"]}):
            raise InvalidData("A different reviewer and scoped pending observation evidence are required.")
        if decision == "accept" and observation["validation"] != "ELIGIBLE_FOR_REVIEW":
            raise InvalidData("Held observations require new evidence and cannot be accepted as submitted.")
        result = {"accept": "ACCEPTED", "reject": "REJECTED", "defer": "DEFERRED"}[decision]
        observation.update(result=result, reviewer=actor, reviewed_evidence=evidence)
        row["state"] = ("SUBMITTED" if any(item["case_id"] == row["case_id"] and item["result"] in {"SUBMITTED", "HELD"}
                        for item in observations) else "ACCEPTED" if any(item["case_id"] == row["case_id"]
                        and item["result"] == "ACCEPTED" for item in observations) else result)
    event(tables, decision.upper(), rows, actor, evidence, reason, before)


def apply(root, config, contract, tables, cases, ids, policy, actor):
    old, earlier = verify_spatial(Path(contract["current_spatial"]), config, root)
    eligible = selected(cases, ids) if ids else [row for row in cases.values() if row["state"] == "ACCEPTED"]
    if not eligible or any(row["state"] != "ACCEPTED" for row in eligible):
        raise InvalidData("Select accepted cases for targeted recovery.")
    selected_ids = {row["case_id"] for row in eligible}
    new = [row for row in tables["observations.csv"] if row["case_id"] in selected_ids and row["result"] == "ACCEPTED"]
    evidence = [dict(row, catalogue_policy=policy["catalogue_allowed"], pickup_policy=policy["pickup_allowed"])
                for row in tables["observations.csv"] if ((row["result"] == "APPLIED") or row in new) and not row["sample_of"]]
    if not new:
        raise InvalidData("No accepted observations to apply.")
    pinned = old["contract"]
    result = evaluate(root, config, Path(pinned["identity_bundle"]), pinned["options"], survey=evidence,
                      decision_hash=fingerprint([policy, evidence]))
    _, refreshed = verify_spatial(Path(result["bundle"]), config, root)
    by_id = {row["entity_id"]: row for row in earlier["ward_assignments.csv"]}
    affected = {row["entity_id"] for row in eligible}
    for row in refreshed["ward_assignments.csv"]:
        changes = [key for key in row if row[key] != by_id[row["entity_id"]][key]]
        if changes and row["entity_id"] not in affected:
            raise InvalidData("Recovery would alter an unrelated entity. Reconcile the base scope first.")
        tables["diff.csv"].extend(make_row(DIFF, entity_id=row["entity_id"], field=key,
                                  before=by_id[row["entity_id"]][key], after=row[key]) for key in changes)
    before_access = {row["access_id"]: row for row in earlier["access_points.csv"]}
    after_access = {row["access_id"]: row for row in refreshed["access_points.csv"]}
    for key in sorted(before_access.keys() | after_access.keys()):
        before = before_access.get(key, {})
        after = after_access.get(key, {})
        entity = (after or before)["entity_id"]
        for field in sorted(before.keys() | after.keys()):
            if before.get(field, "") != after.get(field, ""):
                if entity not in affected:
                    raise InvalidData("Recovery would alter an unrelated access point.")
                tables["diff.csv"].append(make_row(DIFF, entity_id=entity, field=f"access/{key}/{field}",
                                                  before=before.get(field), after=after.get(field)))
    for row in new:
        row["result"] = "APPLIED"
    for row in eligible:
        row["state"] = "APPLIED"
    event(tables, "APPLY", eligible, actor, result["revision"], "Reviewed evidence applied", ["ACCEPTED"] * len(eligible))
    contract["current_spatial"] = result["bundle"]
    return result


def sample(tables, policy, fixture):
    by_id = {row["observation_id"]: row for row in tables["observations.csv"]}
    records = []
    if not fixture and policy.get("independent_sample_authorized"):
        for row in by_id.values():
            baseline = by_id.get(row["sample_of"])
            if (baseline and row["result"] in {"ACCEPTED", "APPLIED"} and baseline["result"] in {"ACCEPTED", "APPLIED"}
                    and row["observed_status"] == baseline["observed_status"] == "OPEN"
                    and row["operator"] != baseline["operator"] and row["reviewer"] not in {row["operator"], baseline["operator"]}
                    and row["accuracy_m"] and baseline["accuracy_m"] and row["evidence_id"] and baseline["evidence_id"]):
                coordinates = [coordinate(item["longitude"], item["latitude"], item["crs"], item["axes"])
                               for item in (row, baseline)]
                records.append({"entity_id": row["entity_id"], "role": row["role"], "sample": row["observation_id"],
                                "baseline": baseline["observation_id"], "sample_device_m": float(row["accuracy_m"]),
                                "baseline_device_m": float(baseline["accuracy_m"]), "reviewer": row["reviewer"],
                                "horizontal_separation_m": round(distance(*coordinates), 3)})
    return ({"outcome": "INDEPENDENT_COMPARISONS", "count": len(records), "observations": records,
             "median_horizontal_separation_m": median(row["horizontal_separation_m"] for row in records)} if records else
            {"outcome": "UNMEASURED", "count": 0, "reason": "No approved independent comparable ground observations."})


def rollback(root, config, folder, contract, tables, parent, args, actor):
    if not args.revision or not args.reason:
        raise InvalidData("Rollback requires --revision and a review reason.")
    target = safe_id(args.revision)
    cursor = contract["parent"]
    while cursor:
        archive, archived_tables = verify(folder / "revisions" / safe_id(cursor))
        if cursor == target:
            break
        cursor = archive["contract"]["parent"]
    else:
        raise InvalidData("Target revision is not an ancestor of the current survey.")
    restored = archive["contract"]
    verify_spatial(Path(restored["current_spatial"]), config, root)
    # Historical submission IDs stay reserved after rollback to prevent evidence replacement.
    existing = {row["observation_id"] for row in archived_tables["observations.csv"]}
    archived_tables["observations.csv"].extend(dict(row, result="ROLLED_BACK") for row in tables["observations.csv"]
                                               if row["observation_id"] not in existing)
    for table in ("events.csv", "intake.csv", "diff.csv"):
        archived_tables[table] = list(tables[table])
    event(archived_tables, "ROLLBACK", [], actor, target, public_text(args.reason), [parent, target])
    return restored, archived_tables


def dispatch(root, config, args):
    scope = safe_id(args.ulb), safe_id(args.ward)
    folder = root / "state" / Path(*scope) / ("survey_fixture" if args.fixture else "survey_live")
    head = folder / "HEAD.json"
    action = args.action
    if action == "sample" and not head.exists():
        return sample({"observations.csv": []}, {}, args.fixture)
    with ward_lock(folder / ".survey.lock"):
        parent = read_json(head)["revision"] if head.exists() else ""
        if action == "plan":
            if args.spatial_bundle is None:
                raise InvalidData("Survey planning requires --spatial-bundle.")
            bundle = local_path(args.spatial_bundle)
            manifest, cases = generate(root, config, bundle)
            spec = manifest["contract"]
            if (spec["ulb"], spec["ward"]) != scope or spec["options"]["fixture"] is not args.fixture:
                raise InvalidData("Spatial and survey evidence scopes differ.")
            if parent:
                prior, old = verify(folder / "revisions" / safe_id(parent))
                if prior["contract"]["base_spatial"] == str(bundle):
                    return {"outcome": "SURVEY_ALREADY_PLANNED", "revision": parent, "cases": len(old["cases.csv"])}
                if args.expected != parent or any(old[name] for name in ("observations.csv", "intake.csv", "events.csv")):
                    raise InvalidData("Refreshing an untouched plan requires its current --expected revision.")
            tables = {name: [] for name in STATE}
            contract = {"base_spatial": str(bundle), "current_spatial": str(bundle), "scope": list(scope),
                        "fixture": args.fixture}
            extra = {}
        else:
            if not parent:
                raise InvalidData("Plan the ward survey first.")
            manifest, tables = verify(folder / "revisions" / safe_id(parent))
            contract = manifest["contract"]
            if contract["scope"] != list(scope) or contract["fixture"] is not args.fixture:
                raise InvalidData("Survey revision belongs to a different scope.")
            cases = {row["case_id"]: row for row in tables["cases.csv"]}
            if action in {"list", "inspect", "export", "sample"}:
                verify_spatial(Path(contract["current_spatial"]), config, root)
                chosen = selected(cases, args.case) if args.case else ordered(cases.values())
                if action == "sample":
                    return sample(tables, field_policy(config, scope, required=False), args.fixture)
                if action == "inspect":
                    if len(chosen) != 1 or not args.case:
                        raise InvalidData("Inspect requires exactly one --case.")
                    return {"revision": parent, "case": chosen[0],
                            "observations": [row for row in tables["observations.csv"] if row["case_id"] in args.case],
                            "events": [row for row in tables["events.csv"] if args.case[0] in row["case_ids"].split("|")]}
                if action == "list":
                    return {"revision": parent, "cases": chosen}
                if args.assignee:
                    authorize_actor(roster(config, scope), args.actor, "OWNER")
                    field_policy(config, scope)
                    chosen = [row for row in chosen if row["assignee"] == args.assignee and row["state"] in ACTIVE]
                    if not chosen:
                        raise InvalidData("No active matching assignments for this surveyor.")
                else:
                    chosen = [row for row in chosen if not row["assignee"] and row["state"] == "PENDING"]
                chosen.sort(key=lambda row: (row["locality"], -int(row["priority"]), row["case_id"]))
                export = {"operating_sheet.csv": chosen, "observation_template.csv": []}
                revision, bundle = save(root / "output" / "survey" / Path(*scope),
                                        "survey-export", {"parent": parent, "assignee": args.assignee or "",
                                        "fixture": args.fixture}, export)
                return {"outcome": "ASSIGNED_SHEET" if args.assignee else "PLANNING_SHEET", "bundle": bundle,
                        "revision": revision, "cases": len(chosen)}
            if args.expected != parent:
                raise InvalidData("Supply the current --expected revision to prevent overwriting another review.")
            roles = roster(config, scope)
            role = "SURVEYOR" if action == "import" else "REVIEWER" if action in {"decide", "reopen"} else "OWNER"
            actor = authorize_actor(roles, args.actor, role)
            policy = field_policy(config, scope) if action in {"assign", "import", "apply"} or (
                action == "decide" and args.decision == "accept") else {}
            extra = {}
            if action in {"assign", "priority"}:
                chosen = selected(cases, args.case)
                if not chosen or not args.reason or any(row["state"] not in ACTIVE for row in chosen):
                    raise InvalidData("Select open cases and supply an owner reason.")
                reason = public_text(args.reason)
                before = [row["state"] for row in chosen]
                if action == "assign":
                    if roles.get(args.assignee, {}).get("role") != "SURVEYOR" or any(row["state"] == "SUBMITTED" for row in chosen):
                        raise InvalidData("Assign only to an active surveyor when no intake is awaiting review.")
                    for row in chosen:
                        row.update(assignee=args.assignee, state="ASSIGNED")
                else:
                    if args.priority is None or not 0 <= args.priority <= 999:
                        raise InvalidData("Set an owner priority between 0 and 999.")
                    for row in chosen:
                        row.update(priority=str(args.priority), priority_reason=f"Owner {actor} override: {reason}")
                event(tables, action.upper(), chosen, actor, policy.get("evidence", ""), reason, before)
            elif action == "import":
                if args.file is None or not args.format or not args.sha256:
                    raise InvalidData("Observation import requires --file, --format and --sha256.")
                extra["intake"] = intake(root, config, contract, tables, cases, args, actor, policy)
                if args.dry_run:
                    return {"outcome": "DRY_RUN", "revision": parent, **extra}
            elif action in {"decide", "reopen"}:
                decide(tables, cases, args, actor)
            elif action == "apply":
                extra["spatial"] = apply(root, config, contract, tables, cases, args.case, policy, actor)
            elif action == "rollback":
                contract, tables = rollback(root, config, folder, contract, tables, parent, args, actor)
                cases = {row["case_id"]: row for row in tables["cases.csv"]}
        tables["cases.csv"] = ordered(cases.values())
        contract["parent"] = parent
        revision, bundle = save(folder / "revisions", "survey-revision", contract, tables)
        atomic_json(head, {"revision": revision})
        return {"outcome": "SURVEY_REVISION_SAVED", "revision": revision, "bundle": bundle, "cases": len(cases),
                "states": dict(Counter(row["state"] for row in cases.values())), **extra}
