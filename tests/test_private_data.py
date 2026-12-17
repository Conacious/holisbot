"""The guard that keeps real groups out of a public repository."""

from __future__ import annotations

from scripts.check_private_data import PLACEHOLDER_CHAT, findings


def test_it_finds_secrets_ids_and_listed_names_without_repeating_them() -> None:
    chat = "-100" + "9876543210"
    token = "12345678:" + "A" * 35
    text = f"ok\nid = {chat}\nt = {token}\nHola, PEPA.\nid = {PLACEHOLDER_CHAT}\nPepazo\n"
    found = findings("f.py", text, ["Pepa"])
    assert [line.partition(": ")[0] for line in found] == ["f.py:2", "f.py:3", "f.py:4"]
    assert not any(secret in "".join(found) for secret in (chat, token, "PEPA", "Pepa"))
