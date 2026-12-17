"""/quien: a "who is most likely to...?" poll.

It is a Telegram poll with everybody's vote in sight, so there is nothing to
store, and it needs no LLM.
"""

from __future__ import annotations

import random
from collections import defaultdict

from telegram import Update
from telegram.ext import ContextTypes

from holisbot.context import AppContext
from holisbot.domain.answers import flat
from holisbot.domain.house import LineKind
from holisbot.domain.prefs import JOKES_PREF, PREF_OFF
from holisbot.domain.questions import MAX_QUESTION, MIN_CANDIDATES, candidates, next_question
from holisbot.domain.raffle import RaffleMode
from holisbot.handlers.base import BaseHandler
from holisbot.services.raffle import RaffleService

TOO_FEW_TEXT = (
    "🗳 Para votar hacen falta al menos dos personas que hayan escrito en las últimas dos "
    "semanas y no tengan /bromas off."
)


class QuestionHandlers(BaseHandler):
    def __init__(self, app: AppContext, rng: random.Random | None = None) -> None:
        super().__init__(app)
        self._rng = rng or random.Random()
        self._raffle = RaffleService(app.activity, app.users, app.prefs)
        # Only so they do not repeat too soon: a restart may forget it.
        self._asked: defaultdict[int, list[str]] = defaultdict(list)

    async def who(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = self.chat_id(update)
        if chat_id is None:
            return
        left_out = await self.app.prefs.users_with(chat_id, JOKES_PREF, PREF_OFF)
        people = await self._raffle.entrants(
            chat_id, self.app.clock.today(), RaffleMode.FAIR, exclude=left_out
        )
        names = await self._raffle.names(chat_id, [person.user_id for person in people])
        options = candidates(names, self._rng)
        if len(options) < MIN_CANDIDATES:
            await self.reply(update, TOO_FEW_TEXT)
            return
        typed = flat(" ".join(context.args or []), MAX_QUESTION)
        await context.bot.send_poll(
            chat_id=chat_id,
            question=typed or await self._pick(chat_id),
            options=options,
            is_anonymous=False,
        )

    async def _pick(self, chat_id: int) -> str:
        own = await self.app.flavour.texts(chat_id, LineKind.QUESTION)
        asked = self._asked[chat_id]
        question = next_question(own, asked, self._rng)
        if question in asked:
            asked.clear()  # they have all been asked: a new round
        asked.append(question)
        return question
