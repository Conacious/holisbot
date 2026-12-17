"""/perfil texts. Pure: data in, HTML out."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from holisbot.domain.profiles import MAX_PROFILE
from holisbot.rendering.format import escape
from holisbot.rendering.titles import display_name

USAGE = (
    "<code>/perfil enfermera, del Betis, llega tarde a todo</code>: oficio, gustos, manías.\n"
    "<code>/perfil + le tiene manía al cilantro</code>: añade un detalle.\n"
    "<code>/perfil borrar</code>: lo quita.\n"
    "/perfiles: los de todo el grupo.\n\n"
    "Lo ve todo el grupo y se lo paso a la IA para personalizar los juicios, /sobrevive y /vacila. Si "
    "hay algo con lo que no quieres bromas, usa /veto en privado."
)


FULL_TEXT = f"🪪 No cabe: un perfil tiene {MAX_PROFILE} letras como mucho. Escríbelo entero otra vez, más corto."


def own_profile_text(profile: str | None) -> str:
    if not profile:
        return f"🪪 No tienes perfil: para mí eres un NPC.\n\n{USAGE}"
    return f"🪪 <b>Tu perfil</b>\n{escape(profile)}\n\n{USAGE}"


def profiles_text(profiles: Mapping[int, str], names: Mapping[int, str]) -> str:
    if not profiles:
        return f"🪪 Aquí nadie ha contado quién es. Sospechoso.\n\n{USAGE}"
    ordered = sorted(profiles.items(), key=lambda item: names.get(item[0], "").casefold())
    lines = [
        f"<b>{display_name(names.get(user_id, ''))}</b>: {escape(profile)}"
        for user_id, profile in ordered
    ]
    return "\n".join(["🪪 <b>Quién es quién</b>", "", *lines])


def saved_text(saved: Sequence[str], unknown: Sequence[str], full: Sequence[str] = ()) -> str:
    """The answer to an admin's bulk update."""
    lines = []
    if saved:
        lines.append(f"🪪 Guardados ({len(saved)}): {_listed(saved)}")
    if full:
        lines.append(f"📏 Sin sitio para más ({len(full)}): {_listed(full)}. Reescribe su perfil.")
    if unknown:
        lines.append(
            f"🤷 Sin guardar ({len(unknown)}): {_listed(unknown)}. No sé quiénes son o hay "
            "varios que se llaman así; prueba con su @usuario."
        )
    return "\n".join(lines) or (
        "🪪 No he guardado nada. Pon uno por línea: <code>Ana: enfermera, odia los lunes</code>"
    )


def _listed(names: Sequence[str]) -> str:
    return ", ".join(display_name(name) for name in names)
