"""/ajustes and /veto texts. Pure: data in, HTML out."""

from __future__ import annotations

from collections.abc import Sequence

from holisbot.domain.flavour import GroupStyle, StyleField, Tone
from holisbot.domain.modules import Module, enabled
from holisbot.rendering.format import escape

_LABELS = {
    StyleField.ABOUT: "Quiénes sois",
    StyleField.TOPICS: "De qué habláis",
    StyleField.JOKES: "Bromas internas",
    StyleField.AVOID: "Qué evitar",
}

SETTINGS_USAGE = (
    "Los admins lo cambian así:\n"
    f"<code>/ajustes tono {'|'.join(Tone)}</code>\n"
    "<code>/ajustes grupo compañeros de piso de la uni</code>\n"
    "<code>/ajustes temas fútbol, series, recetas</code>\n"
    "<code>/ajustes bromas el viaje de la furgoneta</code>\n"
    "<code>/ajustes evitar política</code>\n"
    "<code>/ajustes temas borrar</code>\n"
    "<code>/ajustes activar sorteo</code> o <code>apagar sorteo</code> (no borra nada)\n\n"
    "Lo del grupo se lo paso a la IA para los juegos, así que nada de secretos."
)

VETO_USAGE = (
    "<code>/veto mi trabajo, mi ex</code>: con eso no bromeo sobre ti.\n"
    "<code>/veto borrar</code>: lo quita.\n\n"
    "No se lo enseño a nadie del grupo, ni a los admins. A la IA sí se lo paso cuando "
    "sales en un juego, para que lo evite. No es infalible: si se le escapa algo, avisa."
)


def module_off_text(module: Module) -> str:
    return (
        "💤 Eso está apagado en este grupo. Un admin puede encenderlo con "
        f"<code>/ajustes activar {module.value}</code>."
    )


def settings_text(style: GroupStyle, choices: dict[Module, bool]) -> str:
    lines = ["⚙️ <b>Cómo es este grupo</b>", "", f"<b>Tono:</b> {style.tone.value}"]
    lines += [
        f"<b>{label}:</b> {escape(style.get(field)) or '<i>sin decir</i>'}"
        for field, label in _LABELS.items()
    ]
    on = [module.value for module in Module if enabled(module, choices)]
    off = [module.value for module in Module if not enabled(module, choices)]
    lines += ["", f"✅ <b>Encendido:</b> {', '.join(on) or 'nada'}"]
    lines.append(f"💤 <b>Apagado:</b> {', '.join(off) or 'nada'}")
    return "\n".join([*lines, "", SETTINGS_USAGE])


def own_veto_text(vetoes: Sequence[str]) -> str:
    if not vetoes:
        return f"🛡 No tienes ningún veto.\n\n{VETO_USAGE}"
    return f"🛡 <b>Sobre ti no bromeo con:</b> {escape('; '.join(vetoes))}\n\n{VETO_USAGE}"
