"""Which features a group has switched on. Pure.

Each chat picks its own with /ajustes. Switching one off hides its commands and
silences its scheduled posts; it never deletes anything, so switching it back on
finds everything where it was. Buttons already posted keep working: an open bet
has to be settled whatever the group decides about the next one.
"""

from __future__ import annotations

from enum import StrEnum


class Module(StrEnum):
    SUMMARY = "resumen"
    TRIALS = "juicio"
    PORRAS = "porra"
    SURVIVAL = "sobrevive"
    WHO = "quien"
    JABS = "vacila"
    DUELS = "duelos"
    TITLES = "apodos"
    STREAKS = "rachas"
    MOMENT = "momento"
    WRAPPED = "wrapped"
    PLANS = "quedadas"
    REMINDERS = "recordatorios"
    ROAST = "roast"
    MONOLOGUES = "monologos"
    SILENCE = "silencio"
    RAFFLE = "sorteo"
    ON_THIS_DAY = "taldia"
    HALL = "hall"
    NEWS = "novedades"
    PLANTS = "planta"


OFF_BY_DEFAULT = frozenset(
    {
        Module.ROAST,
        Module.MONOLOGUES,
        Module.SILENCE,
        Module.RAFFLE,
        Module.ON_THIS_DAY,
        Module.HALL,
    }
)


def enabled(module: Module, choices: dict[Module, bool]) -> bool:
    """What the chat chose, or the default when it never said."""
    return choices.get(module, module not in OFF_BY_DEFAULT)
