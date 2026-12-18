"""The test bot starts even after a branch with a newer schema ran there."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from holisbot.db.connection import Database
from holisbot.db.migrations import LATEST_VERSION


def future_database(path: Path) -> None:
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE from_the_future (x)")
    connection.execute(f"PRAGMA user_version = {LATEST_VERSION + 1}")
    connection.commit()
    connection.close()


async def test_production_refuses_a_newer_schema(tmp_path: Path) -> None:
    path = tmp_path / "bot" / "holisbot.db"
    path.parent.mkdir()
    future_database(path)
    with pytest.raises(RuntimeError, match="newer than this build"):
        await Database(path).connect()


async def test_the_test_bot_sets_it_aside_and_starts_empty(tmp_path: Path) -> None:
    path = tmp_path / "bot" / "holisbot.db"
    path.parent.mkdir()
    future_database(path)
    db = Database(path, set_aside_newer=True)
    await db.connect()
    try:
        row = await db.fetchone("PRAGMA user_version")
        assert row is not None and row[0] == LATEST_VERSION
    finally:
        await db.close()
    kept = [p.name for p in path.parent.glob(f"holisbot-from-v{LATEST_VERSION + 1}-*.db")]
    assert len(kept) == 1
    assert (
        sqlite3.connect(path.parent / kept[0])
        .execute("SELECT name FROM sqlite_master WHERE name = 'from_the_future'")
        .fetchone()
    )
