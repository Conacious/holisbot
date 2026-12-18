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
class Release:
    version: str
    changes: tuple[Change, ...] = ()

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
    return Release(str(data["version"]), tuple(changes))


def read_release(path: Path) -> Release | None:
    try:
        return parse_release(path.read_text(encoding="utf-8"))
    except OSError:
        return None
