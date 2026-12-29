"""Per-source taxonomy observations and actual search applicability."""

from collections import Counter

from locality_graph import FEATURES, verify_graph
from overture_candidates import verify_overture
from source_policy import authorize
from storage import InvalidData, read_csv, read_json


def coverage(root, config, bundle, rules, revision, plan_id=None):
    manifest = read_json(bundle / "manifest.json")
    if manifest.get("kind") == "overture-envelope-candidates":
        source = "overture_places"
        authorize(source, "poi", "derive", config=config)
        authorize(source, "poi", "export", config=config, purpose="reference")
        _, rows = verify_overture(bundle)
        values = [(row["source_type"], "PLACE") for row in rows]
    elif manifest.get("kind") == "locality-graph":
        source = "osm_eastern_zone"
        authorize(source, "named_features", "derive", config=config)
        verify_graph(bundle, config)
        mapping = {"river": "WATERWAY", "road": "ROAD", "lane": "ROAD", "locality": "LOCALITY",
                   "junction": "JUNCTION", "bridge": "ROAD", "utility": "LANDMARK"}
        values = [(row["kind"], mapping.get(row["kind"], "")) for row in read_csv(bundle / "features.csv", FEATURES)
                  if row["source_id"] == source]
    else:
        raise InvalidData("Taxonomy coverage does not support this source bundle.")
    counts, unknown, ambiguous = Counter(), Counter(), Counter()
    for raw, role in values:
        mapped = rules.classify(source, [raw], role)
        if mapped["status"] == "MAPPED":
            counts[mapped["category"]] += 1
        unknown.update(mapped["unknown"])
        ambiguous.update(mapped["ambiguous"])
    execution = []
    if plan_id:
        from search_run import status

        execution = status(root, config, plan_id)["coverage"]
    return {"outcome": "TAXONOMY_COVERAGE_REVIEW", "taxonomy_revision": revision, "source_id": source,
            "observations": len(values), "classified_primary_categories": dict(sorted(counts.items())),
            "unknown_source_types": dict(sorted(unknown.items())), "ambiguous_source_types": dict(sorted(ambiguous.items())),
            "categories_without_evidence": sorted(set(rules.categories) - set(counts)),
            "alias_query_execution": "NO_ELIGIBLE_LIVE_NAME_CONNECTOR", "search_plan": plan_id,
            "source_category_task_outcomes": execution}
