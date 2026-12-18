"""Reports that open on tap: what is folded, what a tap shows, and what it refuses."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from holisbot.config import Settings
from holisbot.context import AppContext
from holisbot.handlers.folds import FoldHandlers
from holisbot.rendering.folds import headline, parse
from holisbot.services.folds import ReportCache

CHAT_ID = -100


def settings() -> Settings:
    return Settings(
        telegram={"bot_token": "123:abc", "allowed_chat_ids": {CHAT_ID}, "admin_user_ids": set()},
        app={"db_path": "unused.db"},
    )


class FakeQuery:
    def __init__(self, data: str) -> None:
        self.data = data
        self.answers: list[tuple[str | None, bool]] = []
        self.edits: list[str] = []
        self.edit_markup = None

    async def answer(self, text: str | None = None, show_alert: bool = False) -> None:
        self.answers.append((text, show_alert))

    async def edit_message_text(self, text: str, **kwargs) -> None:
        self.edits.append(text)
        self.edit_markup = kwargs.get("reply_markup")


class FakeMessage:
    def __init__(self) -> None:
        self.replies: list[str] = []

    async def reply_text(self, text: str, **kwargs) -> None:
        self.replies.append(text)


def tap(data: str, chat_id: int = CHAT_ID) -> tuple[SimpleNamespace, FakeQuery]:
    query = FakeQuery(data)
    update = SimpleNamespace(
        effective_chat=SimpleNamespace(id=chat_id),
        effective_user=SimpleNamespace(id=1),
        effective_message=FakeMessage(),
        callback_query=query,
    )
    return update, query


# -- pure parts -------------------------------------------------------------


def test_headline_is_the_first_paragraph() -> None:
    text = "💬 <b>Resumen</b>\n📊 <b>01/06/2026</b>\n\n<b>Total:</b> 2 mensajes"
    assert headline(text) == "💬 <b>Resumen</b>\n📊 <b>01/06/2026</b>"
    assert headline("solo una línea") == "solo una línea"


def test_parse_accepts_only_our_own_data() -> None:
    assert parse("fo:d:2026-06-01") == ("show", "d", "2026-06-01")
    assert parse("fc:w:2026-05-25") == ("hide", "w", "2026-05-25")
    assert parse("fo:r:Ab3_-9xZ") == ("show", "r", "Ab3_-9xZ")

    for data in ("", "sum:today", "fo:x:2026-06-01", "fo:d:", "fo:d:../etc", "fo:d:a:b", "fx:d:1"):
        assert parse(data) is None


# -- cache ------------------------------------------------------------------


def test_cache_answers_only_its_own_chat_and_only_while_fresh() -> None:
    now = [0.0]
    cache = ReportCache(ttl=60, clock=lambda: now[0])
    token = cache.put(CHAT_ID, "informe")

    assert cache.get(CHAT_ID, token) == "informe"
    assert cache.get(CHAT_ID + 1, token) is None
    assert cache.get(CHAT_ID, "no-existe") is None

    now[0] = 61
    assert cache.get(CHAT_ID, token) is None


def test_cache_drops_the_oldest_when_full() -> None:
    now = [0.0]
    cache = ReportCache(ttl=600, limit=2, clock=lambda: now[0])
    first = cache.put(CHAT_ID, "uno")
    now[0] = 1
    second = cache.put(CHAT_ID, "dos")
    now[0] = 2
    third = cache.put(CHAT_ID, "tres")

    assert cache.get(CHAT_ID, first) is None
    assert cache.get(CHAT_ID, second) == "dos"
    assert cache.get(CHAT_ID, third) == "tres"


# -- handler ----------------------------------------------------------------


async def test_show_rebuilds_the_day_and_hide_folds_it_again(db, make_message) -> None:
    app = AppContext.build(settings(), db=db)
    await app.messages.insert_many(
        [
            make_message(
                message_id=1,
                user_id=1,
                username="Pablo",
                ts_utc=datetime(2026, 6, 1, 10, tzinfo=UTC),
            )
        ]
    )
    handler = FoldHandlers(app)

    update, query = tap("fo:d:2026-06-01")
    await handler.callback(update, SimpleNamespace())
    assert query.answers == [(None, False)]
    assert "Pablo" in query.edits[0]
    assert query.edit_markup.inline_keyboard[0][0].callback_data == "fc:d:2026-06-01"

    update, query = tap("fc:d:2026-06-01")
    await handler.callback(update, SimpleNamespace())
    assert query.edits == ["💬 <b>Resumen del chat diario</b> 💬\n📊 <b>01/06/2026</b>"]
    assert query.edit_markup.inline_keyboard[0][0].callback_data == "fo:d:2026-06-01"


async def test_show_uses_the_cache_for_window_reports(db) -> None:
    app = AppContext.build(settings(), db=db)
    token = app.folds.put(CHAT_ID, "💬 <b>Resumen de hoy</b>\n\n<b>Mensajes:</b> 3")
    handler = FoldHandlers(app)

    update, query = tap(f"fo:r:{token}")
    await handler.callback(update, SimpleNamespace())
    assert query.edits == ["💬 <b>Resumen de hoy</b>\n\n<b>Mensajes:</b> 3"]


async def test_an_expired_or_foreign_window_report_says_so(db) -> None:
    app = AppContext.build(settings(), db=db)
    token = app.folds.put(CHAT_ID + 1, "de otro chat")
    handler = FoldHandlers(app)

    update, query = tap(f"fo:r:{token}")
    await handler.callback(update, SimpleNamespace())
    assert query.answers == [("Ese informe ya no está. Pídelo otra vez.", True)]
    assert query.edits == []


async def test_malformed_or_unknown_data_changes_nothing(db) -> None:
    app = AppContext.build(settings(), db=db)
    handler = FoldHandlers(app)

    for data in ("sum:today", "fo:d:no-es-fecha", "fo:d:2026-13-40"):
        update, query = tap(data)
        await handler.callback(update, SimpleNamespace())
        assert query.edits == [], data


async def test_taps_from_chats_not_served_are_ignored(db) -> None:
    app = AppContext.build(settings(), db=db)
    update, query = tap("fo:d:2026-06-01", chat_id=-999)

    await FoldHandlers(app).callback(update, SimpleNamespace())
    assert query.edits == []
