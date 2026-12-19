"""Interval helpers: merge ranges, find free gaps inside a day."""


def merge(intervals):
    """Union of intervals as sorted disjoint tuples; overlapping or touching ones merge."""
    out = []
    for start, end in sorted(tuple(iv) for iv in intervals):
        if start >= end:
            raise ValueError(f"interval needs start < end, got {(start, end)}")
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def free_slots(busy, day_start, day_end, min_len):
    """Maximal gaps of length >= min_len in [day_start, day_end) not covered by busy."""
    if day_start >= day_end:
        raise ValueError("day_start must be < day_end")
    if min_len < 1:
        raise ValueError("min_len must be >= 1")
    in_day = [(max(s, day_start), min(e, day_end)) for s, e in busy]
    cursor = day_start
    slots = []
    for start, end in merge([iv for iv in in_day if iv[0] < iv[1]]):
        if start > cursor:
            slots.append((cursor, start))
        cursor = end
    if cursor < day_end:
        slots.append((cursor, day_end))
    return [slot for slot in slots if slot[1] - slot[0] >= min_len]


if __name__ == "__main__":
    assert merge([(1, 5), (5, 9), (2, 3)]) == [(1, 9)]
    assert merge([(3, 4), (0, 2), [7, 8]]) == [(0, 2), (3, 4), (7, 8)]
    assert free_slots([(10, 20), (5, 8)], 0, 30, 5) == [(0, 5), (20, 30)]
    assert free_slots([(10, 20), (5, 8)], 0, 30, 2) == [(0, 5), (8, 10), (20, 30)]
    assert free_slots([(10, 20)], 0, 30, 11) == []
    assert free_slots([(-5, 100)], 0, 30, 1) == []
    for call, args in ((merge, ([(2, 2)],)), (merge, ([(5, 1)],)),
                       (free_slots, ([], 5, 5, 1)), (free_slots, ([], 0, 10, 0))):
        try:
            call(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{call.__name__}{args} should raise")
    print("ok")
