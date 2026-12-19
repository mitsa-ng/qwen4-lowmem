def cheapest(n, flights, src, dst, max_stops):
    if max_stops < 0:
        raise ValueError
    if src == dst:
        return (0, [src])
    edge = {}
    for a, b, p in flights:
        if (a, b) not in edge or p < edge[(a, b)]:
            edge[(a, b)] = p
    cur = {src: (0, [src])}            # city -> best (cost, path) using exactly j flights
    best = None
    for j in range(1, max_stops + 2):
        nxt = {}
        for (a, b), p in edge.items():
            if a in cur:
                cand = (cur[a][0] + p, cur[a][1] + [b])
                if b not in nxt or cand < nxt[b]:
                    nxt[b] = cand
        if dst in nxt and (best is None or nxt[dst][0] < best[0]):
            best = nxt[dst]
        cur = nxt
        if not cur:
            break
    return None if best is None else (best[0], best[1])
