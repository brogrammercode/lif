# India place index

This snapshot contains selected India settlements, neighbourhoods, administrative areas and landmarks from [GeoNames](https://www.geonames.org/export/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The 17 December 2026 extract was filtered and compacted. Coordinates are source points and can represent an area or landmark rather than an entrance.

The generator reads `IN.zip`, `admin1CodesASCII.txt` and `admin2Codes.txt` from the [GeoNames dump directory](https://download.geonames.org/export/dump/). Run `python scripts/build-india-place-index.py <download-directory>` in API v2 to regenerate the snapshot.
