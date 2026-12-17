"""Small commands: /start, /help, /all."""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.handlers.base import BaseHandler
from holisbot.handlers.menu import publish_menu
from holisbot.rendering.menu import WELCOME_TEXT, not_served_text
from holisbot.rendering.reports import help_text, nobody_known_text

logger = logging.getLogger(__name__)


class MiscHandlers(BaseHandler):
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """The first steps; in a chat nobody has authorised, how to do it."""
        chat, user = update.effective_chat, update.effective_user
        if self.chat_id(update) is not None:
            await self.reply(update, WELCOME_TEXT)
        elif chat is not None:
            # Whoever runs the bot needs both ids to configure it.
            logger.info(
                "/start in chat %s by user %s: not allowlisted", chat.id, user.id if user else None
            )
            if self.is_admin(update):
                await self.reply(update, not_served_text(chat.id))

    async def joined(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Say hello when it is the bot that has just been added."""
        message = update.effective_message
        if message is None or context.bot.id not in {u.id for u in message.new_chat_members}:
            return
        await self.start(update, context)
        chat_id = self.chat_id(update)
        if chat_id is not None:
            await publish_menu(context.bot, self.app, chat_id)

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
