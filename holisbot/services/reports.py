"""Report builders shared by commands and scheduled deliveries.

The command handlers and the job runner used to fetch, summarise and render with
the same three lines. Keeping the sequence here means a scheduled report and
``/stats`` can never drift apart.
"""

from __future__ import annotations

import logging
import random
from collections.abc import Awaitable, Callable, Sequence
from datetime import date, datetime, timedelta

from holisbot.domain.modules import Module
from holisbot.domain.ports import MessageStore
from holisbot.domain.stats import summarize_day, summarize_range
from holisbot.domain.time import ChatClock
from holisbot.rendering.reports import day_report, week_report
from holisbot.rendering.roasts import roast_section
from holisbot.rendering.titles import titles_section
from holisbot.services.roasts import RoastService
from holisbot.services.scheduler import CatchUp, CatchUpMode
from holisbot.services.titles import TitleService

logger = logging.getLogger(__name__)

ModuleSwitch = Callable[[int, Module], Awaitable[bool]]


async def day_report_for(messages: MessageStore, chat_id: int, day: date) -> str:
    """Render the daily report for ``day`` in ``chat_id``."""
    return day_report(summarize_day(day, await messages.for_day(chat_id, day)))


async def week_report_for(
    messages: MessageStore,
    chat_id: int,
    start: date,
    *,
    sections: Sequence[str] = (),
) -> str:
    """Render the Monday-Sunday report that starts on ``start``."""
    end = start + timedelta(days=6)
    return week_report(
        summarize_range(start, end, await messages.for_range(chat_id, start, end)),
        sections=sections,
    )


class DailyReportTask:
    """The completed local day, delivered at 00:00:05."""

    name = "daily"
    catch_up = CatchUp(mode=CatchUpMode.LATEST)

    def __init__(self, messages: MessageStore) -> None:
        self._messages = messages

    def due_periods(
        self,
        clock: ChatClock,
        now: datetime,
        *,
        catch_up: bool,
    ) -> Sequence[date]:
        # At 00:00:05 the previous day is complete, including 23:59.
        return [clock.today() - timedelta(days=1)]

    def period_end(self, period: date) -> date:
        return period

    async def compute(
        self,
        chat_id: int,
        period: date,
        rng: random.Random,
    ) -> None:
        return None

    async def render(self, chat_id: int, period: date) -> str:
        return await day_report_for(self._messages, chat_id, period)


class WeeklyReportTask:
    """The completed Monday-Sunday week, delivered on Monday at 00:00:05."""

    name = "weekly"
    catch_up = CatchUp(mode=CatchUpMode.WINDOW, max_age=timedelta(days=2))

    def __init__(
        self,
        messages: MessageStore,
        titles: TitleService | None = None,
        roasts: RoastService | None = None,
        *,
        module_on: ModuleSwitch | None = None,
    ) -> None:
        self._messages = messages
        self._titles = titles
        self._roasts = roasts
        self._module_on = module_on

    async def _on(self, chat_id: int, module: Module) -> bool:
        return self._module_on is None or await self._module_on(chat_id, module)

    def due_periods(
        self,
        clock: ChatClock,
        now: datetime,
        *,
        catch_up: bool,
    ) -> Sequence[date]:
        today = clock.today()
        if catch_up:
            # Monday or Tuesday only. On Tuesday the completed week is the one
            # that ended two days ago, not the current week's Monday.
            if today.weekday() > 1:
                return []
        elif today.weekday() != 0:
            return []
        last_sunday = today - timedelta(days=today.weekday() + 1)
        return [clock.week_start(last_sunday)]

    def period_end(self, period: date) -> date:
        return period + timedelta(days=6)

    async def compute(
        self,
        chat_id: int,
        period: date,
        rng: random.Random,
    ) -> None:
        if self._titles is not None:
            try:
                await self._titles.award_week(chat_id, period)
            except Exception:
                # The titles are a garnish: a broken award must not hold back the
                # weekly report. /apodos awards the week later if it is missing.
                logger.exception("weekly titles failed for chat %s week %s", chat_id, period)
        if self._roasts is not None and await self._on(chat_id, Module.ROAST):
            try:
                await self._roasts.roast_week(chat_id, period, rng)
            except Exception:
                # Same for the roast: the report goes out without it.
                logger.exception("weekly roast failed for chat %s week %s", chat_id, period)

    async def render(self, chat_id: int, period: date) -> str:
        sections: list[str] = []
        if self._titles is not None and await self._on(chat_id, Module.TITLES):
            try:
                block = titles_section(await self._titles.for_week(chat_id, period))
            except Exception:
                logger.exception("could not read weekly titles for chat %s", chat_id)
                block = None
            if block:
                sections.append(block)
        if self._roasts is not None and await self._on(chat_id, Module.ROAST):
            try:
                roast = roast_section(await self._roasts.for_week(chat_id, period))
            except Exception:
                logger.exception("could not read the weekly roast for chat %s", chat_id)
                roast = None
            if roast:
                sections.append(roast)
        return await week_report_for(self._messages, chat_id, period, sections=sections)
