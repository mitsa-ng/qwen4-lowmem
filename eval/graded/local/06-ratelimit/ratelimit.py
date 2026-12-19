import time


class TokenBucket:
    """A token bucket.

    - It starts full, with `capacity` tokens.
    - Tokens are added continuously at `rate` tokens per second (fractions count), never above `capacity`.
    - `allow(cost=1)` takes `cost` tokens and returns True when at least `cost` tokens are available;
      otherwise it takes nothing and returns False. `cost` must be > 0 (else ValueError); a cost above
      `capacity` can never be allowed and returns False.
    - `wait_time(cost=1)` is the number of seconds until `allow(cost)` could succeed: 0.0 when it could
      now, `float('inf')` when cost > capacity.
    - If the clock goes backwards, no tokens are added or removed, and refilling resumes from the new time.
    - `capacity` and `rate` must be > 0 (else ValueError).
    """

    def __init__(self, capacity, rate, clock=time.monotonic):
        if capacity <= 0 or rate <= 0:
            raise ValueError("capacity and rate must be positive")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.tokens = capacity
        self.last = clock()

    def _refill(self):
        now = self.clock()
        if now < self.last:
            # Clock went backwards: drop the stale reference, change nothing.
            self.last = now
            return
        elapsed = now - self.last
        self.last = now
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

    def allow(self, cost=1):
        if cost <= 0:
            raise ValueError("cost must be positive")
        self._refill()
        if cost > self.capacity:
            return False
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False

    def wait_time(self, cost=1):
        if cost > self.capacity:
            return float("inf")
        self._refill()
        if self.tokens >= cost:
            return 0.0
        return (cost - self.tokens) / self.rate
