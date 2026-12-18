"""Opening and folding reports: their buttons and what a tap shows.

Daily and weekly reports are rebuilt from the database when opened, so a tap
always shows the day as it is now. Window reports come from the cache, because
their summary was written by the LLM and must not be paid for twice.
"""

from __future__ import annotations

import logging
from datetime import date

from telegram import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from holisbot.handlers.base import NO_PREVIEW, BaseHandler
from holisbot.rendering.folds import headline, hide_data, parse, show_data
from holisbot.rendering.format import split_message
from holisbot.services.reports import day_report_for, week_report_for

logger = logging.getLogger(__name__)

_SHOW_LABEL = "📖 Ver detalle"
_HIDE_LABEL = "🔼 Ocultar"
_GONE_TEXT = "Ese informe ya no está. Pídelo otra vez."


def show_markup(kind: str, key: str) -> InlineKeyboardMarkup:
    button = InlineKeyboardButton(_SHOW_LABEL, callback_data=show_data(kind, key))
    return InlineKeyboardMarkup([[button]])


def hide_markup(kind: str, key: str) -> InlineKeyboardMarkup:
    button = InlineKeyboardButton(_HIDE_LABEL, callback_data=hide_data(kind, key))
    return InlineKeyboardMarkup([[button]])


class FoldHandlers(BaseHandler):
    async def callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if query is None:
            return

        chat_id = self.chat_id(update)
        parsed = parse(query.data or "")
        if chat_id is None or parsed is None:
            await query.answer()
            return

        action, kind, key = parsed
        full = await self._full(chat_id, kind, key)
        if full is None:
            await query.answer(_GONE_TEXT, show_alert=True)
            return
        await query.answer()

        if action == "hide":
            await self._edit(query, headline(full), show_markup(kind, key))
            return

        chunks = split_message(full)
        # A hide button can only fold what is in this message, so a report too
        # long for one message opens without it.
        markup = hide_markup(kind, key) if len(chunks) == 1 else None
        await self._edit(query, chunks[0], markup)
        if update.effective_message is not None:
            for chunk in chunks[1:]:
                await update.effective_message.reply_text(
                    chunk, parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW
                )

    async def _full(self, chat_id: int, kind: str, key: str) -> str | None:
        if kind == "r":
            return self.app.folds.get(chat_id, key)
        try:
            day = date.fromisoformat(key)
        except ValueError:
            return None
        if kind == "d":
            return await day_report_for(self.app.messages, chat_id, day)
        return await week_report_for(self.app.messages, chat_id, day)

    @staticmethod
    async def _edit(query: CallbackQuery, text: str, markup: InlineKeyboardMarkup | None) -> None:
        try:
            await query.edit_message_text(
                text,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
                link_preview_options=NO_PREVIEW,
            )
        except BadRequest:
            # Editing fails when nothing changed: a second tap, say.
            logger.debug("could not edit the folded report", exc_info=True)
