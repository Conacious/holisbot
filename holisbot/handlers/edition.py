"""The 21:00 daily edition: which sections it is made of.

This is the one place a feature registers an evening block. Add an
:class:`~holisbot.services.editions.EditionSection` to
:func:`edition_sections`, under the module that switches it; scheduling,
catch-up, the one-post-per-chat-per-day claim and the Telegram budget are
already handled by the task and composer.
"""

from __future__ import annotations

from holisbot.context import AppContext
from holisbot.domain.modules import Module
from holisbot.handlers.modules import GatedEditionSection
from holisbot.handlers.plants import build_plant_service
from holisbot.services.editions import EditionComposer, EditionSection, EditionTask
from holisbot.services.moments import MomentSection
from holisbot.services.onthisday import OnThisDaySection
from holisbot.services.plants import PlantSection
from holisbot.services.streaks import StreakSection, StreakService


def edition_sections(app: AppContext) -> list[EditionSection]:
    """Every section of the daily edition; the composer orders them by ``order``."""
    sections: dict[Module, EditionSection] = {
        Module.STREAKS: StreakSection(StreakService(app.activity, app.users, app.prefs)),
        Module.PLANTS: PlantSection(build_plant_service(app)),
        Module.MOMENT: MomentSection(app.messages, app.users),
        Module.ON_THIS_DAY: OnThisDaySection(
            app.messages, app.users, app.settings.app.retention_days
        ),
    }
    return [GatedEditionSection(app, module, section) for module, section in sections.items()]


def edition_task(app: AppContext) -> EditionTask:
    return EditionTask(EditionComposer(edition_sections(app)), app.clock)
