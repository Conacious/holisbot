"""/vacila: gather what is known about somebody and ask for one jab."""

from __future__ import annotations

import logging
import random
from datetime import date, timedelta

from holisbot.domain.flavour import about_those, context_block
from holisbot.domain.jabs import JabRefusal, canned_jab, jab_prompt, jab_system
from holisbot.domain.ports import ActivityStore, FlavourStore, PrefsStore, ProfileStore, UserStore
from holisbot.domain.prefs import JOKES_PREF, PREF_OFF
from holisbot.domain.roasts import RoastFacts, clean_roast, weekly_facts
from holisbot.services.games import GameLLM
from holisbot.services.streaks import StreakService

logger = logging.getLogger(__name__)

JAB_MAX_TOKENS = 300
JAB_TEMPERATURE = 1.0
WINDOW_DAYS = 7


class JabService:
    def __init__(
        self,
        activity: ActivityStore,
        users: UserStore,
        prefs: PrefsStore,
        flavour: FlavourStore,
        profiles: ProfileStore,
        comedian: GameLLM | None,
    ) -> None:
        self._activity = activity
        self._prefs = prefs
        self._flavour = flavour
        self._profiles = profiles
        self._comedian = comedian
        self._members = StreakService(activity, users, prefs)

    async def refusal(self, chat_id: int, user_id: int) -> JabRefusal | None:
        """Why this member is off limits. ``/bromas off`` is enough."""
        if not await self._members.participates(chat_id, user_id):
            return JabRefusal.OPTED_OUT
        if await self._prefs.get(chat_id, user_id, JOKES_PREF) == PREF_OFF:
            return JabRefusal.NO_JOKES
        return None

    async def jab(
        self,
        chat_id: int,
        target: tuple[int, str],
        asker: tuple[int, str],
        today: date,
        rng: random.Random,
        *,
        quote: str = "",
    ) -> str:
        """Plain text. Never fails: with no model there is a canned line."""
        user_id, name = target
        days = await self._activity.for_range(
            chat_id, today - timedelta(days=WINDOW_DAYS - 1), today
        )
        week = weekly_facts(days, {user_id: name}, frozenset({user_id}))
        facts = week[0] if week else RoastFacts(user_id=user_id, name=name)
        text: str | None = None
        if self._comedian is not None:
            named = {user_id: name}
            # Asking for a jab is not consent to get one back.
            if asker[0] != user_id and await self.refusal(chat_id, asker[0]) is None:
                named[asker[0]] = asker[1]
            style = await self._flavour.style(chat_id)
            context = context_block(
                style,
                about_those(named, await self._flavour.vetoes(chat_id)),
                about_those(named, await self._profiles.all(chat_id)),
            )
            case = jab_prompt(
                facts, asker=named.get(asker[0], "") if len(named) > 1 else "", quote=quote
            )
            text = clean_roast(
                await self._comedian.play(
                    system=jab_system(style.tone),
                    prompt=f"{context}\n{case}".strip(),
                    chat_id=chat_id,
                    temperature=JAB_TEMPERATURE,
                    max_tokens=JAB_MAX_TOKENS,
                )
            )
            if text is None:
                logger.info("chat %s: canned jab, %s", chat_id, self._comedian.game_failure())
        return text or canned_jab(facts, rng)
