"""Monedas: amounts, reasons and the read models. Pure, no I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum

WELCOME_GRANT = 100
DUEL_REWARD = 50
# A duel older than this is never paid: rewards must not arrive months late,
# and it bounds what the reward sweep has to look at.
DUEL_REWARD_WINDOW = timedelta(days=14)


class Reason(StrEnum):
    WELCOME = "welcome"
    DAILY = "daily"
    QUEST = "quest"
    DUEL = "duel"
    TRIAL = "trial"
    CONTEMPT = "contempt"
    APPEAL = "appeal"
    BET = "bet"
    PAYOUT = "payout"
    REFUND = "refund"
    ANTE = "ante"
    SURVIVAL = "survival"
    PLANT = "plant"


@dataclass(frozen=True, slots=True)
class Movement:
    amount: int
    reason: Reason


@dataclass(frozen=True, slots=True)
class Wallet:
    balance: int
    claimed_today: int  # what this very request paid of the daily allowance, or 0
    movements: tuple[Movement, ...]
