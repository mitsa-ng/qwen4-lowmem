import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, maxsize, ttl, clock=time.monotonic):
        if maxsize < 1 or ttl <= 0:
            raise ValueError
        self.maxsize, self.ttl, self.clock, self.d = maxsize, ttl, clock, OrderedDict()

    def _purge(self):
        now = self.clock()
        for k in [k for k, (_, t) in self.d.items() if now - t >= self.ttl]:
            del self.d[k]

    def set(self, key, value):
        self._purge()
        if key not in self.d and len(self.d) >= self.maxsize:
            self.d.popitem(last=False)
        self.d[key] = (value, self.clock())
        self.d.move_to_end(key)

    def get(self, key, default=None):
        self._purge()
        if key not in self.d:
            return default
        self.d.move_to_end(key)
        return self.d[key][0]

    def delete(self, key):
        self._purge()
        return self.d.pop(key, None) is not None

    def __len__(self):
        self._purge()
        return len(self.d)

    def __contains__(self, key):
        self._purge()
        return key in self.d

    def keys(self):
        self._purge()
        return list(self.d)
