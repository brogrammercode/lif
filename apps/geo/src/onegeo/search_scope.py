"""Immutable spatial scopes, clipped metric cells and provider request shapes."""

from dataclasses import dataclass
from math import ceil, floor, hypot

from shapely import Point, box, segmentize
from shapely.geometry import mapping
from shapely.ops import transform

from boundary import geometry_report, parse_boundary, read_boundary
from grid import projected
from storage import InvalidData


@dataclass(frozen=True)
class SpatialScope:
    wgs84: object
    metric: object
    projection: str
    forward: object
    reverse: object
    authority: str
    revision: str
    margin_m: int

    @classmethod
    def create(cls, polygon, authority, revision, margin_m=0):
        if type(margin_m) is not int or not 0 <= margin_m <= 100:
            raise InvalidData("Search margin must be between 0 and 100 metres.")
        crs, metric, forward, reverse = projected(polygon)
        return cls(polygon, metric, crs.to_string(), forward, reverse, authority, revision, margin_m)

    def header(self):
        return {**geometry_report(self.wgs84), "authority": self.authority, "revision": self.revision,
                "metric_crs": self.projection, "margin_m": self.margin_m,
                "target_area_m2": round(self.metric.area, 6) if self.authority != "REFERENCE_ENVELOPE" else None}

    def outline(self, clipped):
        return mapping(transform(self.reverse.transform, segmentize(clipped, 25)))

    def cells(self, metres, maximum):
        if not 50 <= metres <= 2000 or not 1 <= maximum <= 3000:
            raise InvalidData("Adaptive grid size or cell limit is outside its bounds.")
        west, south, east, north = self.metric.bounds
        first_x, last_x = floor(west / metres), ceil(east / metres)
        first_y, last_y = floor(south / metres), ceil(north / metres)
        if (last_x - first_x) * (last_y - first_y) > maximum:
            raise InvalidData("Search scope exceeds its projected cell cap.")
        cells = []
        for y in range(first_y, last_y):
            for x in range(first_x, last_x):
                square = [x * metres, y * metres, (x + 1) * metres, (y + 1) * metres]
                if self.metric.intersection(box(*square)).area > 0:
                    cells.append((f"{metres}:{x}:{y}", square))
        return cells

    def clipped(self, square):
        return self.metric if not square else self.metric.intersection(box(*square))

    def request(self, square, kind, overlap=5):
        if not square or kind in {"PARTITION", "REFERENCE_CHECK"}:
            return {"kind": kind}
        x0, y0, x1, y1 = square
        if kind == "RECTANGLE":
            margin = min(self.margin_m, overlap)
            # Transform the perimeter, rather than only two opposite corners.
            extent = transform(self.reverse.transform, segmentize(box(x0 - margin, y0 - margin,
                                                                       x1 + margin, y1 + margin), 10)).bounds
            return {"kind": kind, "bbox": list(extent), "metric_bounds": [x0 - margin, y0 - margin,
                                                                           x1 + margin, y1 + margin]}
        if kind == "CIRCLE":
            center_x, center_y = (x0 + x1) / 2, (y0 + y1) / 2
            center = self.reverse.transform(center_x, center_y)
            return {"kind": kind, "center": list(center), "metric_center": [center_x, center_y],
                    "radius_m": ceil(hypot(x1 - x0, y1 - y0) / 2 + min(self.margin_m, overlap))}
        raise InvalidData("Unsupported provider request shape.")

    def children(self, square):
        if not square or (square[2] - square[0]) / 2 < 50:
            return []
        x0, y0, x1, y1 = square
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        return [(number, bounds) for number, bounds in enumerate([
            [x0, y0, x, y], [x, y0, x1, y], [x0, y, x, y1], [x, y, x1, y1]], 1)
                if self.clipped(bounds).area > 0]

    def contains_point(self, longitude, latitude, square, clipped=None):
        point = Point(longitude, latitude)
        if not self.wgs84.covers(point):
            return False
        return not square or (clipped if clipped is not None else self.clipped(square)).covers(
            Point(*self.forward.transform(longitude, latitude)))


def fixture_scope(path, margin_m):
    polygon = parse_boundary(read_boundary(path))
    return SpatialScope.create(polygon, "FIXTURE", geometry_report(polygon)["geometry_sha256"], margin_m)
