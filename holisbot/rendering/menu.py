"""What Telegram shows when somebody types "/", and the first hello. Pure."""

from __future__ import annotations

from holisbot.domain.modules import Module, enabled

# The ones worth finding by accident. /help has them all.
_MENU: tuple[tuple[Module | None, str, str], ...] = (
    (Module.TRIALS, "juicio", "La IA dicta sentencia sobre la última bronca"),
    (Module.PORRAS, "porra", "Apostar monedas"),
    (Module.SURVIVAL, "sobrevive", "Un marrón mortal y tu plan para salir vivo"),
    (Module.WHO, "quien", "¿Quién es más probable que…? A votar"),
    (Module.JABS, "vacila", "Una pulla a medida para quien digas"),
    (Module.PLANTS, "planta", "Tu planta, y las sorpresas que va dando"),
    (None, "monedas", "Tu saldo y los ricos del grupo"),
    (Module.DUELS, "duelo", "Tu duelo de la semana"),
    (Module.SUMMARY, "resumen", "Qué me he perdido"),
    (None, "stats", "Cómo va el día"),
    (None, "top", "Quién habla más"),
    (Module.TITLES, "apodos", "Los apodos de la semana"),
    (Module.PLANS, "quedada", "Montar un plan"),
    (Module.REMINDERS, "recordatorio", "Te lo recuerdo en el grupo"),
    (Module.RAFFLE, "sorteo", "A quién le toca"),
    (Module.HALL, "hall", "Los récords del grupo"),
    (Module.ON_THIS_DAY, "taldia", "Qué se decía aquí hace un año"),
    (Module.WRAPPED, "wrapped", "El resumen del mes o del año"),
    (None, "perfil", "Tu oficio, gustos y manías"),
    (None, "veto", "Con qué no bromear sobre ti (en privado)"),
    (None, "ajustes", "El tono, las reglas y las funciones del grupo"),
    (None, "frases", "Vuestras preguntas, marrones y frases"),
    (None, "privacidad", "Qué datos guardo"),
    (None, "help", "Todo lo que sé hacer"),
)

PRIVATE_MENU = (("veto", "Con qué no bromear sobre ti"),)

WELCOME_TEXT = (
    "🤖 <b>Hola. Soy el notario del grupo.</b> Desde ahora tomo nota de lo que decís, y lo "
    "usaré en vuestra contra.\n\n"
    "Para que acierte con vosotros:\n"
    "1. Un admin me cuenta cómo sois con /ajustes: tono, personaje, temas, bromas internas."
    " Con /frases añade las vuestras.\n"
    "2. Cada uno dice quién es: <code>/perfil enfermera, del Betis, llega tarde a todo</code>\n"
    "3. ¿Algo con lo que no se bromea? /veto, en privado.\n\n"
    "Luego discutid un rato y pedid un /juicio. Todo lo demás está en /help, y lo que "
    "guardo, en /privacidad."
)


def menu(choices: dict[Module, bool]) -> list[tuple[str, str]]:
    """``(command, description)`` for what works in this chat."""
    return [
        (command, text)
        for module, command, text in _MENU
        if module is None or enabled(module, choices)
    ]


def not_served_text(chat_id: int) -> str:
    return (
        f"🔒 Este chat no está autorizado, así que no guardo nada. Su ID es <code>{chat_id}</code>: "
        "añádelo a <code>HOLISBOT_TELEGRAM__ALLOWED_CHAT_IDS</code> y reiníciame."
    )
