import time
from collections import Counter, deque
from typing import NamedTuple

from app.models.events import RecentChangeEvent

WINDOW_SECONDS = 300.0
EDITS_PER_MINUTE_WINDOW_SECONDS = 60.0
TOP_PAGES_LIMIT = 10


class _Record(NamedTuple):
    arrival_time: float
    wiki: str
    title: str


class StatsEngine:
    def __init__(self) -> None:
        self._records: deque[_Record] = deque()

    def record(self, event: RecentChangeEvent) -> None:
        if not event.is_qualifying:
            return
        self._records.append(_Record(time.monotonic(), event.wiki, event.title))

    def snapshot(self) -> dict:
        self._evict_stale()
        now = time.monotonic()

        return {
            "global": self._compute(self._records, now),
            "by_wiki": {
                wiki: self._compute(records, now)
                for wiki, records in self._group_by_wiki().items()
            },
        }

    def _evict_stale(self) -> None:
        cutoff = time.monotonic() - WINDOW_SECONDS
        while self._records and self._records[0].arrival_time < cutoff:
            self._records.popleft()

    def _group_by_wiki(self) -> dict[str, list[_Record]]:
        groups: dict[str, list[_Record]] = {}
        for r in self._records:
            groups.setdefault(r.wiki, []).append(r)
        return groups

    @staticmethod
    def _compute(records, now: float) -> dict:
        recent_cutoff = now - EDITS_PER_MINUTE_WINDOW_SECONDS
        edits_per_minute = sum(1 for r in records if r.arrival_time >= recent_cutoff)
        top_pages = Counter(r.title for r in records).most_common(TOP_PAGES_LIMIT)
        return {
            "edits_per_minute": edits_per_minute,
            "top_pages": [{"title": title, "count": count} for title, count in top_pages],
        }
