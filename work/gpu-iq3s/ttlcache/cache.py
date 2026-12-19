import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, maxsize: int, ttl: float, clock=time.monotonic):
        if maxsize < 1:
            raise ValueError("maxsize must be >= 1")
        if ttl <= 0:
            raise ValueError("ttl must be > 0")
        self._maxsize = maxsize
        self._ttl = ttl
        self._clock = clock
        self._data = OrderedDict()  # key -> [value, time_set]

    def _live(self, key):
        entry = self._data.get(key)
        if entry is None:
            return None
        if self._clock() - entry[1] >= self._ttl:
            del self._data[key]
            return None
        return entry

    def set(self, key, value):
        if key in self._data:
            self._data[key] = [value, self._clock()]
            self._data.move_to_end(key)
            return
        self._purge_expired()
        while len(self._data) >= self._maxsize:
            self._data.popitem(last=False)
        self._data[key] = [value, self._clock()]

    def _purge_expired(self):
        for k in list(self._data):
            self._live(k)

    def get(self, key, default=None):
        entry = self._live(key)
        if entry is None:
            return default
        self._data.move_to_end(key)
        return entry[0]

    def delete(self, key) -> bool:
        if self._live(key) is None:
            return False
        del self._data[key]
        return True

    def __len__(self):
        self._purge_expired()
        return len(self._data)

    def __contains__(self, key):
        return self._live(key) is not None

    def keys(self):
        self._purge_expired()
        return list(self._data.keys())
