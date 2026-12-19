"""Interval merging and free-slot search over half-open minute intervals."""


def merge(intervals):
    out = []
    for start, end in sorted(intervals):
        if start >= end:
            raise ValueError(f"invalid interval ({start}, {end})")
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def free_slots(busy, day_start, day_end, min_len):
    if day_start >= day_end:
        raise ValueError("day_start must be before day_end")
    if min_len < 1:
        raise ValueError("min_len must be >= 1")
    slots = []
    cursor = day_start
    for start, end in merge(busy):
        if start >= day_end:
            break
        if start - cursor >= min_len:
            slots.append((cursor, start))
        cursor = max(cursor, end)
    if day_end - cursor >= min_len:
        slots.append((cursor, day_end))
    return slots


if __name__ == "__main__":
    assert merge([]) == []
    assert merge([(5, 7), (1, 3), (2, 4)]) == [(1, 4), (5, 7)]
    assert merge([(1, 2), (2, 3)]) == [(1, 3)]  # touching
    assert merge([(1, 10), (2, 3)]) == [(1, 10)]
    assert merge([[1, 2]]) == [(1, 2)]
    for bad in ([(3, 3)], [(4, 1)], [(0, 1), (2, 2)]):
        try:
            merge(bad)
            raise AssertionError(bad)
        except ValueError:
            pass

    assert free_slots([], 0, 10, 1) == [(0, 10)]
    assert free_slots([(2, 4), (6, 7)], 0, 10, 1) == [(0, 2), (4, 6), (7, 10)]
    assert free_slots([(2, 4), (6, 7)], 0, 10, 3) == [(7, 10)]
    assert free_slots([(6, 7), (2, 4), (3, 5)], 0, 10, 2) == [(0, 2), (7, 10)]
    assert free_slots([(-5, 2), (8, 20)], 0, 10, 1) == [(2, 8)]
    assert free_slots([(-5, 20)], 0, 10, 1) == []
    assert free_slots([(-5, -1), (12, 20)], 0, 10, 1) == [(0, 10)]
    assert free_slots([(0, 3), (3, 5)], 0, 10, 1) == [(5, 10)]
    assert free_slots([(4, 5)], 0, 10, 4) == [(0, 4), (5, 10)]
    assert free_slots([(4, 5)], 0, 10, 5) == [(5, 10)]
    for args in (([], 5, 5, 1), ([], 6, 5, 1), ([], 0, 5, 0), ([(2, 1)], 0, 5, 1)):
        try:
            free_slots(*args)
            raise AssertionError(args)
        except ValueError:
            pass

    import random
    rng = random.Random(0)
    for _ in range(2000):
        busy = []
        for _ in range(rng.randint(0, 6)):
            s = rng.randint(-5, 25)
            busy.append((s, s + rng.randint(1, 8)))
        ds = rng.randint(-3, 10)
        de = ds + rng.randint(1, 15)
        m = rng.randint(1, 5)
        covered = [any(s <= t < e for s, e in busy) for t in range(ds, de)]
        want, t = [], ds
        while t < de:
            if covered[t - ds]:
                t += 1
                continue
            u = t
            while u < de and not covered[u - ds]:
                u += 1
            if u - t >= m:
                want.append((t, u))
            t = u
        assert free_slots(busy, ds, de, m) == want, (busy, ds, de, m)
        merged = merge(busy)
        assert all(a[1] < b[0] for a, b in zip(merged, merged[1:]))
        assert all(any(s <= t < e for s, e in merged) == any(s <= t < e for s, e in busy) for t in range(-6, 35))
    print("schedule ok")
