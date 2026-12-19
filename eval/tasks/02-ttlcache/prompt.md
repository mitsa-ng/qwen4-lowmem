Create `cache.py` in this directory with a class `TTLCache`:

- `TTLCache(maxsize: int, ttl: float, clock=time.monotonic)`; `maxsize < 1` or `ttl <= 0` raises `ValueError`.
- `set(key, value)`: stores the value; it expires `ttl` seconds after this call. Setting an existing key replaces the value, restarts its ttl and makes it the most recently used.
- `get(key, default=None)`: returns the value and makes the key the most recently used; an expired or missing key returns `default`. An entry is expired when `clock() - time_set >= ttl`.
- `delete(key) -> bool`: True if a live (not expired) entry was removed.
- `len(cache)`: the number of live entries.
- `key in cache`: True for a live entry; it does not change the recency order.
- When a `set` of a new key would exceed `maxsize`, expired entries are dropped first; if the cache is still full, the least recently used live entry is evicted.
- `keys() -> list`: live keys from least to most recently used.

Use only the standard library. All time must come from the injected `clock`.
