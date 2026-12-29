"""Lossless display names and bounded, evidence-labelled query variants."""

import re
import unicodedata as ud

from storage import InvalidData
from taxonomy import search_key
from ward_state import fingerprint


VOWELS = dict(zip("अआइईउऊऋएऐओऔ", "a aa i ii u uu ri e ai o au".split(), strict=True))
SIGNS = dict(zip("ािीुूृेैोौ", "aa i ii u uu ri e ai o au".split(), strict=True))
CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
                      "k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h".split(),
                      strict=True))
MARKS = {"ं": "n", "ँ": "n", "ः": "h"}


def decimal_digits(value):
    return "".join(str(ud.decimal(char)) if char.isdecimal() else char for char in value)


def comparison_key(value):
    return search_key(decimal_digits(value))


def clean(value, limit=300):
    if (not isinstance(value, str) or len(value) > limit
            or any(ud.category(char) in {"Cc", "Cs"} for char in value)
            or value.lstrip().startswith(("=", "+", "-", "@"))):
        raise InvalidData("Invalid or spreadsheet-unsafe name/address evidence.")
    return value


def script(value):
    if any("\u0900" <= char <= "\u097f" for char in value):
        return "hi"
    return "und-Latn" if any("LATIN" in ud.name(char, "") for char in value) else "und"


def normalize_name(value):
    original = clean(value)
    return {"original": original, "display_nfc": " ".join(ud.normalize("NFC", original).split()),
            "comparison": comparison_key(original), "language": script(original)}


def romanize(value):
    if script(value) != "hi":
        return ""
    characters = ud.normalize("NFD", value)
    parts = []
    index = 0
    while index < len(characters):
        char = characters[index]
        index += 1
        if char in CONSONANTS:
            consonant = CONSONANTS[char]
            following = characters[index:index + 1]
            if following == "़":
                index += 1
                consonant = {"k": "q", "kh": "kh", "g": "gh", "j": "z", "d": "r", "dh": "rh",
                             "ph": "f"}.get(consonant, consonant)
                following = characters[index:index + 1]
            if following in SIGNS or following == "्":
                index += 1
                parts.append(consonant + SIGNS.get(following, ""))
            else:
                parts.append(consonant + ("a" if following and (following in CONSONANTS or following in MARKS) else ""))
        elif char in VOWELS or char in MARKS:
            parts.append(VOWELS.get(char, MARKS.get(char)))
        elif ud.category(char)[0] != "M":
            parts.append(char)
    return " ".join(decimal_digits("".join(parts)).split())


def address_parts(address, *, district="", locality="", lane="", postal_code="", branch=""):
    original = clean(address)
    values = dict(district=district, locality=locality, lane=lane, postal_code=postal_code, branch=branch)
    normalized = decimal_digits(ud.normalize("NFKC", original))
    labels = {"district": ("district", "जिला"), "locality": ("locality", "mohalla", "मोहल्ला"),
              "lane": ("lane", "road", "गली", "सड़क"), "postal_code": ("pin", "postal code", "पिन"),
              "branch": ("branch", "branch no", "शाखा")}
    declared = {}
    for field, words in labels.items():
        found = re.findall(r"(?:^|[,;])\s*(?:" + "|".join(words) + r")\s*:\s*([^,;]+)", normalized, re.I)
        items = {search_key(item): item.strip() for item in found if search_key(item)}
        if values[field]:
            values[field] = clean(values[field]).strip()
            declared[field] = "SOURCE_FIELD"
        elif len(items) == 1:
            values[field] = next(iter(items.values()))
            declared[field] = "LABELLED_ADDRESS"
        elif len(items) > 1:
            declared[field] = "AMBIGUOUS"
    if values["postal_code"]:
        values["postal_code"] = decimal_digits(ud.normalize("NFKC", values["postal_code"]))
        if not re.fullmatch(r"[1-9][0-9]{5}", values["postal_code"]):
            values["postal_code"] = ""
            declared["postal_code"] = "INVALID"
    # A bare house number or toponym supplies no branch or parent hierarchy.
    return {"original": original, "comparison": comparison_key(original), **values, "lineage": declared}


def variants(name, address, aliases=(), glossary=(), *, key="", limit=12):
    if type(limit) is not int or not 1 <= limit <= 12:
        raise InvalidData("Query variant limit must be between 1 and 12.")
    normalized = normalize_name(name)
    if not normalized["comparison"]:
        return []
    proposals = [(normalized["display_nfc"], "EXACT", normalized["language"], "SOURCE_NAME")]
    if address["locality"]:
        proposals.append((f"{name} {address['locality']}", "LOCALITY", script(name), "SOURCE_ADDRESS"))
    if address["lane"]:
        proposals.append((f"{name} {address['lane']}", "ROAD", script(name), "SOURCE_ADDRESS"))
    roman = romanize(name)
    if roman:
        proposals.append((roman, "TRANSLITERATION", "hi-Latn", "GENERATED_SEARCH_ONLY"))
    terms = search_key(name).split()
    for row in glossary:
        word = search_key(row["source_term"])
        other = search_key(row["alternate"])
        if word in terms or other in terms:
            replacement = row["alternate"] if word in terms else row["source_term"]
            target = word if word in terms else other
            alternate = " ".join(replacement if token == target else token for token in terms)
            proposals.append((alternate, "GLOSSARY", script(alternate), row["evidence"]))
    for alias in aliases:
        if alias.get("kind") == "OBSERVED" and alias.get("evidence"):
            alias_value = clean(alias["value"])
            proposals.append((alias_value, "OBSERVED_ALTERNATE", script(alias_value), alias["evidence"]))
    result, seen = [], set()
    for query, reason, language, evidence in proposals:
        comparison = comparison_key(query)
        if comparison and comparison not in seen and len(query) <= 300:
            seen.add(comparison)
            result.append({"query_id": fingerprint({"identity": key, "query": comparison}),
                           "query": query, "comparison": comparison, "reason": reason, "language": language,
                           "evidence": evidence, "search_only": reason != "EXACT", "status": "PROPOSED"})
            if len(result) == limit:
                break
    return result
