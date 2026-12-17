"""Small commands: /start, /help, /all."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.handlers.base import BaseHandler
from holisbot.rendering.reports import help_text, nobody_known_text


class MiscHandlers(BaseHandler):
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        text = help_text(await self.app.flavour.modules(chat_id))
        await self.reply(update, f"🤖 Hola. Soy el notario del grupo.\n\n{text}")

    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        await self.reply(update, help_text(await self.app.flavour.modules(chat_id)))

    async def everyone(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return

        handles = await self.app.users.handles(chat_id)
        if not handles:
            await self.reply(update, nobody_known_text())
            return
        await self.reply(update, " ".join(handles))
