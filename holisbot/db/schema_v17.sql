-- Schema v17: /frases, what a group adds to the bot's own lines.
--
-- Who wrote each one is not stored: they belong to the group, like its
-- settings, and only admins write them.

CREATE TABLE IF NOT EXISTS chat_lines (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id    INTEGER NOT NULL,
    kind       TEXT    NOT NULL,
    text       TEXT    NOT NULL,
    updated_at TEXT    NOT NULL,
    UNIQUE (chat_id, kind, text)
);
