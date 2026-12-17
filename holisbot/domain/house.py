"""What a group can change besides its style: the rules of the games and its own lines.

Pure. Like the style, both start from the code, can be changed for every chat in
the configuration, and each chat has the last word from Telegram.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from holisbot.domain.flavour import GroupStyle
from holisbot.domain.modules import Module

MAX_LINE = 200
MAX_LINES = 100  # per kind and chat


class Rule(StrEnum):
    """The numbers of the games, named as the group types them."""

    FINE = "multa"
    ANTE = "entrada"
    ALLOWANCE = "paga"
    MINUTES = "minutos"


@dataclass(frozen=True, slots=True)
class RuleSpec:
    default: int
    low: int
    high: int
    about: str


RULES: Mapping[Rule, RuleSpec] = {
    Rule.FINE: RuleSpec(20, 0, 1000, "lo que paga quien pierde un /juicio"),
    Rule.ANTE: RuleSpec(10, 0, 1000, "lo que cuesta entrar en /sobrevive"),
    Rule.ALLOWANCE: RuleSpec(10, 1, 1000, "la paga diaria de /monedas"),
    Rule.MINUTES: RuleSpec(5, 1, 60, "lo que dura abierta una partida de /sobrevive"),
}


def valid_rule(rule: Rule, value: int) -> bool:
    return RULES[rule].low <= value <= RULES[rule].high


class LineKind(StrEnum):
    """Texts a group can add to the bot's own."""

    QUESTION = "pregunta"  # /quien
    MESS = "marron"  # themes for a /sobrevive nobody gave one
    NUDGE = "silencio"  # modo silencio


@dataclass(frozen=True, slots=True)
class Line:
    id: int
    kind: LineKind
    text: str


@dataclass(frozen=True, slots=True)
class GroupDefaults:
    """What a chat gets until it says otherwise: the ``[group]`` configuration."""

    style: GroupStyle = field(default_factory=GroupStyle)
    modules: Mapping[Module, bool] = field(default_factory=dict)
    rules: Mapping[Rule, int] = field(default_factory=dict)
    lines: Mapping[LineKind, Sequence[str]] = field(default_factory=dict)
