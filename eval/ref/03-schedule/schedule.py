def merge(intervals):
    out = []
    for s, e in sorted(tuple(x) for x in intervals):
        if s >= e:
            raise ValueError
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def free_slots(busy, day_start, day_end, min_len):
    if day_start >= day_end or min_len < 1:
        raise ValueError
    out, t = [], day_start
    for s, e in merge(busy):
        if s > t and min(s, day_end) - t >= min_len:
            out.append((t, min(s, day_end)))
        t = max(t, e)
        if t >= day_end:
            break
    if day_end - t >= min_len:
        out.append((t, day_end))
    return out
