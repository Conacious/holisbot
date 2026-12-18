"""La planta: how it grows, what it gives, and that a fruit is paid once."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from holisbot.context import AppContext
from holisbot.db.coins import CoinRepository
from holisbot.domain.coins import Reason
from holisbot.domain.plants import (
    SPECIES,
    STAGES,
    TEXTS,
    WILT_AFTER_DAYS,
    SurpriseKind,
    best_gardeners,
    compute_plant,
    growth_on,
    species_for,
    surprise_for,
    week_growth,
)
from holisbot.rendering.plants import _ART, garden_text, plant_text
from holisbot.services.editions import EditionContext
from holisbot.services.plants import PlantSection, PlantService
from holisbot.services.streaks import StreakService
from tests.test_streaks import CHAT_ID, TODAY, local, run, seed, settings


def first_user(kind: SurpriseKind, stage: int = 1) -> int:
    """A member whose surprise at ``stage`` is of that kind."""
    return next(u for u in range(1, 10_000) if surprise_for(CHAT_ID, u, stage, TODAY).kind is kind)


def test_a_point_a_day_and_two_inside_a_streak() -> None:
    assert growth_on([TODAY], TODAY) == 1
    # Days 3, 4 and 5 of a run are inside a streak of three.
    assert growth_on(run(TODAY - timedelta(days=4), 5), TODAY) == 1 + 1 + 2 + 2 + 2
    # Silence takes nothing away.
    assert growth_on([TODAY - timedelta(days=30)], TODAY) == 1


def test_stages_surprises_and_the_day_each_came() -> None:
    days = run(TODAY - timedelta(days=9), 10)  # 1+1+2*8 = 18 points
    plant = compute_plant(CHAT_ID, 7, days, TODAY)
    assert plant.growth == 18 and plant.stage.name == "Arbusto"
    assert [s.stage for s in plant.surprises] == [1, 2, 3]
    # Brote on the first day, Plantita (5) on the fourth, Arbusto (15) on the ninth.
    assert [s.reached for s in plant.surprises] == [days[0], days[3], days[8]]
    # The same member always gets the same species and surprises.
    assert compute_plant(CHAT_ID, 7, days, TODAY) == plant
    assert plant.species == species_for(CHAT_ID, 7) and plant.species in SPECIES


def test_a_quiet_plant_wilts_and_keeps_what_it_grew() -> None:
    plant = compute_plant(CHAT_ID, 1, [TODAY - timedelta(days=WILT_AFTER_DAYS)], TODAY)
    assert plant.wilted and plant.growth == 1
    assert "🥀 Está mustia" in plant_text(plant, "Ana", today=TODAY)
    assert not compute_plant(CHAT_ID, 1, [TODAY - timedelta(days=1)], TODAY).wilted


def test_a_mutation_stays_in_the_name() -> None:
    user = first_user(SurpriseKind.MUTATION)
    plant = compute_plant(CHAT_ID, user, [TODAY], TODAY)
    assert plant.mutations == (plant.surprises[0].text,)
    assert plant.surprises[0].text in garden_text([plant], {user: "Ana"})


def test_old_fruit_is_shown_but_was_eaten_by_birds() -> None:
    user = first_user(SurpriseKind.FRUIT)
    plant = compute_plant(CHAT_ID, user, [TODAY - timedelta(days=10)], TODAY)
    text = plant_text(plant, "Ana", today=TODAY)
    assert "se lo comieron los pájaros" in text
    paid = plant_text(plant, "Ana", today=TODAY, paid={"planta:1"})
    assert "(+5 monedas)" in paid


def test_the_weekly_gardener_is_who_grew_most() -> None:
    monday = TODAY - timedelta(days=TODAY.weekday())
    assert week_growth(run(monday, 3), monday) == 4
    assert best_gardeners({1: 4, 2: 4, 3: 1}) == best_gardeners({2: 4, 1: 4, 3: 1})
    assert [g.user_id for g in best_gardeners({1: 4, 2: 4, 3: 1})] == [1, 2]
    assert best_gardeners({1: 0}) == ()


def plants(app: AppContext) -> PlantService:
    return PlantService(StreakService(app.activity, app.users, app.prefs), CoinRepository(app.db))


async def test_fresh_fruit_is_paid_once_wherever_it_is_picked(
    db, make_message, tmp_path: Path
) -> None:
    app = AppContext.build(settings(tmp_path), db=db)
    user = first_user(SurpriseKind.FRUIT)
    await seed(app, make_message, [(user, local(TODAY, 12))])
    service = plants(app)
    context = EditionContext(chat_id=CHAT_ID, day=TODAY, now=local(TODAY, 21), seed="e")

    block = await PlantSection(service).build(context)
    assert block is not None and f"La planta de user{user} ya es Brote" in block
    assert "(+5 monedas)" in block

    found = await service.for_member(CHAT_ID, user, TODAY)
    assert found is not None
    await service.harvest(CHAT_ID, found[0], TODAY, local(TODAY, 22))
    rows = await db.fetchall(
        "SELECT amount FROM coin_ledger WHERE user_id = ? AND reason = ?",
        (user, Reason.PLANT.value),
    )
    assert [row["amount"] for row in rows] == [5]


async def test_nothing_grew_nothing_said(db, make_message, tmp_path: Path) -> None:
    app = AppContext.build(settings(tmp_path), db=db)
    await seed(app, make_message, [(1, local(TODAY - timedelta(days=2), 12))])
    context = EditionContext(chat_id=CHAT_ID, day=TODAY, now=local(TODAY, 21), seed="e")
    assert await PlantSection(plants(app)).build(context) is None


async def test_progreso_off_means_no_plant(db, make_message, tmp_path: Path) -> None:
    app = AppContext.build(settings(tmp_path), db=db)
    await seed(app, make_message, [(1, local(TODAY, 12))])
    await app.prefs.set(CHAT_ID, 1, "progression", "off", local(TODAY, 13))
    assert await plants(app).for_member(CHAT_ID, 1, TODAY) is None


def test_every_stage_has_a_drawing_and_every_kind_its_texts() -> None:
    assert len(_ART) == len(STAGES)
    assert all(TEXTS[kind] for kind in SurpriseKind)
    oldest = compute_plant(CHAT_ID, 1, run(TODAY - timedelta(days=399), 400), TODAY)
    assert oldest.stage is STAGES[-1] and len(oldest.surprises) == len(STAGES) - 1
    assert "Ya no puede crecer más" in plant_text(oldest, "Ana", today=TODAY)
