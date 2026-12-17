"""Persistence for /ajustes and /veto."""

from __future__ import annotations

from collections.abc import Collection
from datetime import datetime

from holisbot.db.connection import Database
from holisbot.domain.flavour import GroupStyle, StyleField, Tone
from holisbot.domain.modules import Module, enabled
from holisbot.domain.time import iso_utc

_TONE_KEY = "tono"
_MODULE_PREFIX = "modulo:"
_ON, _OFF = "on", "off"


class FlavourRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def style(self, chat_id: int) -> GroupStyle:
        rows = await self._db.fetchall(
            "SELECT key, value FROM chat_settings WHERE chat_id = ?", (chat_id,)
        )
        stored = {str(row["key"]): str(row["value"]) for row in rows}
        style = GroupStyle()
        if stored.get(_TONE_KEY) in set(Tone):
            style = GroupStyle(tone=Tone(stored[_TONE_KEY]))
        for field in StyleField:
            style = style.with_field(field, stored.get(field.value, ""))
        return style

    async def modules(self, chat_id: int) -> dict[Module, bool]:
        """Only what the chat chose; see :func:`~holisbot.domain.modules.enabled`."""
        rows = await self._db.fetchall(
            "SELECT key, value FROM chat_settings WHERE chat_id = ? AND key LIKE ?",
            (chat_id, f"{_MODULE_PREFIX}%"),
        )
        stored = {str(r["key"]).removeprefix(_MODULE_PREFIX): r["value"] == _ON for r in rows}
        return {module: stored[module.value] for module in Module if module.value in stored}

    async def module_on(self, chat_id: int, module: Module) -> bool:
        return enabled(module, await self.modules(chat_id))

    async def set_module(self, chat_id: int, module: Module, on: bool, now: datetime) -> None:
        await self._set(chat_id, f"{_MODULE_PREFIX}{module.value}", _ON if on else _OFF, now)

    async def set_tone(self, chat_id: int, tone: Tone, now: datetime) -> None:
        await self._set(chat_id, _TONE_KEY, tone.value, now)

    async def set_field(self, chat_id: int, field: StyleField, value: str, now: datetime) -> None:
        """An empty value clears the setting."""
        if value:
            await self._set(chat_id, field.value, value, now)
        else:
            await self._db.execute(
                "DELETE FROM chat_settings WHERE chat_id = ? AND key = ?", (chat_id, field.value)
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
