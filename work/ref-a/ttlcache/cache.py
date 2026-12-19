"""LRU cache whose entries expire a fixed time after they are set."""
import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, maxsize: int, ttl: float, clock=time.monotonic):
        if maxsize < 1:
            raise ValueError("maxsize must be >= 1")
        if ttl <= 0:
            raise ValueError("ttl must be > 0")
        self.maxsize = maxsize
        self.ttl = ttl
        self.clock = clock
        self._data = OrderedDict()  # key -> (value, time_set), least recently used first

    def _live(self, key, now):
        entry = self._data.get(key)
        return entry is not None and now - entry[1] < self.ttl

    def _purge(self, now):
        for key in [k for k in self._data if not self._live(k, now)]:
            del self._data[key]

    def set(self, key, value):
        now = self.clock()
        if key not in self._data and len(self._data) >= self.maxsize:
            self._purge(now)
            if len(self._data) >= self.maxsize:
                self._data.popitem(last=False)
        self._data[key] = (value, now)
        self._data.move_to_end(key)

    def get(self, key, default=None):
        if not self._live(key, self.clock()):
            self._data.pop(key, None)
            return default
        self._data.move_to_end(key)
        return self._data[key][0]

    def delete(self, key) -> bool:
        live = self._live(key, self.clock())
        self._data.pop(key, None)
        return live

    def __len__(self):
        self._purge(self.clock())
        return len(self._data)

    def __contains__(self, key):
        return self._live(key, self.clock())

    def keys(self) -> list:
        now = self.clock()
        return [k for k in self._data if self._live(k, now)]


if __name__ == "__main__":
    t = [0.0]
    clock = lambda: t[0]

    for bad in ((0, 1), (1, 0), (1, -1)):
        try:
            TTLCache(*bad, clock=clock)
            raise AssertionError(bad)
        except ValueError:
            pass

    c = TTLCache(2, 10, clock=clock)
    assert c.get("x") is None and c.get("x", 5) == 5 and len(c) == 0 and "x" not in c
    c.set("a", 1)
    c.set("b", 2)
    assert c.keys() == ["a", "b"]
    assert c.get("a") == 1 and c.keys() == ["b", "a"]   # get refreshes recency
    assert "b" in c and c.keys() == ["b", "a"]           # `in` does not
    t[0] = 5.0
    c.set("c", 3)                                        # evicts LRU "b"
    assert c.keys() == ["a", "c"] and "b" not in c

    t[0] = 9.999
    assert "a" in c and len(c) == 2
    t[0] = 10.0                                          # exactly ttl -> expired
    assert "a" not in c and c.get("a", "gone") == "gone" and c.keys() == ["c"] and len(c) == 1

    c.set("c", 33)                                       # replace at t=10 restarts ttl
    t[0] = 19.9
    assert c.get("c") == 33
    t[0] = 20.0
    assert c.get("c") is None

    # a full cache drops expired entries before evicting a live LRU one
    t[0] = 0.0
    c = TTLCache(3, 10, clock=clock)
    c.set("old", 0)
    t[0] = 5.0
    c.set("x", 1)
    c.set("y", 2)
    assert c.get("old") == 0                             # "old" is now MRU but set at t=0
    t[0] = 10.0
    c.set("z", 3)                                        # "old" expired: dropped, "x" survives
    assert c.keys() == ["x", "y", "z"]
    c.set("w", 4)                                        # nothing expired: evict LRU "x"
    assert c.keys() == ["y", "z", "w"]
    c.set("y", 22)                                       # replace existing: no eviction, becomes MRU
    assert c.keys() == ["z", "w", "y"] and len(c) == 3

    assert c.delete("z") is True and c.delete("z") is False and c.delete("nope") is False
    t[0] = 20.0
    assert c.delete("w") is False and "w" not in c       # expired: not a live removal
    assert c.keys() == [] and len(c) == 0

    calls = []
    c = TTLCache(1, 1, clock=lambda: calls.append(1) or 0.0)
    c.set(1, 1); c.get(1); 1 in c; len(c); c.keys(); c.delete(1)
    assert calls, "clock must be used"
    print("ttlcache ok")
