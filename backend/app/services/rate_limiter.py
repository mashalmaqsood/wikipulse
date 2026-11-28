import time
from collections import deque

WINDOW_SECONDS = 60.0


class RateLimiter:
    def __init__(self, max_per_minute: int) -> None:
        self._max_per_minute = max_per_minute
        self._calls: deque[float] = deque()

    def _prune(self) -> None:
        cutoff = time.monotonic() - WINDOW_SECONDS
        while self._calls and self._calls[0] < cutoff:
            self._calls.popleft()

    def available(self) -> bool:
        self._prune()
        return len(self._calls) < self._max_per_minute

    def try_acquire(self) -> bool:
        self._prune()
        if len(self._calls) >= self._max_per_minute:
            return False
        self._calls.append(time.monotonic())
        return True
