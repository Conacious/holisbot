"""Rendering for modo silencio.

Pure: data in, HTML out. The quote goes through ``escape``, and the name is
plain text, never an @mention, so nobody gets pinged.
"""

from __future__ import annotations

import random

from holisbot.domain.models import Message
from holisbot.rendering.format import escape, format_date, plural
from holisbot.rendering.moments import truncate

DEAD_CHAT_LINES = (
    "¿Estáis muertos? 💀",
    "Hola, ¿hay alguien? Este grupo tiene menos vida que un cactus de plástico. 🌵",
    "Silencio absoluto. Empiezo a preocuparme. Que alguien diga algo, aunque sea «hola». 👀",
    "Aquí solo se oyen grillos. 🦗 ¿Seguís vivos?",
)


def _hours(hours: int) -> str:
    return f"{hours} {plural(hours, 'hora')}"


def silence_quote_text(message: Message, hours: int) -> str:
    # One line for the quote, so the splitter never cuts the <blockquote>.
    # Truncation happens before escaping, as in the momento del día.
    quote = escape(truncate(message.text or ""))
    who = escape(message.username or "Alguien")
    return (
        f"🦗 <b>Modo silencio</b>\n"
        f"{_hours(hours)} sin decir ni mu. Para romper el hielo, un clásico del "
        f"{format_date(message.local_date)}:\n"
        f"<blockquote>{quote}</blockquote>\n"
        f"— {who}"
    )


def silence_canned_text(hours: int, rng: random.Random) -> str:
    return (
        f"🦗 <b>Modo silencio</b>\n{_hours(hours)} sin decir ni mu.\n{rng.choice(DEAD_CHAT_LINES)}"
    )
