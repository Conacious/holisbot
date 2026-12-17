"""/vacila texts. Pure: data in, HTML out. Nobody is pinged."""

from __future__ import annotations

from holisbot.domain.jabs import JabRefusal
from holisbot.rendering.format import escape
from holisbot.rendering.titles import display_name

BUSY_TEXT = "🎤 Las buenas pullas necesitan reposo. Dame unos segundos."
ME_TEXT = "🎤 ¿A mí? Yo solo tomo nota. Y acabo de tomar una."
UNKNOWN_TEXT = (
    "🎤 No sé quién es. Prueba con su @usuario, o responde a un mensaje suyo con /vacila."
)
OPTED_OUT_TEXT = "Pediste que no guarde tus datos, así que no puedes participar."

_REFUSALS = {
    JabRefusal.NO_JOKES: "🎤 Tiene /bromas off. Con eso no se juega.",
    JabRefusal.OPTED_OUT: "🎤 Pidió que no guarde nada suyo, así que no tengo material.",
}


def refusal_text(refusal: JabRefusal) -> str:
    return _REFUSALS[refusal]


def jab_text(name: str, jab: str) -> str:
    return f"🎤 <b>Para {display_name(name)}</b>\n{escape(jab)}"
