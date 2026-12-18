"""Statistics commands: /stats, /semana, /top."""

from __future__ import annotations

from datetime import timedelta

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.handlers.base import BaseHandler
from holisbot.handlers.folds import show_markup
from holisbot.rendering.folds import headline
from holisbot.rendering.reports import top_report, unknown_date_text
from holisbot.services.dates import parse_local_date
from holisbot.services.reports import day_report_for, week_report_for


class StatsHandlers(BaseHandler):
    async def stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return

        today = self.app.clock.today()
        day = today
        if context.args:
            parsed = parse_local_date(context.args[0], today)
            if parsed is None:
                await self.reply(update, unknown_date_text())
                return
            day = parsed

        report = await day_report_for(self.app.messages, chat_id, day)
        await self.reply(update, headline(report), show_markup("d", day.isoformat()))

    async def weekly(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return

        start = self.app.clock.week_start(self.app.clock.today())
        if context.args and context.args[0].lower() in {"pasada", "anterior", "last"}:
            start -= timedelta(days=7)

        report = await week_report_for(self.app.messages, chat_id, start)
        await self.reply(update, headline(report), show_markup("w", start.isoformat()))

    async def top(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return

        today = self.app.clock.today()
        scope = context.args[0].lower() if context.args else "semana"

        match scope:
            case "hoy" | "day":
                users = await self.app.messages.counts_by_user(chat_id, today, today)
                title = "Top de hoy"
            case "todo" | "all":
                users = await self.app.messages.counts_by_user(chat_id)
                title = "Top histórico"
            case _:
                start = self.app.clock.week_start(today)
                users = await self.app.messages.counts_by_user(
                    chat_id, start, start + timedelta(days=6)
                )
                title = "Top de la semana"

        await self.reply(update, top_report(users, title=title))
