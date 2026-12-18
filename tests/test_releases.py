"""The post about a new version: what it says, and that each group hears it once."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from holisbot.config import ReleaseConfig
from holisbot.db.connection import Database
from holisbot.domain.modules import Module
from holisbot.domain.releases import Change, Release, parse_release, read_release
from holisbot.handlers.releases import ReleaseHandlers
from holisbot.rendering.releases import INTROS, MAX_SHOWN, NO_RELEASE_TEXT, release_text
from tests.test_personal import CHAT, OTHER, Bot, build, run

RELEASE = Release(
    "v0.3.0",
    (
        Change(12, "Add /quien polls", "ana-dev", note="Ya podéis votar con /quien."),
        Change(13, "Fix names", "luisgh", note="Los nombres con <b> ya no rompen nada."),
        Change(14, "Bump the python group", "dependabot[bot]"),
    ),
)


def test_ci_output_is_read_and_anything_else_is_nothing() -> None:
    raw = json.dumps(
        {
            "version": "v1.2.3",
            "previous": "v1.2.2",
            "changes": [
                {"number": 7, "title": " Votes ", "author": "ana", "note": " Votad ", "bot": False},
                {"number": "x", "title": "broken"},
                {"title": ""},
            ],
        }
    )
    assert parse_release(raw) == Release("v1.2.3", (Change(7, "Votes", "ana", "Votad"),))
    assert parse_release("not json") is None
    assert parse_release('{"version": "latest"}') is None
    assert parse_release("[]") is None
    assert read_release(Path("/nonexistent/release.json")) is None


def test_the_post_says_what_the_authors_wrote_for_the_group() -> None:
    text = release_text(RELEASE, {"ana-dev": "Ana"})
    assert text.splitlines()[0] == "🆕 <b>Holisbot v0.3.0</b>"
    assert text.splitlines()[1] in INTROS
    assert "• Ya podéis votar con /quien. — <i>Ana</i>" in text
    assert "• Los nombres con &lt;b&gt; ya no rompen nada. — <i>luisgh</i>" in text
    assert "dependabot" not in text and "Bump" not in text
    assert text.endswith("Y 1 cambio por dentro.")


def test_a_long_release_is_cut_and_a_silent_one_says_so() -> None:
    many = Release("v2.0.0", tuple(Change(n, "t", "ana", note=f"Cosa {n}") for n in range(12)))
    text = release_text(many, {})
    assert text.count("• ") == MAX_SHOWN
    assert text.endswith(f"Y {12 - MAX_SHOWN} cambios por dentro.")
    silent = Release("v2.0.1", (Change(1, "Bump", "dependabot[bot]"),))
    assert release_text(silent, {}).endswith("Nada que se vea: todo por dentro.")


def test_author_names_come_from_the_configuration_and_stay_short() -> None:
    assert ReleaseConfig(authors={"ana-dev": " Ana "}).authors == {"ana-dev": "Ana"}
    with pytest.raises(ValidationError):
        ReleaseConfig(authors={"ana-dev": "x" * 41})
    with pytest.raises(ValidationError):
        ReleaseConfig(unknown=1)  # type: ignore[call-arg]


async def test_each_group_hears_of_a_version_once(db: Database, tmp_path: Path) -> None:
    app = await build(db, tmp_path)
    await app.flavour.set_module(OTHER, Module.NEWS, False, app.clock.now())
    bot = Bot()
    handlers = ReleaseHandlers(app, RELEASE)

    await handlers.announce(SimpleNamespace(bot=bot))
    assert len(bot.sent) == 1 and "v0.3.0" in bot.sent[0]
    # The chat that switched it off is marked too, and says nothing.
    assert await app.flavour.announced(OTHER) == "v0.3.0"

    await handlers.announce(SimpleNamespace(bot=bot))
    assert len(bot.sent) == 1

    await ReleaseHandlers(app, Release("v0.3.1", RELEASE.changes)).announce(
        SimpleNamespace(bot=bot)
    )
    assert len(bot.sent) == 2


async def test_nothing_to_say_is_not_said(db: Database, tmp_path: Path) -> None:
    app = await build(db, tmp_path)
    bot = Bot()
    silent = Release("v0.3.1", (RELEASE.changes[-1],))
    await ReleaseHandlers(app, silent).announce(SimpleNamespace(bot=bot))
    assert bot.sent == []
    assert await app.flavour.announced(CHAT) == "v0.3.1"


async def test_a_failed_post_is_tried_again_at_the_next_start(db: Database, tmp_path: Path) -> None:
    app = await build(db, tmp_path)

    class Down(Bot):
        async def send_message(self, *, text: str, **kwargs: Any) -> Any:
            raise RuntimeError("telegram is down")

    await ReleaseHandlers(app, RELEASE).announce(SimpleNamespace(bot=Down()))
    assert await app.flavour.announced(CHAT) is None


async def test_novedades_shows_this_version_or_says_it_has_none(
    db: Database, tmp_path: Path
) -> None:
    app = await build(db, tmp_path)
    assert "v0.3.0" in (await run(ReleaseHandlers(app, RELEASE).news))[0]
    app_without = await build(db, tmp_path, None)
    handlers = ReleaseHandlers(app_without)  # the default path does not exist here
    assert handlers.release is None
    assert await run(handlers.news) == [NO_RELEASE_TEXT]


TRY = {
    "version": "v0.1.1",
    "preview": {
        "branch": "planta-v2",
        "author": "antonio-gh",
        "commit": "abcdef1234567890abcdef1234567890abcdef12",
        "subject": "Water each other's plants",
        "note": "Ya podéis regar la planta de otro.",
    },
    "changes": [],
}


def test_a_tried_branch_says_whose_and_what() -> None:
    release = parse_release(json.dumps(TRY))
    assert release is not None and release.preview is not None
    assert release.key == "v0.1.1+abcdef1"
    text = release_text(release, {"antonio-gh": "Antonio"})
    assert "🧪 <b>En pruebas</b>: la rama <code>planta-v2</code> de <i>Antonio</i>" in text
    assert "(abcdef1)" in text and "Ya podéis regar la planta de otro." in text
    broken = {**TRY, "preview": {"branch": "x", "commit": "not a sha"}}
    assert parse_release(json.dumps(broken)).preview is None  # type: ignore[union-attr]


async def test_each_tried_commit_is_told_once_and_main_after_it(
    db: Database, tmp_path: Path
) -> None:
    app = await build(db, tmp_path)
    bot = Bot()
    tried = parse_release(json.dumps(TRY))
    assert tried is not None
    for _ in range(2):
        await ReleaseHandlers(app, tried).announce(SimpleNamespace(bot=bot))
    assert sum("En pruebas" in text for text in bot.sent) == 2  # once in each chat
    await ReleaseHandlers(app, RELEASE).announce(SimpleNamespace(bot=bot))
    assert sum("Holisbot v0.3.0" in text for text in bot.sent) == 2
