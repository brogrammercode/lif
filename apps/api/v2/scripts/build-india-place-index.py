"""Build the bundled CC BY 4.0 GeoNames fallback from the India download.

Put IN.zip, admin1CodesASCII.txt and admin2Codes.txt from
https://download.geonames.org/export/dump/ in one directory and pass it here.
"""

import argparse
import gzip
import json
from pathlib import Path
from zipfile import ZipFile


SETTLEMENT_CODES = {"PPLX", "PPLL"}
LANDMARK_CODES = {"AIRP", "HSP", "LCTY", "RSTN", "RSTP", "SCH", "TMPL", "UNIV"}
ADMIN_CODES = {"ADM1", "ADM2", "ADM3", "ADM4"}


def subdivisions(path):
    with path.open(encoding="utf-8") as source:
        return {
            row[0]: row[2] or row[1]
            for line in source
            if (row := line.rstrip("\n").split("\t"))[0].startswith("IN.")
        }


def build(source, destination):
    states = subdivisions(source / "admin1CodesASCII.txt")
    districts = subdivisions(source / "admin2Codes.txt")
    places = []
    with ZipFile(source / "IN.zip") as archive:
        extract = archive.getinfo("IN.txt")
        snapshot = "-".join(f"{part:02d}" for part in extract.date_time[:3])
        with archive.open(extract) as rows:
            for line in rows:
                fields = line.decode("utf-8").rstrip("\r\n").split("\t")
                name, ascii_name, aliases = fields[1:4]
                latitude, longitude, feature_class, code, country = fields[4:9]
                admin1, admin2 = fields[10:12]
                if country != "IN":
                    continue
                people = int(fields[14] or 0)
                settlement = feature_class == "P" and (
                    code in SETTLEMENT_CODES or code.startswith("PPLA") or
                    code == "PPLC" or (code == "PPL" and people > 0)
                )
                if not (settlement or code in LANDMARK_CODES or code in ADMIN_CODES):
                    continue
                label = ascii_name or name
                alternatives = list(dict.fromkeys(
                    alias.strip() for alias in [name, *aliases.split(",")]
                    if alias.strip() and alias.strip() != label
                ))
                places.append([
                    label, alternatives, districts.get(f"IN.{admin1}.{admin2}", ""),
                    states.get(f"IN.{admin1}", ""), float(latitude), float(longitude),
                    people, code,
                ])

    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {"date": snapshot, "places": places}, ensure_ascii=False, separators=(",", ":")
    )
    destination.write_bytes(gzip.compress(payload.encode("utf-8"), mtime=0))
    print(f"GeoNames snapshot {snapshot}: {len(places):,} places, "
          f"{destination.stat().st_size:,} compressed bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    output = Path(__file__).resolve().parents[1] / "src/features/geocode/data/india-places.json.gz"
    build(args.source, output)
