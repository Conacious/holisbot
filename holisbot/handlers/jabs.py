"""/vacila [who]: a jab at somebody, at whoever wrote a message, or at yourself."""

from __future__ import annotations

import logging
import random
import time

from telegram import MessageEntity, Update
from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.db.profiles import ProfileRepository
from holisbot.domain.profiles import find_member
from holisbot.handlers.base import BaseHandler, BotSender
from holisbot.rendering.jabs import (
    BUSY_TEXT,
    ME_TEXT,
    OPTED_OUT_TEXT,
    UNKNOWN_TEXT,
    jab_text,
    refusal_text,
)
from holisbot.services.games import GameLLM
from holisbot.services.jabs import JabService

logger = logging.getLogger(__name__)

COOLDOWN_SECONDS = 20.0


class JabHandlers(BaseHandler):
    def __init__(self, app: AppContext, rng: random.Random | None = None) -> None:
        super().__init__(app)
        self._rng = rng or random.Random()
        self._profiles = ProfileRepository(app.db)
        self._inflight: set[int] = set()
        self._last: dict[int, float] = {}

    def _service(self) -> JabService:
        comedian = self.app.summarizer if isinstance(self.app.summarizer, GameLLM) else None
        return JabService(
            self.app.activity,
            self.app.users,
            self.app.prefs,
            self.app.flavour,
            self._profiles,
            comedian,
        )

    async def jab(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        user = update.effective_user
        message = update.effective_message
        if chat_id is None or user is None or message is None or user.is_bot:
            return
        if await self.app.users.is_opted_out(chat_id, user.id):
            await self.reply(update, OPTED_OUT_TEXT)
            return

        words = list(context.args or [])
        if len(words) > 1 and words[0].casefold() == "a":
            del words[0]  # "/vacila a Ana"
        typed = " ".join(words)
        replied = message.reply_to_message
        mentioned = [
            entity.user
            for entity in message.entities or ()
            if entity.type == MessageEntity.TEXT_MENTION and entity.user is not None
        ]
        quote = ""
        if mentioned or (not typed and replied is not None and replied.from_user is not None):
            someone = mentioned[0] if mentioned else replied.from_user  # type: ignore[union-attr]
            assert someone is not None
            if someone.is_bot:
                await self.reply(update, ME_TEXT if someone.id == context.bot.id else UNKNOWN_TEXT)
                return
            target = (someone.id, someone.full_name)
            if not mentioned and replied is not None:
                quote = replied.text or replied.caption or ""
        elif typed:
            member = find_member(typed, await self._profiles.members(chat_id))
            if member is None:
                await self.reply(update, UNKNOWN_TEXT)
                return
            target = (member.user_id, member.name)
        else:
            target = (user.id, user.full_name)

        refusal = await self._service().refusal(chat_id, target[0])
        if refusal is not None:
            await self.reply(update, refusal_text(refusal))
            return
        if chat_id in self._inflight or (
            time.monotonic() - self._last.get(chat_id, -COOLDOWN_SECONDS) < COOLDOWN_SECONDS
        ):
            await self.reply(update, BUSY_TEXT)
            return
        self._inflight.add(chat_id)
        # It waits for the LLM, so it must not hold up the update.
        context.application.create_task(
            self.run_jab(context, chat_id, target, (user.id, user.full_name), quote),
            update=update,
            name=f"jab:{chat_id}",
        )

    async def run_jab(
        self,
        context: BotSender,
        chat_id: int,
        target: tuple[int, str],
        asker: tuple[int, str],
        quote: str = "",
    ) -> None:
        """Write and publish. Owns the chat's slot until it ends."""
        try:
            text = await self._service().jab(
                chat_id, target, asker, self.app.clock.today(), self._rng, quote=quote
            )
            await self.say(context, chat_id, jab_text(target[1], text))
        except Exception:
            logger.exception("jab failed for chat %s", chat_id)
        finally:
            self._last[chat_id] = time.monotonic()
            self._inflight.discard(chat_id)
