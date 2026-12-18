"""Plants from the daily activity rollup, their fruit, and the weekly gardener.

There is no plant table: a plant comes from the same active days as a streak
(:meth:`StreakService.active_days`). Only the coins a fruit pays are stored, in
the coin ledger, once per stage, so the evening block and /planta can both try
to pay and nobody is paid twice.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from holisbot.db.coins import CoinRepository
from holisbot.domain.coins import Reason
from holisbot.domain.plants import (
    Gardener,
    Plant,
    best_gardeners,
    compute_plant,
    rank_plants,
    week_growth,
)
from holisbot.rendering.plants import Growth, growth_block
from holisbot.services.editions import EditionContext
from holisbot.services.streaks import StreakService

GROWTH_CAP = 6


class PlantService:
    def __init__(self, streaks: StreakService, coins: CoinRepository) -> None:
        self._streaks = streaks
        self._coins = coins

    async def for_chat(self, chat_id: int, today: date) -> tuple[Plant, ...]:
        """Ranked plants of everyone who takes part in progression."""
        days = await self._streaks.active_days(chat_id, today)
        return rank_plants(
            compute_plant(chat_id, user_id, active, today) for user_id, active in days.items()
        )

    async def for_member(self, chat_id: int, user_id: int, today: date) -> tuple[Plant, int] | None:
        """The plant and what it grew this week. None after /progreso off."""
        if not await self._streaks.participates(chat_id, user_id):
            return None
        days = (await self._streaks.active_days(chat_id, today)).get(user_id, [])
        week_start = today - timedelta(days=today.weekday())
        return compute_plant(chat_id, user_id, days, today), week_growth(days, week_start)

    async def harvest(self, chat_id: int, plant: Plant, today: date, now: datetime) -> set[str]:
        """Pay the fresh fruit not paid yet; return every fruit paid so far."""
        for surprise in plant.surprises:
            if surprise.coins and surprise.fresh(today):
                await self._coins.reward(
                    chat_id, plant.user_id, surprise.coins, Reason.PLANT, surprise.ref, now
                )
        return await self._coins.refs(chat_id, plant.user_id, Reason.PLANT)

    async def grown_on(self, chat_id: int, day: date) -> list[Growth]:
        """Plants that reached a new stage on ``day``, biggest first."""
        return [
            Growth(plant, plant.surprises[-1])
            for plant in await self.for_chat(chat_id, day)
            if plant.surprises and plant.surprises[-1].reached == day
        ]

    async def gardeners(self, chat_id: int, week_start: date) -> tuple[Gardener, ...]:
        """Best gardener(s) of that week. Nothing after its Sunday is read."""
        days = await self._streaks.active_days(chat_id, week_start + timedelta(days=6))
        return best_gardeners(
            {user_id: week_growth(active, week_start) for user_id, active in days.items()}
        )

    async def names(self, chat_id: int, user_ids: list[int]) -> dict[int, str]:
        return await self._streaks.names(chat_id, user_ids)


class PlantSection:
    """Evening block: who reached a stage today, with the surprise and its coins."""

    name = "jardin"
    order = 12
    optional = True

    def __init__(self, service: PlantService, *, cap: int = GROWTH_CAP) -> None:
        self._service = service
        self._cap = cap

    async def build(self, context: EditionContext) -> str | None:
        grown = (await self._service.grown_on(context.chat_id, context.day))[: self._cap]
        paid = {
            item.plant.user_id: await self._service.harvest(
                context.chat_id, item.plant, context.day, context.now
            )
            for item in grown
        }
        names = await self._service.names(context.chat_id, [item.plant.user_id for item in grown])
        return growth_block(grown, names, paid)
