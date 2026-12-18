"""La planta: one per member, grown from the days they speak. Pure.

A plant has no state of its own: it is a function of the member's active days,
the same dates streaks come from. A timezone change, retention, /progreso off or
/forget change the dates, and the plant follows.

* Every active day adds a point; a day inside a streak of
  :data:`~holisbot.domain.streaks.MIN_STREAK` days or more adds two.
* Silence takes nothing away. After :data:`WILT_AFTER_DAYS` silent days it shows
  as wilted, and the next message brings it back.
* Each member gets a species, and every stage reached brings a surprise. Both
  are drawn from a hash of the chat, the member and the stage, so they never
  change and nothing needs storing. The coins a fruit pays are in the ledger.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from holisbot.domain.streaks import MIN_STREAK, compute_streak

WILT_AFTER_DAYS = 4
# /jardin names at most this many plants, biggest first.
GARDEN_CAP = 12
# A fruit is only worth coins when it is picked fresh: reached today or yesterday.
# Older ones (a long history imported at once) are shown, not paid.
FRESH_DAYS = 1
FRUIT_COINS_PER_STAGE = 5

ONE_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class Stage:
    min_growth: int
    name: str
    icon: str


# Ascending. The first is the pot of someone who never wrote.
STAGES: tuple[Stage, ...] = (
    Stage(0, "Semilla", "🌰"),
    Stage(1, "Brote", "🌱"),
    Stage(5, "Plantita", "🌿"),
    Stage(15, "Arbusto", "🪴"),
    Stage(35, "Arbolito", "🌲"),
    Stage(70, "Árbol", "🌳"),
    Stage(150, "Árbol centenario", "🌳"),
)


@dataclass(frozen=True, slots=True)
class Species:
    name: str
    icon: str
    quirk: str


SPECIES: tuple[Species, ...] = (
    Species("Cactus de escritorio", "🌵", "Sobrevive a todo menos a que le hagas caso."),
    Species("Ficus de oficina", "🌿", "Lleva años en una esquina y nadie sabe de quién es."),
    Species("Bonsái", "🎍", "Pequeño, caro y con aires de grandeza."),
    Species("Planta carnívora", "🪴", "Se come los bichos. Con suerte, también los bugs."),
    Species("Girasol", "🌻", "Sigue al sol, y a quien esté hablando."),
    Species("Tomatera", "🍅", "Promete ensalada. Ya veremos."),
    Species("Helecho", "🌿", "Viene de los dinosaurios y aún no ha visto nada igual."),
    Species("Seta sospechosa", "🍄", "No es una planta. Nadie se atreve a decírselo."),
)


class SurpriseKind(StrEnum):
    FRUIT = "fruto"
    FLOWER = "flor"
    BUG = "bicho"
    VISITOR = "visita"
    MUTATION = "mutacion"


# How often each kind comes out, out of 100.
WEIGHTS: Mapping[SurpriseKind, int] = {
    SurpriseKind.FRUIT: 35,
    SurpriseKind.FLOWER: 20,
    SurpriseKind.BUG: 20,
    SurpriseKind.VISITOR: 15,
    SurpriseKind.MUTATION: 10,
}

TEXTS: Mapping[SurpriseKind, tuple[str, ...]] = {
    SurpriseKind.FRUIT: (
        "ha dado un fruto 🍎",
        "ha soltado una piña 🍍 que nadie había pedido",
        "ha dado tomates 🍅. Raros, pero tomates",
        "ha echado una fresa 🍓 sospechosamente perfecta",
    ),
    SurpriseKind.FLOWER: (
        "le ha salido una flor 🌸. Nadie sabe cómo",
        "ha florecido 🌺 por pura chulería",
        "huele bien por primera vez en su vida 🌼",
    ),
    SurpriseKind.BUG: (
        "le ha salido un bug 🐛. En producción, claro",
        "tiene pulgón 🐜 y lo ha marcado como won't fix",
        "se ha llenado de bichos 🪲. Dice que es una feature",
    ),
    SurpriseKind.VISITOR: (
        "un gnomo de jardín 🧙 se ha mudado a la maceta",
        "un gato 🐈 la usa de cama",
        "una paloma 🐦 la ha bautizado. Dicen que da suerte",
        "un caracol 🐌 la vigila. Lento, pero no falla",
    ),
    SurpriseKind.MUTATION: (
        "en edición dorada ✨",
        "en versión radiactiva ☢️",
        "con wifi 📶",
        "en modo oscuro 🌑",
        "con un bug que la hace brillar 💡",
        "con RGB 🌈",
    ),
}


@dataclass(frozen=True, slots=True)
class Surprise:
    stage: int  # index in STAGES
    kind: SurpriseKind
    text: str
    reached: date

    @property
    def coins(self) -> int:
        return self.stage * FRUIT_COINS_PER_STAGE if self.kind is SurpriseKind.FRUIT else 0

    @property
    def ref(self) -> str:
        """What the coin ledger knows this fruit by: one payment per stage."""
        return f"planta:{self.stage}"

    def fresh(self, today: date) -> bool:
        return (today - self.reached).days <= FRESH_DAYS


@dataclass(frozen=True, slots=True)
class Plant:
    user_id: int
    species: Species
    growth: int
    stage: Stage
    active_days: int
    streak: int
    last_active: date | None
    idle_days: int  # whole local days since the last active day; 0 if active today
    wilted: bool
    surprises: tuple[Surprise, ...] = ()

    @property
    def stage_index(self) -> int:
        return STAGES.index(self.stage)

    @property
    def mutations(self) -> tuple[str, ...]:
        return tuple(s.text for s in self.surprises if s.kind is SurpriseKind.MUTATION)


def _rng(*parts: object) -> random.Random:
    # Python's hash() changes with every process; this does not.
    digest = hashlib.blake2b("|".join(map(str, parts)).encode(), digest_size=8).digest()
    return random.Random(int.from_bytes(digest, "big"))


def species_for(chat_id: int, user_id: int) -> Species:
    return _rng("especie", chat_id, user_id).choice(SPECIES)


def surprise_for(chat_id: int, user_id: int, stage: int, reached: date) -> Surprise:
    rng = _rng("sorpresa", chat_id, user_id, stage)
    kinds = list(WEIGHTS)
    kind = rng.choices(kinds, weights=[WEIGHTS[k] for k in kinds])[0]
    return Surprise(stage, kind, rng.choice(TEXTS[kind]), reached)


def stage_for(growth: int) -> Stage:
    current = STAGES[0]
    for stage in STAGES:
        if growth >= stage.min_growth:
            current = stage
    return current


def _active(days: Iterable[date], until: date) -> list[date]:
    return sorted({day for day in days if day <= until})


def _points(active: list[date]) -> list[int]:
    """Growth after each active day, for a sorted, de-duplicated list.

    Only the last ``MIN_STREAK`` days decide whether a streak reached it, so each
    day looks at that short window and the whole thing stays linear.
    """
    total, running = 0, []
    for index, day in enumerate(active):
        window = active[max(0, index - MIN_STREAK + 1) : index + 1]
        total += 2 if compute_streak(0, window, day).current >= MIN_STREAK else 1
        running.append(total)
    return running


def growth_on(days: Iterable[date], until: date) -> int:
    """Growth up to and including local ``until``."""
    running = _points(_active(days, until))
    return running[-1] if running else 0


def compute_plant(chat_id: int, user_id: int, days: Iterable[date], today: date) -> Plant:
    """The plant as seen on local ``today``. Later dates are ignored."""
    active = _active(days, today)
    running = _points(active)
    growth = running[-1] if running else 0
    stage = stage_for(growth)
    surprises = []
    for index in range(1, STAGES.index(stage) + 1):
        threshold = STAGES[index].min_growth
        reached = next(
            day for day, points in zip(active, running, strict=True) if points >= threshold
        )
        surprises.append(surprise_for(chat_id, user_id, index, reached))
    streak = compute_streak(user_id, active, today)
    last = streak.last_active
    idle = (today - last).days if last is not None else 0
    return Plant(
        user_id=user_id,
        species=species_for(chat_id, user_id),
        growth=growth,
        stage=stage,
        active_days=len(active),
        streak=streak.current,
        last_active=last,
        idle_days=idle,
        wilted=last is not None and idle >= WILT_AFTER_DAYS,
        surprises=tuple(surprises),
    )


def rank_plants(plants: Iterable[Plant]) -> tuple[Plant, ...]:
    """Biggest first; healthy before wilted; then most recent, then id."""
    return tuple(
        sorted(
            plants,
            key=lambda plant: (
                -plant.growth,
                plant.wilted,
                -(plant.last_active.toordinal() if plant.last_active else 0),
                plant.user_id,
            ),
        )
    )


def week_growth(days: Iterable[date], week_start: date) -> int:
    """What the Monday-Sunday week starting ``week_start`` added. An idle old tree
    gains nothing, so a newcomer can win."""
    active = list(days)
    end = week_start + timedelta(days=6)
    return growth_on(active, end) - growth_on(active, week_start - ONE_DAY)


@dataclass(frozen=True, slots=True)
class Gardener:
    user_id: int
    gained: int


def best_gardeners(gains: Mapping[int, int]) -> tuple[Gardener, ...]:
    """Everyone tied on the largest positive gain; nobody if nothing grew."""
    best = max((gain for gain in gains.values() if gain > 0), default=0)
    if best == 0:
        return ()
    return tuple(Gardener(user_id, gain) for user_id, gain in sorted(gains.items()) if gain == best)
