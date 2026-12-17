"""Switching features per chat: commands, scheduled posts and report blocks."""

from __future__ import annotations

import functools
import random
from collections.abc import Callable, Coroutine, Sequence
from datetime import date, datetime
from typing import Any

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.domain.modules import Module
from holisbot.domain.time import ChatClock
from holisbot.handlers.base import BaseHandler
from holisbot.rendering.flavour import module_off_text
from holisbot.services.editions import EditionContext, EditionSection
from holisbot.services.scheduler import ScheduledTask

Command = Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]


def gated(app: AppContext, module: Module, command: Command) -> Command:
    """The command, or a hint on how to switch it on in this chat."""
    base = BaseHandler(app)

    @functools.wraps(command)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = base.chat_id(update)
        if chat_id is None:
            return
        if await app.flavour.module_on(chat_id, module):
            await command(update, context)
        else:
            await base.reply(update, module_off_text(module))

    return wrapper


class GatedEditionSection:
    def __init__(self, app: AppContext, module: Module, section: EditionSection) -> None:
        self._app, self._module, self._section = app, module, section
        self.name, self.order, self.optional = section.name, section.order, section.optional

    async def build(self, context: EditionContext) -> str | None:
        if not await self._app.flavour.module_on(context.chat_id, self._module):
            return None
        return await self._section.build(context)


class GatedTask:
    """A scheduled task that does nothing, and posts nothing, where it is off."""

    def __init__(self, app: AppContext, module: Module, task: ScheduledTask) -> None:
        self._app, self._module, self._task = app, module, task
        self.name, self.catch_up = task.name, task.catch_up

    def due_periods(self, clock: ChatClock, now: datetime, *, catch_up: bool) -> Sequence[date]:
        return self._task.due_periods(clock, now, catch_up=catch_up)

    def period_end(self, period: date) -> date:
        return self._task.period_end(period)

    async def compute(self, chat_id: int, period: date, rng: random.Random) -> None:
        if await self._app.flavour.module_on(chat_id, self._module):
            await self._task.compute(chat_id, period, rng)

    async def render(self, chat_id: int, period: date) -> str:
        if not await self._app.flavour.module_on(chat_id, self._module):
            return ""
        return await self._task.render(chat_id, period)
