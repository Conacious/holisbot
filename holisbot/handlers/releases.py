"""Telling each group, once, that a new version is running."""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.domain.modules import Module
from holisbot.domain.releases import Release, read_release
from holisbot.handlers.base import BaseHandler, BotSender
from holisbot.rendering.releases import NO_RELEASE_TEXT, release_text

logger = logging.getLogger(__name__)


class ReleaseHandlers(BaseHandler):
    def __init__(self, app: AppContext, release: Release | None = None) -> None:
        super().__init__(app)
        self.release = release or read_release(app.settings.release.path)

    def _text(self, release: Release) -> str:
        return release_text(release, self.app.settings.release.authors)

    async def announce(self, sender: BotSender) -> None:
        """At startup. A group that already heard of this version hears nothing."""
        release = self.release
        if release is None:
            return
        for chat_id in sorted(self.app.settings.telegram.allowed_chat_ids):
            try:
                if await self.app.flavour.announced(chat_id) == release.version:
                    continue
                # Marked even when there is nothing to say, so a later restart
                # does not go back to it.
                if release.notes and await self.app.flavour.module_on(chat_id, Module.NEWS):
                    await self.say(sender, chat_id, self._text(release))
                await self.app.flavour.set_announced(chat_id, release.version, self.app.clock.now())
            except Exception:
                # Not marked: the next start tries again.
                logger.exception("could not announce %s in a chat", release.version)

    async def news(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """/novedades: what this version brought."""
        await self.reply(
            update, NO_RELEASE_TEXT if self.release is None else self._text(self.release)
        )
