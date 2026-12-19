def cheapest(n, flights, src, dst, max_stops):
    if max_stops < 0:
        raise ValueError("max_stops must be >= 0")
    if src == dst:
        return (0, [src])

    # An optimal trip never repeats a city (removing a cycle only lowers the
    # price), so more than n-1 flights can never win: cap the layer count.
    layers = min(max_stops + 2, n)

    # best[s][city] = (price, flights, path) of the best trip reaching city
    # with exactly s flights so far; tie-break: price, then flights, then path.
    best = [[None] * n for _ in range(layers)]
    best[0][src] = (0, 0, [src])

    for s in range(layers - 1):
        cur, nxt = best[s], best[s + 1]
        for u, v, p in flights:
            state = cur[u]
            if state is None:
                continue
            price, count, path = state
            cell = nxt[v]
            if cell is not None:
                if (price + p, count + 1) > (cell[0], cell[1]):
                    continue
                if (price + p, count + 1) == (cell[0], cell[1]) and path + [v] >= cell[2]:
                    continue
            nxt[v] = (price + p, count + 1, path + [v])

    result = None
    for s in range(layers):
        state = best[s][dst]
        if state is not None and (result is None or state < result):
            result = state
    return None if result is None else (result[0], result[2])
