"""Modo silencio: a nudge for a chat that has gone quiet.

The quiet period is derived from the last message and claimed in ``job_runs``,
so it fires at most once per period even across restarts. It quotes only what
the momento del día could quote.
"""

from __future__ import annotations

import logging
import random
from collections.abc import Awaitable, Callable, Sequence
from datetime import date, datetime, timedelta

from holisbot.config import SilenceConfig
from holisbot.db.silence import LastMessageRepository
from holisbot.domain.house import LineKind
from holisbot.domain.models import Message
from holisbot.domain.ports import FlavourStore, JobRunStore, MessageStore, UserStore
from holisbot.domain.silence import period_key, silence_due
from holisbot.domain.time import ChatClock
from holisbot.rendering.silence import (
    DEAD_CHAT_LINES,
    silence_line_text,
    silence_quote_text,
)
from holisbot.services.moments import Moment, first_quotable
from holisbot.services.scheduler import rng_for

logger = logging.getLogger(__name__)

# How far back the last message is looked for. A chat quiet for longer has
# already had its nudge for that period.
SILENCE_LOOKBACK = timedelta(days=7)
# "Old" quotes: at least a week old, at most a year.
QUOTE_MIN_AGE_DAYS = 7
QUOTE_MAX_AGE_DAYS = 365
# Too short to be a memorable quote ("ok", "jajaja").
QUOTE_MIN_CHARS = 12

Sender = Callable[[int, str], Awaitable[None]]


class SilenceService:
    def __init__(
        self,
        last_seen: LastMessageRepository,
        messages: MessageStore,
        users: UserStore,
        jobs: JobRunStore,
        clock: ChatClock,
        config: SilenceConfig,
        flavour: FlavourStore,
        *,
        chat_ids: Sequence[int],
        retention_days: int,
    ) -> None:
        self._last_seen = last_seen
        self._messages = messages
        self._users = users
        self._jobs = jobs
        self._clock = clock
        self._config = config
        self._flavour = flavour
        self._chat_ids = tuple(sorted(chat_ids))
        self._retention_days = retention_days

    async def check(self, send: Sender, now: datetime | None = None) -> int:
        """Nudge every opted-in chat whose quiet period is due. Returns how many."""
        moment = now or self._clock.now()
        sent = 0
        for chat_id in self._chat_ids:
            try:
                if await self._check_chat(chat_id, moment, send):
                    sent += 1
            except Exception:
                logger.exception("silence check failed for chat %s", chat_id)
        return sent

    async def _check_chat(self, chat_id: int, now: datetime, send: Sender) -> bool:
        last = await self._last_seen.last_message_at(chat_id, now - SILENCE_LOOKBACK)
        if last is None:
            return False
        config = self._config
        if not silence_due(
            last,
            now,
            self._clock.tz,
            hours=config.hours,
            wake_hour=config.wake_hour,
            sleep_hour=config.sleep_hour,
        ):
            return False

        # The quiet period is named after the message that started it, so a
        # new message opens a new period and nothing else does.
        key = period_key(chat_id, last)
        run_date = self._clock.local_date(last)
        if not await self._jobs.try_acquire(key, run_date, now):
            return False
        try:
            rng = rng_for(key)
            text = await self.render(chat_id, last, now, rng)
            await send(chat_id, text)
        except Exception:
            # Release so the next tick retries the same period.
            await self._jobs.release(key, run_date)
            raise
        await self._jobs.mark_done(key, run_date, now)
        return True

    async def render(self, chat_id: int, last: datetime, now: datetime, rng: random.Random) -> str:
        hours = int((now - last).total_seconds() // 3600)
        own = await self._flavour.texts(chat_id, LineKind.NUDGE)
        # Half the time, or an old enough chat would never see its own lines.
        if own and rng.random() < 0.5:
            return silence_line_text(hours, rng.choice(own))
        quote = await self.old_quote(chat_id, self._clock.local_date(now), rng)
        if quote is not None:
            return silence_quote_text(quote, hours)
        return silence_line_text(hours, rng.choice(own or DEAD_CHAT_LINES))

    async def old_quote(self, chat_id: int, today: date, rng: random.Random) -> Message | None:
        """A random quotable message from a week to a year ago, if retention kept one.

        Quotable means what the momento del día would quote: visible, never
        edited, with text, from someone who has not opted out. /forget already
        deleted the rest.
        """
        max_age = min(QUOTE_MAX_AGE_DAYS, self._retention_days)
        start = today - timedelta(days=max_age)
        end = today - timedelta(days=QUOTE_MIN_AGE_DAYS)
        if start > end:
            return None
        stored = await self._messages.for_range(chat_id, start, end)
        candidates = [
            Moment(message=message, replies=0, repliers=0)
            for message in stored
            if message.text and len(message.text.strip()) >= QUOTE_MIN_CHARS
        ]
        rng.shuffle(candidates)
        found = await first_quotable(candidates, self._users, start, end)
        return None if found is None else found.message
