"""Modo silencio: one nudge per quiet period, only where it is wanted."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from holisbot.config import Settings
from holisbot.context import AppContext
from holisbot.db.privacy import PrivacyRepository
from holisbot.domain.modules import Module
from holisbot.domain.silence import is_waking, period_key, silence_due, waking_seconds
from holisbot.domain.time import ChatClock
from holisbot.handlers.silence import SilenceHandlers, build_silence_service
from holisbot.rendering.silence import DEAD_CHAT_LINES

CHAT_ID = -100
OTHER_CHAT = -200
MADRID = ZoneInfo("Europe/Madrid")
WEEK = date(2026, 11, 23)  # a Monday


def at(day: date, hour: int = 12, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=MADRID).astimezone(UTC)


@dataclass(frozen=True)
class FrozenClock(ChatClock):
    at: datetime = datetime(2026, 1, 1, tzinfo=UTC)

    def now(self) -> datetime:
        return self.at


def settings(tmp_path: Path) -> Settings:
    return Settings(
        telegram={"bot_token": "123:abc", "allowed_chat_ids": {CHAT_ID, OTHER_CHAT}},
        app={"db_path": tmp_path / "live.db"},
    )


def build_app(db, tmp_path: Path, now: datetime) -> AppContext:
    app = AppContext.build(settings(tmp_path), db=db)
    app.clock = FrozenClock("Europe/Madrid", now)
    return app


class Outbox:
    def __init__(self, fail: bool = False) -> None:
        self.sent: list[tuple[int, str]] = []
        self.fail = fail

    async def __call__(self, chat_id: int, text: str) -> None:
        if self.fail:
            raise RuntimeError("telegram is down")
        self.sent.append((chat_id, text))


# -- modo silencio: the pure part ----------------------------------------------


def test_only_waking_hours_count_as_silence() -> None:
    # 22:00 to 11:00 the next day: one hour before bed, one after waking.
    assert waking_seconds(at(WEEK, 22), at(WEEK + timedelta(1), 11), MADRID, 10, 23) == 7200
    assert waking_seconds(at(WEEK, 12), at(WEEK, 11), MADRID, 10, 23) == 0
    # A whole night of silence counts for nothing.
    assert waking_seconds(at(WEEK, 23), at(WEEK + timedelta(1), 10), MADRID, 10, 23) == 0
    # sleep_hour 24 means midnight.
    assert waking_seconds(at(WEEK, 22), at(WEEK + timedelta(1), 0), MADRID, 10, 24) == 7200


def test_waking_seconds_are_real_seconds_across_dst() -> None:
    spring = date(2026, 3, 29)  # clocks go forward at 02:00, outside the window
    assert waking_seconds(at(spring, 0), at(spring, 23, 59), MADRID, 1, 23) == 21 * 3600


def test_silence_is_due_only_while_awake() -> None:
    last = at(WEEK, 9)
    kwargs = {"hours": 8, "wake_hour": 10, "sleep_hour": 23}
    assert not silence_due(last, at(WEEK, 17, 59), MADRID, **kwargs)
    assert silence_due(last, at(WEEK, 18), MADRID, **kwargs)
    # Plenty of silence, but it is midnight.
    assert not silence_due(last, at(WEEK + timedelta(1), 0, 30), MADRID, **kwargs)
    assert is_waking(at(WEEK, 10), MADRID, 10, 23)
    assert not is_waking(at(WEEK, 23), MADRID, 10, 23)


def test_waking_window_is_validated() -> None:
    with pytest.raises(ValidationError):
        Settings(silence={"wake_hour": 23, "sleep_hour": 10})
    with pytest.raises(ValidationError):
        Settings(silence={"hours": 0})


# -- modo silencio: the job ----------------------------------------------------


async def write(app: AppContext, make_message, message_id: int, ts: datetime, **fields) -> None:
    await app.messages.insert_many(
        [make_message(chat_id=CHAT_ID, message_id=message_id, ts_utc=ts, **fields)]
    )


async def test_silence_fires_once_per_quiet_period(db, tmp_path, make_message) -> None:
    app = build_app(db, tmp_path, at(WEEK, 9))
    await write(app, make_message, 1, at(WEEK, 9))
    service = build_silence_service(app, [CHAT_ID])
    outbox = Outbox()

    assert await service.check(outbox, at(WEEK, 16)) == 0  # 6 waking hours
    assert await service.check(outbox, at(WEEK, 18)) == 1
    for later in (at(WEEK, 18, 15), at(WEEK, 22), at(WEEK + timedelta(1), 12)):
        assert await service.check(outbox, later) == 0
    # A restart builds a new service; the claim in job_runs still holds.
    assert await build_silence_service(app, [CHAT_ID]).check(outbox, at(WEEK, 19)) == 0
    assert len(outbox.sent) == 1
    chat_id, text = outbox.sent[0]
    assert chat_id == CHAT_ID
    assert "Modo silencio" in text
    assert "9 horas sin decir ni mu" in text
    assert any(line in text for line in DEAD_CHAT_LINES)

    # Someone writes: a new quiet period starts, and it can fire once more.
    await write(app, make_message, 2, at(WEEK + timedelta(1), 13))
    assert await service.check(outbox, at(WEEK + timedelta(1), 20)) == 0
    assert await service.check(outbox, at(WEEK + timedelta(1), 21)) == 1
    assert await service.check(outbox, at(WEEK + timedelta(1), 22)) == 0
    assert len(outbox.sent) == 2


async def test_failed_send_releases_the_period_for_a_retry(db, tmp_path, make_message) -> None:
    app = build_app(db, tmp_path, at(WEEK, 9))
    await write(app, make_message, 1, at(WEEK, 9))
    service = build_silence_service(app, [CHAT_ID])

    assert await service.check(Outbox(fail=True), at(WEEK, 18)) == 0
    outbox = Outbox()
    assert await service.check(outbox, at(WEEK, 18, 15)) == 1
    assert await service.check(outbox, at(WEEK, 18, 30)) == 0
    assert len(outbox.sent) == 1
    assert await app.jobs.last_run(period_key(CHAT_ID, at(WEEK, 9))) == WEEK


async def test_silence_only_speaks_where_it_is_switched_on(db, tmp_path, make_message) -> None:
    app = build_app(db, tmp_path, at(WEEK, 20))
    for chat_id in (CHAT_ID, OTHER_CHAT):
        await app.messages.insert_many(
            [make_message(chat_id=chat_id, message_id=1, ts_utc=at(WEEK, 9))]
        )
    sent: list[int] = []

    async def send_message(*, chat_id: int, **kwargs: object) -> None:
        sent.append(chat_id)

    context = SimpleNamespace(bot=SimpleNamespace(send_message=send_message))
    handlers = SilenceHandlers(app)
    await handlers.tick(context)
    assert sent == []
    await app.flavour.set_module(OTHER_CHAT, Module.SILENCE, True, at(WEEK, 20))
    await handlers.tick(context)
    assert sent == [OTHER_CHAT]


async def test_a_never_active_chat_is_left_alone(db, tmp_path) -> None:
    app = build_app(db, tmp_path, at(WEEK, 9))
    outbox = Outbox()
    assert await build_silence_service(app, [CHAT_ID]).check(outbox, at(WEEK, 20)) == 0


async def test_silence_quotes_an_old_quotable_message(db, tmp_path, make_message) -> None:
    app = build_app(db, tmp_path, at(WEEK, 9))
    old = WEEK - timedelta(days=30)
    await write(app, make_message, 10, at(old), text="La paella <de> mi madre & la tuya", user_id=7)
    await write(app, make_message, 1, at(WEEK, 9))
    outbox = Outbox()

    assert await build_silence_service(app, [CHAT_ID]).check(outbox, at(WEEK, 18)) == 1
    [(_, text)] = outbox.sent
    assert "<blockquote>La paella &lt;de&gt; mi madre &amp; la tuya</blockquote>" in text
    assert "un clásico del 24/10/2026" in text


async def test_silence_never_quotes_edited_deleted_forgotten_or_opted_out(
    db, tmp_path, make_message
) -> None:
    app = build_app(db, tmp_path, at(WEEK, 9))
    old = WEEK - timedelta(days=30)
    await write(app, make_message, 10, at(old), text="esto lo edité después", user_id=2)
    await app.messages.apply_edit(CHAT_ID, 10, "esto ya no es lo que era", at(old, 13))
    await write(app, make_message, 11, at(old), text="esto lo borré enseguida", user_id=3)
    await db.execute(
        "UPDATE messages SET deleted_at = ? WHERE chat_id = ? AND message_id = 11",
        ("2026-10-24T13:00:00.000Z", CHAT_ID),
    )
    await write(app, make_message, 12, at(old), text="me fui y lo olvidé todo", user_id=4)
    await PrivacyRepository(db).forget_user([CHAT_ID], 4, now=datetime.now(UTC))
    await write(app, make_message, 13, at(old), text="yo no quiero salir aquí", user_id=5)
    await app.users.set_opted_out(CHAT_ID, 5, "user5", None, True)
    await write(app, make_message, 14, at(WEEK - timedelta(days=2)), text="demasiado reciente")
    await write(app, make_message, 15, at(old), text="ok", user_id=6)
    await write(app, make_message, 1, at(WEEK, 9))

    service = build_silence_service(app, [CHAT_ID])
    for seed in range(10):
        assert await service.old_quote(CHAT_ID, WEEK, random.Random(seed)) is None
    outbox = Outbox()
    assert await service.check(outbox, at(WEEK, 18)) == 1
    assert "<blockquote>" not in outbox.sent[0][1]
