Create `routes.py` in this directory with:

    cheapest(n, flights, src, dst, max_stops) -> tuple[int, list[int]] | None

- Cities are `0..n-1`. `flights` is a list of `(from, to, price)` with positive integer prices; several flights may join the same pair, and flights are one-way.
- Return the lowest total price of a trip from `src` to `dst` that uses at most `max_stops` intermediate stops (so at most `max_stops + 1` flights), together with the list of cities visited, from `src` to `dst` inclusive.
- Among trips of the lowest price, return one with the fewest flights; among those, the lexicographically smallest city list.
- `src == dst` returns `(0, [src])`. No such trip returns `None`. `max_stops < 0` raises `ValueError`.
- A trip may visit a city more than once if that is what the rules above select.

It must handle n = 200 with 5,000 flights quickly (well under a second). Standard library only.
