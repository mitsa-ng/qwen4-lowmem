Create `schedule.py` in this directory with two functions. Times are integers (minutes); an interval is a tuple `(start, end)` with `start < end`, covering `start <= t < end`. Intervals may be given as tuples or 2-element lists; results always contain tuples.

- `merge(intervals) -> list[tuple[int, int]]`: the union of the intervals as a sorted list of disjoint intervals. Intervals that overlap or touch (`end == next start`) are merged. An interval with `start >= end` raises `ValueError`.
- `free_slots(busy, day_start, day_end, min_len) -> list[tuple[int, int]]`: the maximal gaps inside `[day_start, day_end)` not covered by any busy interval, in order, keeping only gaps of length `>= min_len`. Busy intervals may be unsorted, overlap each other, and extend outside the day. `day_start >= day_end` or `min_len < 1` raises `ValueError`.

Standard library only.
