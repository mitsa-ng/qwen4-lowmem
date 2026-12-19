def cheapest(n, flights, src, dst, max_stops):
    if max_stops < 0:
        raise ValueError("max_stops must be non-negative")
    if src == dst:
        return (0, [src])

    INF = float("inf")
    # Positive-priced cycles never appear in a minimum-price trip, so
    # capping stops at n-1 is safe.
    cap = min(max_stops, n - 1)
    size = (cap + 1) * n
    price = [INF] * size
    hops = [0] * size
    par = [-1] * size  # parent index, or -1 for the source
    price[src] = 0.0
    par[src] = -2  # sentinel: root

    adj = [[] for _ in range(n)]
    for u, v, p in flights:
        adj[u].append((v, p))

    def path(idx):
        out = []
        while idx != src:
            out.append(idx % n)
            idx = par[idx]
        out.append(src)
        out.reverse()
        return tuple(out)

    best_dst = INF  # any extension adds positive price, so states at or
    # above this can never improve the answer
    for s in range(cap):
        di = price[s * n + dst]
        if di < best_dst:
            best_dst = di
        base = s * n
        nb = base + n
        for u in range(n):
            i = base + u
            pu = price[i]
            if pu == INF or pu >= best_dst:
                continue
            hu = hops[i] + 1
            for v, w in adj[u]:
                j = nb + v
                np_ = pu + w
                cur = price[j]
                if np_ < cur or (
                    np_ == cur
                    and (
                        hu < hops[j]
                        or (hu == hops[j] and path(j) > path(i) + (v,))
                    )
                ):
                    price[j] = np_
                    hops[j] = hu
                    par[j] = i

    best_i = -1
    best_key = None
    for s in range(cap + 1):
        i = s * n + dst
        if price[i] == INF:
            continue
        key = (price[i], hops[i], path(i))
        if best_key is None or key < best_key:
            best_key = key
            best_i = i
    if best_i < 0:
        return None
    return (int(best_key[0]), list(path(best_i)))