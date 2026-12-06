"""Sliding-window rate limiter (pure Python, no web framework)."""
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    """Allow at most `limit` hits per `window` seconds for each key (e.g. an IP)."""

    def __init__(self, limit=60, window=60.0, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self._hits = defaultdict(deque)

    def check(self, key):
        """Register a hit. Return (allowed, retry_after_seconds)."""
        now = self.clock()
        self._prune(now)
        hits = self._hits[key]
        if len(hits) >= self.limit:
            retry_after = max(1, int(self.window - (now - hits[0])) + 1)
            return False, retry_after
        hits.append(now)
        return True, 0

    def _prune(self, now):
        """Drop expired hits so memory does not grow without bound."""
        for key in list(self._hits):
            hits = self._hits[key]
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if not hits:
                del self._hits[key]
