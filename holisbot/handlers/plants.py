"""/planta and /jardin: your plant and the group's garden."""

from __future__ import annotations

from datetime import timedelta

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.db.coins import CoinRepository
from holisbot.domain.plants import GARDEN_CAP
from holisbot.handlers.base import BaseHandler
from holisbot.rendering.plants import garden_text, plant_text
from holisbot.services.plants import PlantService
from holisbot.services.streaks import StreakService


def build_plant_service(app: AppContext) -> PlantService:
    return PlantService(StreakService(app.activity, app.users, app.prefs), CoinRepository(app.db))


class PlantHandlers(BaseHandler):
    def __init__(self, app: AppContext) -> None:
        super().__init__(app)
        self._plants = build_plant_service(app)

    async def plant(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        user = update.effective_user
        if chat_id is None or user is None:
            return
        today = self.app.clock.today()
        found = await self._plants.for_member(chat_id, user.id, today)
        if found is None:
            await self.reply(update, plant_text(None, "", today=today))
            return
        plant, gained = found
        paid = await self._plants.harvest(chat_id, plant, today, self.app.clock.now())
        names = await self._plants.names(chat_id, [user.id])
        await self.reply(
            update,
            plant_text(
                plant, names.get(user.id, ""), today=today, gained_this_week=gained, paid=paid
            ),
        )

    async def garden(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        today = self.app.clock.today()
        plants = await self._plants.for_chat(chat_id, today)
        last_week = await self._plants.gardeners(
            chat_id, self.app.clock.week_start(today) - timedelta(days=7)
        )
        shown = plants[:GARDEN_CAP]
        ids = sorted({plant.user_id for plant in shown} | {item.user_id for item in last_week})
        names = await self._plants.names(chat_id, ids)
        await self.reply(update, garden_text(plants, names, last_week=last_week))
