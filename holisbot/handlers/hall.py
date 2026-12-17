"""/hall (alias /records): the group's hall of fame."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.db.hall import HallRepository
from holisbot.handlers.base import BaseHandler
from holisbot.rendering.hall import hall_text
from holisbot.services.hall import HallService


def build_hall_service(app: AppContext) -> HallService:
    return HallService(HallRepository(app.db), app.activity, app.users, app.prefs, app.clock)


class HallHandlers(BaseHandler):
    def __init__(self, app: AppContext) -> None:
        super().__init__(app)
        self._hall = build_hall_service(app)

    async def hall(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        await self.reply(update, hall_text(await self._hall.hall(chat_id)))
