"""Geohash encoding, neighbours and a radius query.

A geohash interleaves the bits of longitude and latitude and writes them in base 32, so
nearby points share a prefix. That makes a prefix a cheap spatial filter: take the cells
around a point, then check the real distance.
"""
from __future__ import annotations

import math

BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"
_DECODE = {ch: i for i, ch in enumerate(BASE32)}
EARTH_RADIUS_KM = 6371.0088


def encode(lat: float, lon: float, precision: int = 9) -> str:
    if not -90.0 <= lat <= 90.0:
        raise ValueError("latitude must be between -90 and 90")
    if not -180.0 <= lon <= 180.0:
        raise ValueError("longitude must be between -180 and 180")
    if not 1 <= precision <= 12:
        raise ValueError("precision must be between 1 and 12")
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    bits = []
    even = True
    while len(bits) < precision * 5:
        if even:
            mid = (lon_range[0] + lon_range[1]) / 2
            if lon >= mid:
                bits.append(1)
                lon_range[0] = mid
            else:
                bits.append(0)
                lon_range[1] = mid
        else:
            mid = (lat_range[0] + lat_range[1]) / 2
            if lat >= mid:
                bits.append(1)
                lat_range[0] = mid
            else:
                bits.append(0)
                lat_range[1] = mid
        even = not even
    out = []
    for i in range(0, len(bits), 5):
        value = 0
        for bit in bits[i:i + 5]:
            value = value * 2 + bit
        out.append(BASE32[value])
    return "".join(out)


def decode(geohash: str):
    """Return (lat, lon) of the cell centre."""
    if not geohash:
        raise ValueError("geohash must not be empty")
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    even = True
    for ch in geohash.lower():
        if ch not in _DECODE:
            raise ValueError(f"invalid geohash character {ch!r}")
        value = _DECODE[ch]
        for shift in (4, 3, 2, 1, 0):
            bit = (value >> shift) & 1
            if even:
                mid = (lon_range[0] + lon_range[1]) / 2
                if bit:
                    lon_range[0] = mid
                else:
                    lon_range[1] = mid
            else:
                mid = (lat_range[0] + lat_range[1]) / 2
                if bit:
                    lat_range[0] = mid
                else:
                    lat_range[1] = mid
            even = not even
    return (lat_range[0] + lat_range[1]) / 2, (lon_range[0] + lon_range[1]) / 2


def _cell_size(precision: int):
    """Approximate cell size in degrees at the equator."""
    total_bits = precision * 5
    lon_bits = (total_bits + 1) // 2
    lat_bits = total_bits // 2
    return 180.0 / (2 ** lat_bits), 360.0 / (2 ** lon_bits)


def neighbors(geohash: str):
    """The eight neighbouring cells of the same precision."""
    lat, lon = decode(geohash)
    dlat, dlon = _cell_size(len(geohash))
    out = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            nlat = lat + dy * dlat
            nlon = lon + dx * dlon
            if nlat > 90:
                nlat = 180 - nlat
            if nlat < -90:
                nlat = -180 - nlat
            if nlon > 180:
                nlon -= 360
            if nlon < -180:
                nlon += 360
            out.append(encode(nlat, nlon, len(geohash)))
    return out


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def cell_size_km(precision: int):
    """Approximate cell height and width in kilometres at the equator."""
    dlat, dlon = _cell_size(precision)
    return dlat * 111.32, dlon * 111.32


def precision_for_radius(radius_km: float) -> int:
    """Coarsest precision whose cells are at least as large as the radius.

    The 3x3 block of cells around a point only covers the radius if a cell is at least
    as tall and as wide as the radius. Finer cells would need more rings, which this does not do.
    """
    if radius_km <= 0:
        raise ValueError("radius must be positive")
    for precision in range(12, 0, -1):          # finest precision that is still big enough
        height, width = cell_size_km(precision)
        if min(height, width) >= radius_km:
            return precision
    raise ValueError("radius is larger than the whole planet")


def radius_query(points, lat: float, lon: float, radius_km: float, precision: int | None = None):
    """Points within radius_km of (lat, lon): prefix filter first, then exact distance."""
    if radius_km <= 0:
        raise ValueError("radius must be positive")
    precision = precision_for_radius(radius_km) if precision is None else precision
    height, width = cell_size_km(precision)
    if min(height, width) < radius_km:
        raise ValueError(f"precision {precision} has cells of {min(height, width):.1f} km, "
                         f"smaller than the {radius_km} km radius: the 3x3 block would miss points")
    centre = encode(lat, lon, precision)
    cells = {centre, *neighbors(centre)}
    hits = []
    for name, plat, plon in points:
        if encode(plat, plon, precision) not in cells:
            continue
        distance = haversine_km(lat, lon, plat, plon)
        if distance <= radius_km:
            hits.append((name, distance))
    return sorted(hits, key=lambda item: item[1])
