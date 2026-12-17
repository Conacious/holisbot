"""/ajustes: what the group is like. /frases: its own lines. /veto: what not to joke about.

A veto is personal, and saying it out loud would defeat it. So /veto belongs in
a private chat; in the group it only offers the way there.
"""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType, ParseMode
from telegram.ext import ContextTypes
from telegram.helpers import create_deep_linked_url

from holisbot.context import AppContext
from holisbot.domain.flavour import MAX_VETO, StyleField, Tone, clean_setting
from holisbot.domain.house import MAX_LINE, LineKind, Rule, valid_rule
from holisbot.domain.modules import Module
from holisbot.domain.profiles import fold
from holisbot.handlers.base import BaseHandler
from holisbot.handlers.menu import publish_menu
from holisbot.rendering.flavour import (
    FULL_TEXT,
    LINES_USAGE,
    NO_SUCH_LINE_TEXT,
    SETTINGS_USAGE,
    TOO_LONG_TEXT,
    lines_text,
    own_veto_text,
    rule_range_text,
    settings_text,
)

VETO_PAYLOAD = "veto"
CLEAR = "borrar"
SWITCHES = {"activar": True, "encender": True, "apagar": False, "desactivar": False}

ADMINS_ONLY_TEXT = "Los ajustes solo los cambian los administradores."
UNKNOWN_MEMBER_TEXT = (
    "No te conozco de ningún grupo, o usaste /forget. Escribe algo en el grupo y vuelve."
)
VETO_DELETED_TEXT = "🛡 Veto borrado."
VETO_SAVED_TEXT = "🛡 Apuntado. Con eso no bromeo."
PRIVATE_TEXT = "🛡 Eso mejor en privado: pulsa el botón, dale a Iniciar y me lo cuentas allí."
SPOKEN_TEXT = (
    "🛡 Apuntado, pero lo has escrito delante de todos: borra tu mensaje si no quieres que se lea."
)


class FlavourHandlers(BaseHandler):
    def __init__(self, app: AppContext) -> None:
        super().__init__(app)
        self._repo = app.flavour

    async def settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        name, *words = context.args or [""]
        if not name:
            await self.reply(update, await self._settings(chat_id))
            return
        if not self.is_admin(update):
            await self.reply(update, ADMINS_ONLY_TEXT)
            return

        name, value = name.casefold(), clean_setting(" ".join(words))
        now = self.app.clock.now()
        if name in SWITCHES and value.casefold() in set(Module):
            await self._repo.set_module(chat_id, Module(value.casefold()), SWITCHES[name], now)
            await publish_menu(context.bot, self.app, chat_id)
        elif name == "tono" and value.casefold() in set(Tone):
            await self._repo.set_tone(chat_id, Tone(value.casefold()), now)
        elif name == "regla" and len(words) == 2 and words[0].casefold() in set(Rule):
            rule, number = Rule(words[0].casefold()), words[1].casefold()
            if number != CLEAR and not (number.isdecimal() and valid_rule(rule, int(number))):
                await self.reply(update, rule_range_text(rule))
                return
            await self._repo.set_rule(chat_id, rule, None if number == CLEAR else int(number), now)
        elif name in set(StyleField) and value:
            cleared = value.casefold() == CLEAR
            await self._repo.set_field(chat_id, StyleField(name), "" if cleared else value, now)
        else:
            await self.reply(update, SETTINGS_USAGE)
            return
        await self.reply(update, await self._settings(chat_id))

    async def _settings(self, chat_id: int) -> str:
        return settings_text(
            await self._repo.style(chat_id),
            await self._repo.modules(chat_id),
            await self._repo.rules(chat_id),
        )

    async def lines(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        name, *words = context.args or [""]
        if not name:
            await self.reply(update, lines_text(await self._repo.lines(chat_id)))
            return
        if not self.is_admin(update):
            await self.reply(update, ADMINS_ONLY_TEXT)
            return
        # Without a limit, so a long one is refused rather than cut.
        name, typed = fold(name), " ".join(words)
        text = clean_setting(typed, len(typed))
        if name == CLEAR and text.isdecimal():
            if not await self._repo.delete_line(chat_id, int(text)):
                await self.reply(update, NO_SUCH_LINE_TEXT)
                return
        elif name in set(LineKind) and text:
            if len(text) > MAX_LINE:
                await self.reply(update, TOO_LONG_TEXT)
                return
            if not await self._repo.add_line(chat_id, LineKind(name), text, self.app.clock.now()):
                await self.reply(update, FULL_TEXT)
                return
        else:
            await self.reply(update, LINES_USAGE)
            return
        await self.reply(update, lines_text(await self._repo.lines(chat_id)))

    async def veto(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat, user = update.effective_chat, update.effective_user
        if chat is None or user is None or user.is_bot:
            return
        private = chat.type == ChatType.PRIVATE
        if not private and self.chat_id(update) is None:
            return
        served = self.app.settings.telegram.allowed_chat_ids
        text = clean_setting(" ".join(context.args or []), MAX_VETO)

        if text.casefold() == CLEAR:
            await self._repo.delete_veto(user.id)
            await self.reply(update, VETO_DELETED_TEXT)
        elif text:
            if not await self._repo.set_veto(user.id, served, text, self.app.clock.now()):
                await self.reply(update, UNKNOWN_MEMBER_TEXT)
                return
            await self.reply(update, VETO_SAVED_TEXT if private else SPOKEN_TEXT)
        elif private:
            await self.reply(update, own_veto_text(await self._repo.own_vetoes(user.id, served)))
        else:
            await self._offer_private_chat(update, context)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """/start veto in private: the other end of the button."""
        context.args = []
        await self.veto(update, context)

    async def _offer_private_chat(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.effective_message
        if message is None:
            return
        url = create_deep_linked_url(context.bot.username, VETO_PAYLOAD)
        await message.reply_text(
            PRIVATE_TEXT,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🛡 Mis vetos", url=url)]]),
        )
