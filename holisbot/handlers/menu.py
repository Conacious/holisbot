"""Keep Telegram's command menu in step with what each chat has switched on."""

from __future__ import annotations

import logging

from telegram import Bot, BotCommandScopeAllPrivateChats, BotCommandScopeChat
from telegram.error import TelegramError

from holisbot.context import AppContext
from holisbot.rendering.menu import PRIVATE_MENU, menu

logger = logging.getLogger(__name__)


async def publish_menu(bot: Bot, app: AppContext, chat_id: int) -> None:
    """Never raises: a stale menu is not worth losing anything else for."""
    try:
        await bot.set_my_commands(
            menu(await app.flavour.modules(chat_id)), scope=BotCommandScopeChat(chat_id)
        )
    except TelegramError as exc:
        # Typically "chat not found": allowlisted, but the bot is not in yet.
        logger.info("no command menu for chat %s: %s", chat_id, exc)


async def publish_menus(bot: Bot, app: AppContext) -> None:
    try:
        await bot.set_my_commands(PRIVATE_MENU, scope=BotCommandScopeAllPrivateChats())
    except TelegramError as exc:
        logger.info("no command menu for private chats: %s", exc)
    for chat_id in app.settings.telegram.allowed_chat_ids:
        await publish_menu(bot, app, chat_id)
