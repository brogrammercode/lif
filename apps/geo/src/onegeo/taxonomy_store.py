"""Versioned category definitions, provider mappings and local review history."""

from collections import defaultdict

from names import clean
from storage import (InvalidData, atomic_json, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from taxonomy import load_taxonomy, search_key
from ward_state import fingerprint


CATALOG = ("category", "label_en", "label_hi", "roles", "subcategories")
MAP = ("source_id", "raw_type", "category", "subcategory", "priority")
LEGACY_MAP = ("source_id", "raw_type", "category")
GLOSSARY = ("source_term", "alternate", "language", "evidence")
FILES = {"taxonomy_catalog.csv": CATALOG, "taxonomy_mappings.csv": MAP, "taxonomy_glossary.csv": GLOSSARY,
         "taxonomy.yaml": None}
ROLES = {"PLACE", "BUILDING", "TENANT", "AREA", "LOCALITY", "ROAD", "JUNCTION", "WATERWAY", "LANDMARK", "STOP"}


def validated(config, mappings=None):
    classes = read_csv(config / "taxonomy_catalog.csv", CATALOG)
    rules = read_csv(config / "taxonomy_mappings.csv", MAP) if mappings is None else mappings
    terms = read_csv(config / "taxonomy_glossary.csv", GLOSSARY)
    legacy = {row["category"] for row in load_taxonomy(config / "taxonomy.csv")[0]}
    categories = {}
    for row in classes:
        key = safe_id(row["category"])
        sub = row["subcategories"].split("|")
        roles = row["roles"].split("|")
        if (key in categories or key != key.upper() or key == "UNKNOWN" or not clean(row["label_en"])
                or not clean(row["label_hi"]) or set(roles) - ROLES or len(roles) != len(set(roles))
                or any(safe_id(value) != value.upper() for value in sub) or len(sub) != len(set(sub))):
            raise InvalidData("Taxonomy contains an invalid category contract.")
        categories[key] = row
    if not legacy <= set(categories):
        raise InvalidData("Taxonomy cannot erase existing primary categories.")
    seen = set()
    for row in rules:
        key = safe_id(row["source_id"]), search_key(clean(row["raw_type"])), row["category"], row["subcategory"]
        if (key in seen or not key[1] or key[2] not in categories or not row["priority"].isascii()
                or not row["priority"].isdigit() or not 1 <= int(row["priority"]) <= 99
                or (key[3] and key[3] not in categories[key[2]]["subcategories"].split("|"))):
            raise InvalidData("Taxonomy mapping is invalid or repeated.")
        seen.add(key)
    for row in terms:
        if not all(clean(row[key]) for key in GLOSSARY) or not search_key(row["source_term"]) or not search_key(row["alternate"]):
            raise InvalidData("Invalid taxonomy glossary provenance.")
    return {"categories": classes, "mappings": sorted(rules, key=lambda row: (row["source_id"],
            search_key(row["raw_type"]), int(row["priority"]), row["category"], row["subcategory"])),
            "glossary": terms}


def revision(data):
    return fingerprint({"taxonomy_version": 1, **data})


def current(root, config):
    folder = root / "registry" / "taxonomy"
    pointer = folder / "HEAD.json"
    if not pointer.is_file():
        data = validated(config)
        return revision(data), data
    key = safe_id(read_json(pointer)["revision"])
    return key, load(folder / key)


def load(bundle):
    manifest = verify_directory(bundle, FILES, "taxonomy-revision")
    data = dict(zip(("categories", "mappings", "glossary"),
                    (read_csv(bundle / name, fields) for name, fields in list(FILES.items())[:3]), strict=True))
    if (manifest["revision"] != revision(data) or read_json(bundle / "taxonomy.yaml") != {"taxonomy_version": 1, **data}):
        raise InvalidData("Taxonomy revision does not match its immutable contents.")
    return data


def save(folder, data):
    key = revision(data)
    target = folder / key
    if not target.is_dir():
        with staged_directory(target) as stage:
            for (name, fields), field in zip(list(FILES.items())[:3], ("categories", "mappings", "glossary"), strict=True):
                write_csv(stage / name, fields, data[field])
            # JSON syntax is a portable YAML 1.2 document. CSV remains the review/edit format.
            write_json(stage / "taxonomy.yaml", {"taxonomy_version": 1, **data})
            write_json(stage / "manifest.json", {"kind": "taxonomy-revision", "schema": 1, "revision": key,
                       "files": {name: manifest_file(stage / name, csv_file=fields is not None)
                                 for name, fields in FILES.items()}})
    load(target)
    return key


def change(root, config, *, actor, reason, expected, incoming=None, rollback=None):
    if not clean(actor) or not clean(reason) or bool(incoming) == bool(rollback):
        raise InvalidData("Mapping review needs an actor, reason and exactly one revision action.")
    folder = root / "registry" / "taxonomy"
    with ward_lock(folder / ".taxonomy.lock"):
        previous, old = current(root, config)
        if expected != previous:
            raise InvalidData("Taxonomy revision changed during review.")
        save(folder, old)
        if rollback:
            target = safe_id(rollback)
            load(folder / target)
        else:
            rows = read_csv(incoming)
            if rows and tuple(rows[0]) == LEGACY_MAP:
                rows = [{**row, "subcategory": "", "priority": "1"} for row in rows]
            elif rows and tuple(rows[0]) != MAP:
                raise InvalidData("Use the mapping CSV schema or its supported legacy columns.")
            if not rows:
                raise InvalidData("An empty mapping update requires explicit rows for review.")
            target = save(folder, validated(config, rows))
        action = "ROLLBACK" if rollback else "REVIEWED_MAPPING"
        record = {"action": action, "from": previous, "to": target, "actor": actor, "reason": reason}
        key = fingerprint(record)
        history = folder / "decisions"
        history.mkdir(exist_ok=True)
        receipt = history / (key + ".json")
        if not receipt.exists():
            atomic_json(receipt, record)
        atomic_json(folder / "HEAD.json", {"revision": target, "decision": key})
    return {"outcome": action, "revision": target, "previous": previous, "decision": key}


class Rules:
    def __init__(self, data):
        self.categories = {row["category"]: row for row in data["categories"]}
        self.mapping = defaultdict(list)
        for row in data["mappings"]:
            self.mapping[row["source_id"], search_key(row["raw_type"])].append(row)
        self.glossary = data["glossary"]

    def classify(self, source, raw_types, role):
        found, unknown, conflicts = {}, [], []
        for raw in dict.fromkeys(raw_types):
            clean(raw)
            options = self.mapping.get((source, search_key(raw)), ())
            if not options:
                unknown.append(raw)
                continue
            primary = min(int(row["priority"]) for row in options)
            best = [row for row in options if int(row["priority"]) == primary]
            if len({(row["category"], row["subcategory"]) for row in best}) > 1:
                conflicts.append(raw)
                continue
            for row in options:
                label = row["category"], row["subcategory"]
                if role and role not in self.categories[label[0]]["roles"].split("|"):
                    conflicts.append(raw)
                    continue
                found[label] = min(found.get(label, 99), int(row["priority"]))
        labels = sorted(found, key=lambda label: (found[label], label))
        return {"raw_types": list(raw_types), "category": labels[0][0] if labels else "UNKNOWN",
                "labels": [{"category": category, "subcategory": sub} for category, sub in labels],
                "unknown": unknown, "ambiguous": sorted(set(conflicts)),
                "unmapped_keys": [f"UNMAPPED:{source}:{raw}" for raw in unknown],
                "status": "REVIEW" if unknown or conflicts or not labels else "MAPPED"}
