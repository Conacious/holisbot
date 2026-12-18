"""/planta, /jardin and the evening block about plants that grew. Pure."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from holisbot.domain.plants import GARDEN_CAP, STAGES, Gardener, Plant, Surprise, SurpriseKind
from holisbot.rendering.format import escape, plural
from holisbot.rendering.titles import display_name

# One small drawing per stage, same order as STAGES. Plain ASCII inside <pre>
# so it lines up in every client.
_ART: tuple[tuple[str, ...], ...] = (
    ("        ", "    .   ", "  [___] "),
    ("    ,   ", "   \\|   ", "  [___] "),
    ("   \\ /  ", "   \\|/  ", "  [___] "),
    ("  \\\\|// ", "  \\\\|// ", "   \\|/  ", "  [___] "),
    ("    /\\    ", "   /  \\   ", "  /    \\  ", " /______\\ ", "    ||    "),
    ("   .@@@.  ", "  @@@@@@@ ", "   '@@@'  ", "     |    ", "    _|_   "),
    (" .@@@@@@@. ", "@@@@@@@@@@@", " '@@@@@@@' ", "    |||    ", "  __|||__  "),
)

OFF_TEXT = (
    "🪴 <b>Tu planta</b>\n\n"
    "Tienes el progreso desactivado en este chat, así que no hay planta que cuidar. "
    "Actívalo con /progreso on y empezará a crecer."
)


def _name(names: Mapping[int, str], user_id: int) -> str:
    return display_name(names.get(user_id, ""))


def _points(count: int) -> str:
    return f"{count} {plural(count, 'punto')}"


def _days(count: int) -> str:
    return f"{count} {plural(count, 'día')}"


def _icon(plant: Plant) -> str:
    return "🥀" if plant.wilted else plant.stage.icon


def _kind(plant: Plant) -> str:
    """Species and mutations: "Cactus de escritorio en edición dorada ✨"."""
    return " ".join((escape(plant.species.name), *map(escape, plant.mutations)))


def surprise_line(surprise: Surprise, paid: Collection[str], today: date) -> str:
    if surprise.kind is SurpriseKind.MUTATION:
        text = f"¡mutación! Ahora viene {surprise.text}"
    else:
        text = surprise.text
    if surprise.coins:
        if surprise.ref in paid:
            text += f" (+{surprise.coins} {plural(surprise.coins, 'moneda')})"
        elif not surprise.fresh(today):
            text += ", pero se lo comieron los pájaros antes de que yo llegara"
    return escape(text)


def plant_text(
    plant: Plant | None,
    name: str,
    *,
    today: date,
    gained_this_week: int = 0,
    paid: Collection[str] = (),
) -> str:
    """/planta: the caller's plant, what it has given and how far the next stage is."""
    if plant is None:
        return OFF_TEXT
    lines = [
        f"{_icon(plant)} <b>La planta de {display_name(name)}</b>",
        "<pre>" + escape("\n".join(_ART[plant.stage_index])) + "</pre>",
        f"{plant.species.icon} {_kind(plant)}",
        f"<i>{escape(plant.species.quirk)}</i>",
        "",
    ]
    if plant.active_days == 0:
        lines.append("Todavía es una semilla. Escribe algo en el grupo y brotará.")
        return "\n".join(lines)

    lines.append(f"<b>{escape(plant.stage.name)}</b> · {_points(plant.growth)} de crecimiento")
    detail = f"📅 {_days(plant.active_days)} {plural(plant.active_days, 'activo')}"
    if plant.streak:
        detail += f" · 🔥 racha de {_days(plant.streak)}"
    lines += [detail, f"🌱 Esta semana: +{gained_this_week}"]
    following = [stage for stage in STAGES if stage.min_growth > plant.growth]
    if following:
        missing = following[0].min_growth - plant.growth
        lines.append(
            f"Le {plural(missing, 'falta', 'faltan')} {_points(missing)} para "
            f"{following[0].name}. Allí espera una sorpresa 🎁"
        )
    else:
        lines.append("Ya no puede crecer más. Respeto.")
    if plant.wilted:
        lines += [
            "",
            f"🥀 Está mustia: lleva {_days(plant.idle_days)} sin agua. No pierde lo "
            "crecido; con un mensaje vuelve a levantarse.",
        ]
    if plant.surprises:
        lines += ["", "🎁 <b>Lo que ha ido saliendo</b>"]
        lines += [
            f"• {STAGES[s.stage].name}: {surprise_line(s, paid, today)}" for s in plant.surprises
        ]
    lines += [
        "",
        "<i>Cada día que escribes crece un punto; con racha de 3 días o más, dos.</i>",
    ]
    return "\n".join(lines)


def _join(names: Sequence[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return f"{', '.join(names[:-1])} y {names[-1]}"


def _crown(gardeners: Sequence[Gardener], names: Mapping[int, str]) -> str:
    who = _join([_name(names, item.user_id) for item in gardeners])
    each = " cada uno" if len(gardeners) > 1 else ""
    return f"{who} (+{_points(gardeners[0].gained)}{each})"


def garden_text(
    plants: Sequence[Plant],
    names: Mapping[int, str],
    *,
    last_week: Sequence[Gardener] = (),
    cap: int = GARDEN_CAP,
) -> str:
    """/jardin: one line per plant, capped so a big group does not flood the chat."""
    lines = ["🏡 <b>El jardín</b>", ""]
    if not plants:
        lines.append("El jardín está vacío. Escribid unos días y empezará a brotar algo.")
        return "\n".join(lines)
    shown = plants[: max(0, cap)]
    for plant in shown:
        state = " · mustia" if plant.wilted else ""
        lines.append(
            f"{_icon(plant)} {_name(names, plant.user_id)} · {plant.species.icon} {_kind(plant)}"
            f" · {escape(plant.stage.name)} · {plant.growth}{state}"
        )
    hidden = len(plants) - len(shown)
    if hidden > 0:
        lines.append(f"…y {hidden} {plural(hidden, 'planta')} más.")
    if last_week:
        lines += ["", f"👑 Mejor jardinero de la semana pasada: {_crown(last_week, names)}"]
    lines += ["", "<i>/planta para ver la tuya de cerca.</i>"]
    return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class Growth:
    """A plant that reached a stage today, and the surprise it brought."""

    plant: Plant
    surprise: Surprise


def growth_block(
    grown: Sequence[Growth], names: Mapping[int, str], paid: Mapping[int, Collection[str]]
) -> str | None:
    """Evening block: who reached a new stage today. Nothing when nobody did."""
    if not grown:
        return None
    lines = ["🌱 <b>En el jardín</b>"]
    for item in grown:
        stage = STAGES[item.surprise.stage]
        who = _name(names, item.plant.user_id)
        line = surprise_line(item.surprise, paid.get(item.plant.user_id, ()), item.surprise.reached)
        lines.append(f"{stage.icon} La planta de {who} ya es {stage.name}: {line}.")
    return "\n".join(lines)
