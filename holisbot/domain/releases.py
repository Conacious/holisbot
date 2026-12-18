"""Which version is running and what changed in it. Pure.

CI writes ``release.json`` into the image (scripts/release_notes.py); a local
build has none, and then there is nothing to announce.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

VERSION = re.compile(r"^v\d+\.\d+\.\d+$")
MAX_TEXT = 500


@dataclass(frozen=True, slots=True)
class Change:
    number: int
    title: str
    author: str
    # The PR's "Para el grupo": what the group reads. Without one the change
    # only counts as work done inside.
    note: str = ""


@dataclass(frozen=True, slots=True)
class Preview:
    """A branch someone is trying on the test bot, not a release."""

    branch: str
    author: str
    commit: str
    subject: str
    note: str = ""


@dataclass(frozen=True, slots=True)
class Release:
    version: str
    changes: tuple[Change, ...] = ()
    preview: Preview | None = None

    @property
    def key(self) -> str:
        """What a chat is marked with once told: each tried commit is new."""
        return f"{self.version}+{self.preview.commit[:7]}" if self.preview else self.version

    @property
    def worth_telling(self) -> bool:
        return self.preview is not None or bool(self.notes)

    @property
    def notes(self) -> tuple[Change, ...]:
        return tuple(change for change in self.changes if change.note)

    @property
    def inside(self) -> int:
        """Changes nobody wrote a word for the group about."""
        return len(self.changes) - len(self.notes)


def parse_release(raw: str) -> Release | None:
    """None for anything that is not a release CI wrote."""
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict) or not VERSION.match(str(data.get("version", ""))):
        return None
    changes = []
    for item in data.get("changes") or []:
        if not isinstance(item, dict) or not str(item.get("title", "")).strip():
            continue
        try:
            number = int(item.get("number", 0))
        except TypeError, ValueError:
            continue
        changes.append(
            Change(
                number=number,
                title=str(item["title"]).strip()[:MAX_TEXT],
                author=str(item.get("author", "")).strip(),
                note=str(item.get("note", "")).strip()[:MAX_TEXT],
            )
        )
    return Release(str(data["version"]), tuple(changes), _preview(data.get("preview")))


def _preview(data: object) -> Preview | None:
    if not isinstance(data, dict):
        return None
    branch, commit = str(data.get("branch", "")).strip(), str(data.get("commit", "")).strip()
    if not branch or not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return None
    return Preview(
        branch=branch[:100],
        author=str(data.get("author", "")).strip(),
        commit=commit,
        subject=str(data.get("subject", "")).strip()[:MAX_TEXT],
        note=str(data.get("note", "")).strip()[:MAX_TEXT],
    )


def read_release(path: Path) -> Release | None:
    try:
        return parse_release(path.read_text(encoding="utf-8"))
    except OSError:
        return None
