"""Canonical categories and conservative multilingual lookup."""

import unicodedata

from storage import InvalidData, digest, read_csv, safe_id


FIELDS = ("category", "english_alias", "hindi_alias")


def search_key(value):
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join("".join(
        char if unicodedata.category(char)[0] in "LMN" else " "
        for char in normalized
    ).split())


def load_taxonomy(path):
    rows = read_csv(path, FIELDS)
    categories = set()
    lookup = {}
    for row in rows:
        category = safe_id(row["category"])
        if category in categories or category == "UNKNOWN" or category != category.upper():
            raise InvalidData("Duplicate, reserved or noncanonical taxonomy category.")
        categories.add(category)
        for alias in (category, row["english_alias"], row["hindi_alias"]):
            key = search_key(alias)
            if not key or (key in lookup and lookup[key] != category):
                raise InvalidData("Missing or ambiguous taxonomy alias.")
            lookup[key] = category
    return rows, lookup


def classify(path, raw):
    _, lookup = load_taxonomy(path)
    key = search_key(raw)
    category = lookup.get(key, "UNKNOWN")
    return {"source_type": raw, "search_key": key, "category": category,
            "mapping_status": "UNMAPPED" if category == "UNKNOWN" else "EXACT_ALIAS",
            "taxonomy_sha256": digest(path)}
