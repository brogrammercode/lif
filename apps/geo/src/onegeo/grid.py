"""Projected grid planning and near-boundary checks, without acquisition."""

import math

from pyproj import CRS, Transformer, network
from shapely import Point, box, get_num_coordinates, segmentize
from shapely.ops import transform

from boundary import geometry_report, parse_boundary, position, read_boundary
from storage import InvalidData

network.set_network_enabled(False)


def local_crs(geometry):
    west, south, east, north = geometry.bounds
    if east - west > 6 or north - south > 6:
        raise InvalidData("Split regional geometry into local scopes before metric planning.")
    lon, lat = geometry.centroid.coords[0]
    zone = min(60, int((lon + 180) // 6) + 1)
    zone_west = (zone - 1) * 6 - 180
    if (-80 <= south <= north <= 84 and west >= zone_west
            and east <= zone_west + 6 and (south >= 0 or north <= 0)):
        return CRS.from_epsg((32600 if lat >= 0 else 32700) + zone)
    return CRS.from_proj4(f"+proj=aeqd +lat_0={lat:.12f} +lon_0={lon:.12f} +datum=WGS84 +units=m")


def projected(geometry):
    crs = local_crs(geometry)
    if geometry.length / 0.001 + get_num_coordinates(geometry) > 250_000:
        raise InvalidData("Boundary is too detailed for bounded metric planning.")
    forward = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    reverse = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    shape = transform(forward.transform, segmentize(geometry, 0.001))
    if not shape.is_valid or shape.is_empty or not math.isfinite(shape.area):
        raise InvalidData("Boundary could not be projected as a valid local polygon.")
    return crs, shape, forward, reverse


def make_grid(path, cell_m, max_cells):
    if not 50 <= cell_m <= 250_000 or not 1 <= max_cells <= 10_000:
        raise InvalidData("Grid cell size or cell limit is outside the supported range.")
    geometry = parse_boundary(read_boundary(path))
    crs, shape, _, reverse = projected(geometry)
    min_x, min_y, max_x, max_y = shape.bounds
    x_start, x_stop = math.floor(min_x / cell_m), math.ceil(max_x / cell_m)
    y_start, y_stop = math.floor(min_y / cell_m), math.ceil(max_y / cell_m)
    if (x_stop - x_start) * (y_stop - y_start) > max_cells:
        raise InvalidData("Projected envelope exceeds the cell limit. Increase cell size or reduce scope.")
    cells = []
    for y in range(y_start, y_stop):
        for x in range(x_start, x_stop):
            clipped = shape.intersection(box(x * cell_m, y * cell_m, (x + 1) * cell_m, (y + 1) * cell_m))
            if clipped.area <= 0:
                continue
            representative = clipped.representative_point()
            lon, lat = reverse.transform(representative.x, representative.y)
            if not geometry.covers(Point(lon, lat)):
                raise InvalidData("Grid produced a point outside the input boundary. Use a coarser grid.")
            cells.append({"cell_id": f"{cell_m}:{x}:{y}", "area_m2": round(clipped.area, 6),
                          "longitude": lon, "latitude": lat})
    projection = crs.to_authority() or ("LOCAL", "WGS84_AEQD")
    return {**geometry_report(geometry), "projection": ":".join(projection),
            "authority_status": "UNVERIFIED_LOCAL_INPUT", "cell_m": cell_m,
            "projected_area_m2": round(shape.area, 6), "cells": cells}


def near_boundary(path, coordinates, tolerance_m):
    if not 0 <= tolerance_m <= 5000:
        raise InvalidData("Boundary tolerance must be between 0 and 5000 metres.")
    geometry = parse_boundary(read_boundary(path))
    point = Point(position(coordinates))
    _, projection, forward, _ = projected(geometry)
    projected_point = transform(forward.transform, point)
    distance = projection.boundary.distance(projected_point)
    if not math.isfinite(distance):
        raise InvalidData("Point is outside the supported projection.")
    if geometry.touches(point):
        status, distance = "ON_BOUNDARY", 0.0
    elif geometry.contains(point):
        status = "INSIDE_NEAR_BOUNDARY" if distance <= tolerance_m else "INSIDE"
    else:
        status = "OUTSIDE_NEAR_BOUNDARY" if distance <= tolerance_m else "OUTSIDE"
    return {"point_status": status, "boundary_distance_m": round(distance, 2),
            "tolerance_m": tolerance_m, "authority_status": "UNVERIFIED_LOCAL_INPUT"}
