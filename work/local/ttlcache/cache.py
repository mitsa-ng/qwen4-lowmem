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
        self._clock = clock
        self._data: OrderedDict = OrderedDict()

    def _expired(self, key) -> bool:
        _, ts = self._data[key]
        return self._clock() - ts >= self.ttl

    def _drop_expired(self) -> None:
        now = self._clock()
        for key in [k for k, (_, ts) in self._data.items() if now - ts >= self.ttl]:
            del self._data[key]

    def set(self, key, value) -> None:
        now = self._clock()
        if key in self._data:
            self._data.move_to_end(key)
            self._data[key] = (value, now)
            return
        if len(self._data) >= self.maxsize:
            self._drop_expired()
            if len(self._data) >= self.maxsize:
                self._data.popitem(last=False)
        self._data[key] = (value, now)

    def get(self, key, default=None):
        entry = self._data.get(key)
        if entry is None or self._clock() - entry[1] >= self.ttl:
            return default
        self._data.move_to_end(key)
        return entry[0]

    def delete(self, key) -> bool:
        entry = self._data.get(key)
        if entry is None or self._clock() - entry[1] >= self.ttl:
            return False
        del self._data[key]
        return True

    def __len__(self) -> int:
        self._drop_expired()
        return len(self._data)

    def __contains__(self, key) -> bool:
        entry = self._data.get(key)
        return entry is not None and self._clock() - entry[1] < self.ttl

    def keys(self) -> list:
        self._drop_expired()
        return list(self._data)
