# geohash-neighbors

Geohash encoding and decoding, the eight neighbouring cells, haversine distance, and a radius query
that filters by cell prefix before checking real distances. It also encodes the rule that makes such
a filter correct: the cell must be at least as large as the radius.

## Layout

```
geo/geohash.py       encode, decode, neighbours, cell sizes, precision_for_radius, radius_query
tests/test_geohash.py 10 tests: published geohashes, round trips, neighbours, brute-force agreement
demo.py             the runs whose output is below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
precision to cell size, and the cell Cairo falls in
  chars  height km  width km      cell
      4       19.6      39.1      stq4
      5        4.9       4.9     stq4y
      6        0.6       1.2    stq4yv
      7        0.2       0.2   stq4yv3
      8        0.0       0.0  stq4yv3j

cities and their 7-character cells
  Cairo       stq4yv3   decoded to 30.0442, 31.2362
  Alexandria  stt32zf   decoded to 31.2005, 29.9192
  Giza        stq4wpt   decoded to 30.0126, 31.2087
  Aswan       ssr3h9k   decoded to 24.0896, 32.8992

eight neighbours of Cairo's 6-character cell stq4yv:
  stq4ys stq4yu stq4zh stq4yt stq4zj stq4yw stq4yy stq4zn

radius to precision: the 3x3 block only covers the radius if a cell is that big
 radius km  precision   cell km
       1.0          5       4.9
       5.0          4      19.6
      10.0          4      19.6
      50.0          3     156.5

50 radius queries over 20000 points, 10.0 km, precision 4
  indexed (built once): 542.6 ms total, 10.85 ms each
  brute force:          783.6 ms total, 15.67 ms each
  identical answers: True
  hits on the first query: 992
```

`python -m pytest -q`:

```
10 passed in 0.03s
```

## What the numbers say

- Cell size halves in latitude every character and in longitude every two: precision 4 is 19.6 km
  tall, 5 is 4.9 km, 6 is 611 m, 7 is 153 m and 8 is 19 m. Cairo's 7-character cell is `stq4yv3` and
  decodes back to 30.0442, 31.2362.
- The eight neighbours of Cairo's 6-character cell are eight distinct adjacent cells, all within
  5 km of the city centre.
- Choosing the precision from the radius matters: a 10 km radius needs precision 4, a 1 km radius
  needs 5, a 50 km radius needs 3. Passing a finer precision is rejected instead of silently missing
  points, which is exactly the bug this rule prevents.
- With an index built once, 50 radius queries over 20,000 points take 10.85 ms each against 15.67 ms
  for a full scan, and both return identical results. The gain is modest here because a 10 km radius
  needs 19.6 km cells, so many candidates survive the filter.

## Limits

- One ring of neighbours only, so the radius must fit inside a single cell. Larger radii need ring
  expansion, which is not implemented.
- Points near the poles and the antimeridian are handled for the neighbour maths but not tested.
- The query returns names and distances, not ids; there is no persistence or index structure beyond
  a dictionary keyed by cell.
- Haversine assumes a sphere: fine at city scale, off by up to about 0.5 percent against an
  ellipsoid.
