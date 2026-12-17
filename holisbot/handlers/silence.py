"""Modo silencio: the repeating job that nudges quiet chats."""

from __future__ import annotations

from collections.abc import Sequence

from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.db.silence import LastMessageRepository
from holisbot.domain.modules import Module
from holisbot.handlers.base import BaseHandler
from holisbot.services.silence import SilenceService


def build_silence_service(app: AppContext, chat_ids: Sequence[int]) -> SilenceService:
    return SilenceService(
        LastMessageRepository(app.db),
        app.messages,
        app.users,
        app.jobs,
        app.clock,
        app.settings.silence,
        app.flavour,
        chat_ids=chat_ids,
        retention_days=app.settings.app.retention_days,
    )


class SilenceHandlers(BaseHandler):
    async def tick(self, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Only the served chats that switched it on."""

        async def send(chat_id: int, text: str) -> None:
            await self.say(context, chat_id, text)

        chats = [
            chat_id
            for chat_id in sorted(self.app.settings.telegram.allowed_chat_ids)
            if await self.app.flavour.module_on(chat_id, Module.SILENCE)
        ]
        await build_silence_service(self.app, chats).check(send)
