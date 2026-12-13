"""Geohash precision, neighbours, and what an index built once saves."""
import time

import numpy as np

from geo import (cell_size_km, decode, encode, haversine_km, neighbors,
                 precision_for_radius)

print("precision to cell size, and the cell Cairo falls in")
print(f"{'chars':>7}{'height km':>11}{'width km':>10}{'cell':>10}")
for precision in (4, 5, 6, 7, 8):
    height, width = cell_size_km(precision)
    print(f"{precision:>7}{height:>11.1f}{width:>10.1f}{encode(30.0444, 31.2357, precision):>10}")

print()
print("cities and their 7-character cells")
for name, lat, lon in (("Cairo", 30.0444, 31.2357), ("Alexandria", 31.2001, 29.9187),
                       ("Giza", 30.0131, 31.2089), ("Aswan", 24.0889, 32.8998)):
    cell = encode(lat, lon, 7)
    back = decode(cell)
    print(f"  {name:<11} {cell:<9} decoded to {back[0]:.4f}, {back[1]:.4f}")

print()
centre = encode(30.0444, 31.2357, 6)
print(f"eight neighbours of Cairo's 6-character cell {centre}:")
print("  " + " ".join(neighbors(centre)))

print()
print("radius to precision: the 3x3 block only covers the radius if a cell is that big")
print(f"{'radius km':>10}{'precision':>11}{'cell km':>10}")
for radius in (1.0, 5.0, 10.0, 50.0):
    precision = precision_for_radius(radius)
    height, width = cell_size_km(precision)
    print(f"{radius:>10}{precision:>11}{min(height, width):>10.1f}")

print()
rng = np.random.default_rng(0)
points = [(f"p{i}", 30.0 + rng.normal(0, 0.3), 31.2 + rng.normal(0, 0.3)) for i in range(20000)]
radius = 10.0
precision = precision_for_radius(radius)
index = {}
for name, plat, plon in points:
    index.setdefault(encode(plat, plon, precision), []).append((name, plat, plon))


def indexed_query(lat, lon):
    centre = encode(lat, lon, precision)
    hits = []
    for cell in {centre, *neighbors(centre)}:
        for name, plat, plon in index.get(cell, ()):
            distance = haversine_km(lat, lon, plat, plon)
            if distance <= radius:
                hits.append((name, distance))
    return sorted(hits, key=lambda item: item[1])


def brute_query(lat, lon):
    hits = []
    for name, plat, plon in points:
        distance = haversine_km(lat, lon, plat, plon)
        if distance <= radius:
            hits.append((name, distance))
    return sorted(hits, key=lambda item: item[1])


queries = [(30.0 + rng.normal(0, 0.05), 31.2 + rng.normal(0, 0.05)) for _ in range(50)]
t0 = time.perf_counter()
indexed = [indexed_query(lat, lon) for lat, lon in queries]
indexed_ms = (time.perf_counter() - t0) * 1000
t0 = time.perf_counter()
brute = [brute_query(lat, lon) for lat, lon in queries]
brute_ms = (time.perf_counter() - t0) * 1000
same = all([n for n, _ in a] == [n for n, _ in b] for a, b in zip(indexed, brute))
print(f"{len(queries)} radius queries over {len(points)} points, {radius} km, precision {precision}")
print(f"  indexed (built once): {indexed_ms:.1f} ms total, {indexed_ms / len(queries):.2f} ms each")
print(f"  brute force:          {brute_ms:.1f} ms total, {brute_ms / len(queries):.2f} ms each")
print(f"  identical answers: {same}")
print(f"  hits on the first query: {len(indexed[0])}")
