import pytest

from geo import (cell_size_km, decode, encode, haversine_km, neighbors,
                 precision_for_radius, radius_query)


def test_encode_matches_known_values():
    assert encode(57.64911, 10.40744, 11) == "u4pruydqqvj"
    assert encode(0.0, 0.0, 5) == "s0000"
    assert encode(51.5074, -0.1278, 6).startswith("gcpv")


def test_round_trip_stays_inside_the_cell():
    for lat, lon in [(30.0444, 31.2357), (-33.8688, 151.2093), (64.1466, -21.9426)]:
        for precision in (5, 7, 9):
            back_lat, back_lon = decode(encode(lat, lon, precision))
            assert abs(back_lat - lat) < 0.5
            assert abs(back_lon - lon) < 0.5


def test_prefix_is_a_coarse_cell():
    fine = encode(30.0444, 31.2357, 9)
    assert fine.startswith(encode(30.0444, 31.2357, 5))


def test_neighbors_are_eight_distinct_cells():
    centre = encode(30.0444, 31.2357, 6)
    near = neighbors(centre)
    assert len(near) == 8
    assert centre not in near
    for cell in near:
        lat, lon = decode(cell)
        assert haversine_km(30.0444, 31.2357, lat, lon) < 5.0


def test_haversine_against_known_distance():
    distance = haversine_km(30.0444, 31.2357, 31.2001, 29.9187)   # Cairo to Alexandria
    assert 175 < distance < 190


def test_radius_query_filters_by_real_distance():
    points = [("cairo", 30.0444, 31.2357), ("giza", 30.0131, 31.2089),
              ("alexandria", 31.2001, 29.9187), ("aswan", 24.0889, 32.8998)]
    hits = radius_query(points, 30.0444, 31.2357, 25.0)
    names = [name for name, _ in hits]
    assert names == ["cairo", "giza"]
    assert hits[0][1] <= hits[1][1]


def test_precision_for_radius_keeps_cells_at_least_as_large_as_the_radius():
    for radius in (1.0, 5.0, 10.0, 50.0):
        precision = precision_for_radius(radius)
        height, width = cell_size_km(precision)
        assert min(height, width) >= radius
        if precision < 12:                       # one character finer would be too small
            finer_height, finer_width = cell_size_km(precision + 1)
            assert min(finer_height, finer_width) < radius


def test_radius_query_agrees_with_brute_force():
    import random
    rnd = random.Random(0)
    points = [(f"p{i}", rnd.uniform(29.8, 30.3), rnd.uniform(31.0, 31.5)) for i in range(2000)]
    lat, lon, radius = 30.0444, 31.2357, 10.0
    filtered = radius_query(points, lat, lon, radius)
    brute = sorted([(name, haversine_km(lat, lon, plat, plon)) for name, plat, plon in points
                    if haversine_km(lat, lon, plat, plon) <= radius], key=lambda item: item[1])
    assert [n for n, _ in filtered] == [n for n, _ in brute]
    assert len(brute) > 0


def test_radius_query_rejects_a_precision_that_would_miss_points():
    with pytest.raises(ValueError):
        radius_query([("x", 30.0, 31.0)], 30.0, 31.0, 10.0, precision=7)


def test_validation():
    with pytest.raises(ValueError):
        encode(91.0, 0.0)
    with pytest.raises(ValueError):
        encode(0.0, 181.0)
    with pytest.raises(ValueError):
        encode(0.0, 0.0, precision=0)
    with pytest.raises(ValueError):
        decode("")
    with pytest.raises(ValueError):
        decode("abc!")
    with pytest.raises(ValueError):
        radius_query([], 0.0, 0.0, 0.0)
