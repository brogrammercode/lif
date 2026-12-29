"""Independent geographically scoped ODbL feature observations."""

import json
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from geometry_runtime import enable_wheels

    app = Path(__file__).resolve().parents[2]
    for group in ("geometry", "osmium"):
        enable_wheels(app, group, True, lambda _: None)

from shapely import LineString, Point, Polygon, box
from shapely.geometry import mapping, shape

from boundary_policy import SourceBlocked
from locality_graph import feature_id, relation, text_value
from osm_candidates import ATTRIBUTION, checked_extract, query_for
from source_policy import authorize
from storage import InvalidData, digest, local_path


SOURCE = "osm_eastern_zone"
PLACE = {"neighbourhood", "quarter", "suburb", "hamlet", "locality", "village"}
INSTITUTIONS = {"school", "college", "hospital", "clinic", "community_centre", "townhall",
                "library", "social_facility", "post_office", "place_of_worship", "bus_station"}


def feature_kind(tags):
    if tags.get("access") in {"private", "no"}:
        return None
    if tags.get("place") in PLACE:
        return "locality"
    if tags.get("highway") == "mini_roundabout" or tags.get("junction"):
        return "junction"
    if tags.get("bridge") not in {None, "", "no"} or tags.get("man_made") == "bridge":
        return "bridge"
    if tags.get("waterway") == "river" or tags.get("water") == "river":
        return "river"
    if tags.get("amenity") == "ferry_terminal" or tags.get("waterway") == "dock" or tags.get("leisure") == "slipway":
        return "ghat"
    if tags.get("highway") not in {None, "construction", "proposed", "abandoned"}:
        return "lane" if tags.get("highway") in {"service", "path", "footway", "living_street"} else "road"
    if tags.get("amenity") in INSTITUTIONS or tags.get("office") == "government":
        return "institution"
    if tags.get("man_made") in {"water_tower", "water_well", "water_works", "pumping_station", "wastewater_plant"}:
        return "utility"
    if tags.get("natural") == "water" or tags.get("waterway") in {"stream", "canal", "drain"}:
        return "geographic_reference"
    return None


def tagged_feature(tags, geometry, item_type, item_id, observed_on):
    kind = feature_kind(tags)
    name = tags.get("name") or tags.get("name:hi") or tags.get("name:en")
    if not kind or not name:
        return None
    try:
        name = text_value(name)
        locality = text_value(tags.get("addr:place", ""))
        street = text_value(tags.get("addr:street", ""))
        aliases = sorted({text_value(value) for key in ("alt_name", "name:hi", "name:en", "official_name")
                          for value in tags.get(key, "").split(";") if value.strip()} - {name})
    except InvalidData:
        return None
    return {"source_id": SOURCE, "record_id": f"{item_type}-{item_id}", "kind": kind,
            "source_url": f"https://www.openstreetmap.org/{item_type}/{item_id}",
            "name": name, "original_name": tags.get("name") or name, "aliases": aliases,
            "locality": locality, "street": street, "observed_on": observed_on, "geometry": mapping(geometry),
            "attribution": ATTRIBUTION}


def scan(root, config, extract, publisher_md5, extent):
    scratch = local_path(root / "source_scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(scratch).free < 1024 * 1024 * 1024:
        raise SourceBlocked("Named-feature scan needs free space for the OSM location index.")
    # Libosmium can retain the mapped Windows index until its owning process exits.
    with TemporaryDirectory(prefix="named-location-", dir=scratch) as directory:
        contract = {"config": str(config), "extract": str(extract), "publisher_md5": publisher_md5,
                    "extent": extent, "index": str(local_path(directory) / "positions.bin")}
        try:
            result = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve())],
                                    input=json.dumps(contract).encode(), capture_output=True, timeout=255)
        except subprocess.TimeoutExpired as error:
            raise SourceBlocked("Named-feature scan exceeded its worker runtime budget.") from error
        if result.returncode:
            raise SourceBlocked("Named-feature worker could not complete its scan.")
        response = json.loads(result.stdout)
        if "error" in response:
            raise SourceBlocked(response["error"])
        return response["result"]


def scan_worker(config, extract, publisher_md5, extent, index):
    import osmium

    for operation in ("acquire", "process", "retain", "derive"):
        authorize(SOURCE, "named_features", operation, config=config)
    query_for(extent)
    path = checked_extract(extract, publisher_md5)
    file_hash = digest(path)
    with osmium.io.Reader(str(path)) as header:
        release = header.header().get("osmosis_replication_timestamp")
    if not release:
        raise InvalidData("Named-feature extract has no replication timestamp.")
    envelope = box(*extent)
    west, south, east, north = extent
    features = {}
    roads_at_node = defaultdict(set)
    node_locations = {}
    bad_geometry = 0
    direct_ids = set()
    factory = osmium.geom.GeoJSONFactory()
    deadline = monotonic() + 240

    def in_scope(coordinates):
        return (bool(coordinates) and min(x for x, _ in coordinates) <= east
                and max(x for x, _ in coordinates) >= west and min(y for _, y in coordinates) <= north
                and max(y for _, y in coordinates) >= south)

    processor = osmium.FileProcessor(str(path)).with_locations(f"sparse_file_array,{index}").with_areas()
    try:
        processor.with_filter(osmium.filter.KeyFilter("name", "name:hi", "name:en"))
        element = None
        try:
            for element in processor:
                if monotonic() > deadline:
                    raise SourceBlocked("Named-feature scan exceeded its runtime budget.")
                tags = element.tags
                if not (tags.get("name") or tags.get("name:hi") or tags.get("name:en")) or not feature_kind(tags):
                    continue
                if element.is_node():
                    if not element.location.valid():
                        bad_geometry += 1
                        continue
                    if not (west <= element.lon <= east and south <= element.lat <= north):
                        continue
                    geometry, kind, raw_id = Point(element.lon, element.lat), "node", element.id
                elif element.is_way():
                    if any(not node.location.valid() for node in element.nodes):
                        bad_geometry += 1
                        continue
                    coordinates = [(node.lon, node.lat) for node in element.nodes]
                    if len(coordinates) < 2 or not in_scope(coordinates):
                        continue
                    kind, raw_id = "way", element.id
                    geometry = LineString(coordinates)
                    if (coordinates[0] == coordinates[-1] and len(coordinates) >= 4
                            and feature_kind(tags) in {"institution", "utility", "locality", "ghat"}
                            and tags.get("area") != "no"):
                        geometry = Polygon(coordinates)
                elif element.is_area():
                    kind, raw_id = ("way" if element.from_way() else "relation"), element.orig_id()
                    if not any(in_scope([(node.lon, node.lat) for node in ring if node.location.valid()])
                               for ring in element.outer_rings()):
                        continue
                    try:
                        geometry = shape(json.loads(factory.create_multipolygon(element)))
                    except (RuntimeError, ValueError):
                        bad_geometry += 1
                        continue
                else:
                    continue
                if not geometry.intersects(envelope):
                    continue
                if not geometry.is_valid:
                    bad_geometry += 1
                    continue
                record = tagged_feature(tags, geometry, kind, raw_id, release[:10])
                if record is None or (element.is_area() and record["record_id"] in direct_ids
                                      and record["kind"] in {"road", "lane", "bridge"}):
                    continue
                if len(features) >= 2500 and record["record_id"] not in features:
                    raise SourceBlocked("Named geometry cap reached. Scan is incomplete.")
                features[record["record_id"]] = record
                if element.is_way():
                    direct_ids.add(record["record_id"])
                    if record["kind"] in {"road", "lane", "bridge"}:
                        for node in element.nodes:
                            if west <= node.lon <= east and south <= node.lat <= north:
                                roads_at_node[node.ref].add(record["record_id"])
                                node_locations[node.ref] = (node.lon, node.lat)
        finally:
            del element
    finally:
        del processor
    if digest(path) != file_hash:
        raise InvalidData("Named-feature extract changed during processing.")
    edges = []
    for key, roads in sorted(roads_at_node.items()):
        names = sorted({features[road]["name"] for road in roads})
        if len(names) < 2:
            continue
        record = features.get(f"node-{key}")
        if record is None or record["kind"] != "junction":
            if len(features) >= 2500:
                raise SourceBlocked("The derived road junction cap was reached. Graph is incomplete.")
            # Network topology supplies the shared-node coordinate. Road names only label the join.
            junction = {**features[min(roads)], "record_id": f"junction-{key}", "kind": "junction",
                        "source_url": f"https://www.openstreetmap.org/node/{key}",
                        "name": " / ".join(names[:2]), "original_name": "", "aliases": [],
                        "locality": "", "street": "", "geometry": mapping(Point(*node_locations[key]))}
            record = features[junction["record_id"]] = junction
        identity = feature_id(SOURCE, record["record_id"])
        for road in sorted(roads):
            edges.append(relation(identity, "connects", feature_id(SOURCE, road), SOURCE,
                                  record["record_id"], "Shared OSM source node"))
    return list(features.values()), edges, {"source": SOURCE, "release": release, "sha256": file_hash,
           "status": "LICENSED_REFERENCE_ENVELOPE_SCANNED", "rejected_invalid_geometry": bad_geometry,
           "licence": "ODbL-1.0"}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    try:
        result = scan_worker(Path(request["config"]), Path(request["extract"]), request["publisher_md5"],
                             request["extent"], local_path(request["index"]))
        print(json.dumps({"result": result}))
    except (InvalidData, SourceBlocked) as error:
        print(json.dumps({"error": str(error)}))
