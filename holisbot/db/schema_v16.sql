-- Schema v16: what makes the bot fit one group.
--
-- chat_settings is key/value on purpose: a new setting, or one that is later
-- retired, never needs a migration and never loses what a group had chosen.
--
-- member_vetoes is what a member does not want jokes about. Only they can
-- write it, and nothing shows it to anybody else.

CREATE TABLE IF NOT EXISTS chat_settings (
    chat_id    INTEGER NOT NULL,
    key        TEXT    NOT NULL,
    value      TEXT    NOT NULL,
    updated_at TEXT    NOT NULL,
    PRIMARY KEY (chat_id, key)
);

CREATE TABLE IF NOT EXISTS member_vetoes (
    chat_id    INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    veto       TEXT    NOT NULL,
    updated_at TEXT    NOT NULL,
    PRIMARY KEY (chat_id, user_id)
);
