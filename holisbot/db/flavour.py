"""Persistence for /ajustes, /frases and /veto.

What a chat never set comes from :class:`GroupDefaults`, the configuration.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import replace
from datetime import datetime

from holisbot.db.connection import Database
from holisbot.domain.flavour import GroupStyle, StyleField, Tone
from holisbot.domain.house import (
    MAX_LINES,
    RULES,
    GroupDefaults,
    Line,
    LineKind,
    Rule,
    valid_rule,
)
from holisbot.domain.modules import Module, enabled
from holisbot.domain.time import iso_utc

_TONE_KEY = "tono"
_MODULE_PREFIX = "modulo:"
_RULE_PREFIX = "regla:"
_ANNOUNCED_KEY = "novedades:version"
_ON, _OFF = "on", "off"


class FlavourRepository:
    def __init__(self, db: Database, defaults: GroupDefaults | None = None) -> None:
        self._db = db
        self._defaults = defaults or GroupDefaults()

    async def style(self, chat_id: int) -> GroupStyle:
        rows = await self._db.fetchall(
            "SELECT key, value FROM chat_settings WHERE chat_id = ?", (chat_id,)
        )
        stored = {str(row["key"]): str(row["value"]) for row in rows}
        style = self._defaults.style
        if stored.get(_TONE_KEY) in set(Tone):
            style = replace(style, tone=Tone(stored[_TONE_KEY]))
        for field in StyleField:
            if field.value in stored:
                style = style.with_field(field, stored[field.value])
        return style

    async def modules(self, chat_id: int) -> dict[Module, bool]:
        """What the chat or the configuration chose, for :func:`~holisbot.domain.modules.enabled`."""
        rows = await self._db.fetchall(
            "SELECT key, value FROM chat_settings WHERE chat_id = ? AND key LIKE ?",
            (chat_id, f"{_MODULE_PREFIX}%"),
        )
        stored = {str(r["key"]).removeprefix(_MODULE_PREFIX): r["value"] == _ON for r in rows}
        chosen = {module: stored[module.value] for module in Module if module.value in stored}
        return {**self._defaults.modules, **chosen}

    async def module_on(self, chat_id: int, module: Module) -> bool:
        return enabled(module, await self.modules(chat_id))

    async def set_module(self, chat_id: int, module: Module, on: bool, now: datetime) -> None:
        await self._set(chat_id, f"{_MODULE_PREFIX}{module.value}", _ON if on else _OFF, now)

    async def set_tone(self, chat_id: int, tone: Tone, now: datetime) -> None:
        await self._set(chat_id, _TONE_KEY, tone.value, now)

    async def set_field(self, chat_id: int, field: StyleField, value: str, now: datetime) -> None:
        """An empty value goes back to the configuration's, which is usually empty too."""
        await self._set_or_clear(chat_id, field.value, value, now)

    async def rules(self, chat_id: int) -> dict[Rule, int]:
        """Every rule, whoever decided it."""
        rows = await self._db.fetchall(
            "SELECT key, value FROM chat_settings WHERE chat_id = ? AND key LIKE ?",
            (chat_id, f"{_RULE_PREFIX}%"),
        )
        stored = {str(r["key"]).removeprefix(_RULE_PREFIX): str(r["value"]) for r in rows}
        rules = {rule: self._defaults.rules.get(rule, RULES[rule].default) for rule in Rule}
        for rule in Rule:
            value = stored.get(rule.value, "")
            # A range can shrink in a later version, with the old number stored.
            if value.isdecimal() and valid_rule(rule, int(value)):
                rules[rule] = int(value)
        return rules

    async def rule(self, chat_id: int, rule: Rule) -> int:
        return (await self.rules(chat_id))[rule]

    async def set_rule(self, chat_id: int, rule: Rule, value: int | None, now: datetime) -> None:
        """None goes back to the default."""
        text = "" if value is None else str(value)
        await self._set_or_clear(chat_id, f"{_RULE_PREFIX}{rule.value}", text, now)

    async def announced(self, chat_id: int) -> str | None:
        """The last version this chat was told about."""
        row = await self._db.fetchone(
            "SELECT value FROM chat_settings WHERE chat_id = ? AND key = ?",
            (chat_id, _ANNOUNCED_KEY),
        )
        return None if row is None else str(row["value"])

    async def set_announced(self, chat_id: int, version: str, now: datetime) -> None:
        await self._set(chat_id, _ANNOUNCED_KEY, version, now)

    async def _set_or_clear(self, chat_id: int, key: str, value: str, now: datetime) -> None:
        if value:
            await self._set(chat_id, key, value, now)
        else:
            await self._db.execute(
                "DELETE FROM chat_settings WHERE chat_id = ? AND key = ?", (chat_id, key)
            )

    async def _set(self, chat_id: int, key: str, value: str, now: datetime) -> None:
        await self._db.execute(
            """
            INSERT INTO chat_settings (chat_id, key, value, updated_at) VALUES (?, ?, ?, ?)
            ON CONFLICT (chat_id, key) DO UPDATE SET
                value = excluded.value, updated_at = excluded.updated_at
            """,
            (chat_id, key, value, iso_utc(now)),
        )

    # -- the group's own lines ---------------------------------------------

    async def lines(self, chat_id: int) -> list[Line]:
        """What this chat added, oldest first. Not the configuration's."""
        rows = await self._db.fetchall(
            "SELECT id, kind, text FROM chat_lines WHERE chat_id = ? ORDER BY id", (chat_id,)
        )
        known = set(LineKind)
        return [
            Line(int(row["id"]), LineKind(row["kind"]), str(row["text"]))
            for row in rows
            if row["kind"] in known
        ]

    async def texts(self, chat_id: int, kind: LineKind) -> list[str]:
        """Everything to choose from: the chat's and the configuration's."""
        own = [line.text for line in await self.lines(chat_id) if line.kind is kind]
        return list(dict.fromkeys([*own, *self._defaults.lines.get(kind, ())]))

    async def add_line(self, chat_id: int, kind: LineKind, text: str, now: datetime) -> bool:
        """False when the chat has no room for more. A repeated one is fine."""
        async with self._db.transaction() as connection:
            cursor = await connection.execute(
                "SELECT COUNT(*) FROM chat_lines WHERE chat_id = ? AND kind = ?",
                (chat_id, kind.value),
            )
            row = await cursor.fetchone()
            if row is not None and int(row[0]) >= MAX_LINES:
                return False
            await connection.execute(
                """
                INSERT INTO chat_lines (chat_id, kind, text, updated_at) VALUES (?, ?, ?, ?)
                ON CONFLICT (chat_id, kind, text) DO NOTHING
                """,
                (chat_id, kind.value, text, iso_utc(now)),
            )
        return True

    async def delete_line(self, chat_id: int, line_id: int) -> bool:
        return (
            await self._db.execute(
                "DELETE FROM chat_lines WHERE chat_id = ? AND id = ?", (chat_id, line_id)
            )
        ) > 0

    async def vetoes(self, chat_id: int) -> dict[int, str]:
        rows = await self._db.fetchall(
            "SELECT user_id, veto FROM member_vetoes WHERE chat_id = ?", (chat_id,)
        )
        return {int(row["user_id"]): str(row["veto"]) for row in rows}

    async def own_vetoes(self, user_id: int, chat_ids: Collection[int]) -> list[str]:
        """The distinct vetoes of one member across the served chats."""
        rows = await self._db.fetchall(
            "SELECT chat_id, veto FROM member_vetoes WHERE user_id = ? ORDER BY chat_id",
            (user_id,),
        )
        return list(dict.fromkeys(str(r["veto"]) for r in rows if int(r["chat_id"]) in chat_ids))

    async def set_veto(
        self, user_id: int, chat_ids: Collection[int], veto: str, now: datetime
    ) -> int:
        """Store it in every served chat that knows this member. 0 if none does.

        It is written in private, where there is no group to tell apart. Whoever
        used /forget is not known anywhere.
        """
        async with self._db.transaction() as connection:
            saved = 0
            for chat_id in chat_ids:
                cursor = await connection.execute(
                    """
                    INSERT INTO member_vetoes (chat_id, user_id, veto, updated_at)
                    SELECT chat_id, user_id, ?, ? FROM users
                    WHERE chat_id = ? AND user_id = ? AND opted_out = 0
                    ON CONFLICT (chat_id, user_id) DO UPDATE SET
                        veto = excluded.veto, updated_at = excluded.updated_at
                    """,
                    (veto, iso_utc(now), chat_id, user_id),
                )
                saved += max(cursor.rowcount, 0)
        return saved

    async def delete_veto(self, user_id: int) -> bool:
        return (
            await self._db.execute("DELETE FROM member_vetoes WHERE user_id = ?", (user_id,))
        ) > 0
