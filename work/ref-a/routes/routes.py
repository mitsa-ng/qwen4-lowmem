"""Cheapest flight route with a stop limit."""


def cheapest(n, flights, src, dst, max_stops):
    """Lowest-price trip src -> dst with at most max_stops + 1 flights, as (price, cities).

    Ties: fewest flights, then lexicographically smallest city list. None if no trip exists.
    """
    if max_stops < 0:
        raise ValueError("max_stops must be >= 0")
    if not (0 <= src < n and 0 <= dst < n):
        raise ValueError("src and dst must be cities in 0..n-1")
    if src == dst:
        return (0, [src])

    adj = [[] for _ in range(n)]
    for a, b, price in flights:
        adj[a].append((b, price))

    # Bellman-Ford by number of flights. Layer k keeps, per city, the best (price, path) using
    # exactly k flights, but only if its price beats every earlier layer: a state that costs at
    # least as much as one with fewer flights can never win (prices are positive), so this also
    # bounds the layers to n - 1. Paths are compared through ranks: within a layer, path order
    # equals (rank of parent's path in the previous layer, city).
    best = [float("inf")] * n
    best[src] = 0
    frontier = {src: 0}
    rank = {src: 0}
    parents = []  # parents[k - 1][city] = previous city on the layer-k path
    found = 0
    for k in range(1, max_stops + 2):
        cand = {}
        for u, cost_u in frontier.items():
            r = rank[u]
            for v, price in adj[u]:
                c = cost_u + price
                if c < best[v] and (v not in cand or (c, r) < cand[v][:2]):
                    cand[v] = (c, r, u)
        if not cand:
            break
        for v, (c, _, _) in cand.items():
            best[v] = c
        parents.append({v: u for v, (_, _, u) in cand.items()})
        if dst in cand:
            found = k
        rank = {v: i for i, v in enumerate(sorted(cand, key=lambda v: (cand[v][1], v)))}
        frontier = {v: c for v, (c, _, _) in cand.items()}

    if not found:
        return None
    path = [dst]
    for k in range(found, 0, -1):
        path.append(parents[k - 1][path[-1]])
    return (best[dst], path[::-1])


if __name__ == "__main__":
    import random
    import time

    def brute(n, flights, src, dst, max_stops):
        if src == dst:
            return (0, [src])
        best = None
        stack = [(0, [src])]
        while stack:
            cost, path = stack.pop()
            if len(path) - 1 == max_stops + 1:
                continue
            for a, b, p in flights:
                if a == path[-1]:
                    cand = (cost + p, path + [b])
                    if b == dst:
                        key = (cand[0], len(cand[1]), cand[1])
                        if best is None or key < (best[0], len(best[1]), best[1]):
                            best = cand
                    stack.append(cand)
        return best

    assert cheapest(3, [(0, 1, 100), (1, 2, 100), (0, 2, 500)], 0, 2, 1) == (200, [0, 1, 2])
    assert cheapest(3, [(0, 1, 100), (1, 2, 100), (0, 2, 500)], 0, 2, 0) == (500, [0, 2])
    assert cheapest(3, [(0, 1, 1), (1, 2, 1), (0, 2, 2)], 0, 2, 5) == (2, [0, 2])  # fewest flights
    assert cheapest(4, [(0, 2, 1), (2, 3, 1), (0, 1, 1), (1, 3, 1)], 0, 3, 1) == (2, [0, 1, 3])  # lex
    assert cheapest(2, [(1, 0, 1)], 0, 1, 3) is None
    assert cheapest(2, [], 1, 1, 0) == (0, [1])
    assert cheapest(2, [(0, 1, 5), (0, 1, 3)], 0, 1, 0) == (3, [0, 1])
    try:
        cheapest(2, [], 0, 1, -1)
        raise AssertionError
    except ValueError:
        pass

    rng = random.Random(1)
    for trial in range(3000):
        n = rng.randint(1, 6)
        flights = [(rng.randrange(n), rng.randrange(n), rng.randint(1, 4)) for _ in range(rng.randint(0, 12))]
        src, dst, k = rng.randrange(n), rng.randrange(n), rng.randint(0, 4)
        assert cheapest(n, flights, src, dst, k) == brute(n, flights, src, dst, k), (n, flights, src, dst, k)

    for prices in ((1, 1000), (1, 1), (1, 2)):
        n = 200
        flights = [(rng.randrange(n), rng.randrange(n), rng.randint(*prices)) for _ in range(5000)]
        start = time.perf_counter()
        for s in range(10):
            cheapest(n, flights, s, n - 1 - s, 10**9)
        assert (time.perf_counter() - start) / 10 < 0.1
    # worst case for layer count: a long chain plus expensive shortcuts
    n = 200
    flights = [(i, i + 1, 1) for i in range(n - 1)] + [(i, j, 10**6) for i in range(0, n, 7) for j in range(0, n, 8)]
    flights = flights[:5000]
    start = time.perf_counter()
    assert cheapest(n, flights, 0, n - 1, 10**9) == (n - 1, list(range(n)))
    assert time.perf_counter() - start < 0.5
    print("routes ok")
