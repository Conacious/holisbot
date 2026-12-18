"""Short-lived memory for reports whose text cannot be rebuilt from the database.

A window report carries a summary written by the LLM: it is kept for a few
hours so that "Ver detalle" shows the same words. After a restart, or after the
time is up, the button says so instead of paying for a new summary.
"""

from __future__ import annotations

import secrets
import time
from collections.abc import Callable

DEFAULT_TTL = 6 * 60 * 60
DEFAULT_LIMIT = 300


class ReportCache:
    def __init__(
        self,
        *,
        ttl: float = DEFAULT_TTL,
        limit: int = DEFAULT_LIMIT,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._ttl = ttl
        self._limit = limit
        self._clock = clock
        self._entries: dict[str, tuple[float, int, str]] = {}

    def put(self, chat_id: int, text: str) -> str:
        """Remember ``text`` for ``chat_id`` and return the token that finds it."""
        now = self._clock()
        self._entries = {token: entry for token, entry in self._entries.items() if entry[0] > now}
        while len(self._entries) >= self._limit:
            oldest = min(self._entries, key=lambda token: self._entries[token][0])
            del self._entries[oldest]

        token = secrets.token_urlsafe(6)
        self._entries[token] = (now + self._ttl, chat_id, text)
        return token

    def get(self, chat_id: int, token: str) -> str | None:
        """The text, if it is still fresh and was stored for this same chat."""
        entry = self._entries.get(token)
        if entry is None:
            return None
        expires, owner, text = entry
        if expires <= self._clock() or owner != chat_id:
            return None
        return text
