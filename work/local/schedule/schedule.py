def merge(intervals):
    pairs = []
    for start, end in intervals:
        if start >= end:
            raise ValueError(f"interval start must be < end, got ({start}, {end})")
        pairs.append((start, end))
    pairs.sort()
    out = []
    for start, end in pairs:
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def free_slots(busy, day_start, day_end, min_len):
    if day_start >= day_end:
        raise ValueError("day_start must be < day_end")
    if min_len < 1:
        raise ValueError("min_len must be >= 1")
    pairs = []
    for start, end in busy:
        if start >= end:
            raise ValueError(f"interval start must be < end, got ({start}, {end})")
        pairs.append((start, end))
    pairs.sort()
    out = []
    cursor = day_start
    for start, end in pairs:
        if end <= day_start:
            continue
        if start > cursor:
            gap_end = min(start, day_end)
            if gap_end - cursor >= min_len:
                out.append((cursor, gap_end))
            cursor = max(cursor, end)
        else:
            cursor = max(cursor, end)
        if cursor >= day_end:
            break
    if cursor < day_end and day_end - cursor >= min_len:
        out.append((cursor, day_end))
    return out
