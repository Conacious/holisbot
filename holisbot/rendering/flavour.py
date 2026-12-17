"""/ajustes, /frases and /veto texts. Pure: data in, HTML out."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from holisbot.domain.flavour import GroupStyle, StyleField, Tone
from holisbot.domain.house import MAX_LINE, MAX_LINES, RULES, Line, LineKind, Rule
from holisbot.domain.modules import Module, enabled
from holisbot.rendering.format import escape

_LABELS = {
    StyleField.PERSONA: "Cómo hablo",
    StyleField.ABOUT: "Quiénes sois",
    StyleField.TOPICS: "De qué habláis",
    StyleField.JOKES: "Bromas internas",
    StyleField.AVOID: "Qué evitar",
}

SETTINGS_USAGE = (
    "Los admins lo cambian así:\n"
    f"<code>/ajustes tono {'|'.join(Tone)}</code>\n"
    "<code>/ajustes personaje una abuela que lo ha visto todo</code>\n"
    "<code>/ajustes grupo compañeros de piso de la uni</code>\n"
    "<code>/ajustes temas fútbol, series, recetas</code>\n"
    "<code>/ajustes bromas el viaje de la furgoneta</code>\n"
    "<code>/ajustes evitar política</code>\n"
    "<code>/ajustes temas borrar</code>\n"
    "<code>/ajustes activar sorteo</code> o <code>apagar sorteo</code> (no borra nada)\n"
    f"<code>/ajustes regla {'|'.join(Rule)} 20</code>, o <code>borrar</code>\n"
    "/frases: vuestras preguntas, marrones y pullas al silencio.\n\n"
    "Lo del grupo se lo paso a la IA para los juegos, así que nada de secretos."
)

_KINDS = {
    LineKind.QUESTION: "Preguntas para /quien",
    LineKind.MESS: "Temas para /sobrevive",
    LineKind.NUDGE: "Cuando el grupo se calla",
}

LINES_USAGE = (
    "Los admins las cambian así:\n"
    "<code>/frases pregunta ¿Quién perdería las llaves dos veces hoy?</code>\n"
    "<code>/frases marron la barbacoa en la azotea</code>\n"
    "<code>/frases silencio ¿Otra vez viendo series sin avisar?</code>\n"
    "<code>/frases borrar 3</code>\n\n"
    "Las ve todo el grupo y los temas van a la IA. /forget no las borra: mejor sin nombres."
)
TOO_LONG_TEXT = f"Demasiado larga: caben {MAX_LINE} letras."
FULL_TEXT = f"No caben más: hay {MAX_LINES} de ese tipo. Borra alguna."
NO_SUCH_LINE_TEXT = "No hay ninguna frase con ese número."


def rule_range_text(rule: Rule) -> str:
    spec = RULES[rule]
    return f"<b>{rule.value}</b> ({spec.about}) va de {spec.low} a {spec.high}."


def lines_text(lines: Sequence[Line]) -> str:
    """With the number that deletes each one."""
    shown = ["💬 <b>Las frases de este grupo</b>"]
    for kind, label in _KINDS.items():
        own = [line for line in lines if line.kind is kind]
        shown += ["", f"<b>{label}</b>"]
        shown += [f"{line.id}. {escape(line.text)}" for line in own] or [
            "<i>ninguna añadida desde aquí</i>"
        ]
    return "\n".join([*shown, "", LINES_USAGE])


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


def settings_text(style: GroupStyle, choices: dict[Module, bool], rules: Mapping[Rule, int]) -> str:
    lines = ["⚙️ <b>Cómo es este grupo</b>", "", f"<b>Tono:</b> {style.tone.value}"]
    lines += [
        f"<b>{label}:</b> {escape(style.get(field)) or '<i>sin decir</i>'}"
        for field, label in _LABELS.items()
    ]
    lines += ["", "🎲 <b>Reglas</b>"]
    lines += [f"{rule.value}: {rules[rule]} <i>({RULES[rule].about})</i>" for rule in Rule]
    on = [module.value for module in Module if enabled(module, choices)]
    off = [module.value for module in Module if not enabled(module, choices)]
    lines += ["", f"✅ <b>Encendido:</b> {', '.join(on) or 'nada'}"]
    lines.append(f"💤 <b>Apagado:</b> {', '.join(off) or 'nada'}")
    return "\n".join([*lines, "", SETTINGS_USAGE])


def own_veto_text(vetoes: Sequence[str]) -> str:
    if not vetoes:
        return f"🛡 No tienes ningún veto.\n\n{VETO_USAGE}"
    return f"🛡 <b>Sobre ti no bromeo con:</b> {escape('; '.join(vetoes))}\n\n{VETO_USAGE}"
