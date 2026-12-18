"""Reports that open on tap. Pure: text and callback data, no buttons.

A folded report is its first paragraph: the title and the date or window it
covers. Tapping "Ver detalle" sends the whole report back in the same message,
and "Ocultar" folds it again. Nothing is opened by default, so a busy chat
scrolls past one line per report instead of a screen.
"""

from __future__ import annotations

import re
from typing import Final

SHOW: Final = "fo"
HIDE: Final = "fc"

# "d" daily report and "w" weekly report, both keyed by an ISO date; "r" a window
# report, keyed by a token into the cache because its text cannot be rebuilt;
# "j" a trial, keyed by its id.
KINDS: Final = frozenset({"d", "w", "r", "j"})

_DATA = re.compile(r"f([oc]):([dwrj]):([0-9A-Za-z_-]{1,40})")


def headline(text: str) -> str:
    """The first paragraph, which is what stays visible while folded."""
    return text.split("\n\n", 1)[0]


def show_data(kind: str, key: str) -> str:
    return f"{SHOW}:{kind}:{key}"


def hide_data(kind: str, key: str) -> str:
    return f"{HIDE}:{kind}:{key}"


def parse(data: str) -> tuple[str, str, str] | None:
    """``(action, kind, key)`` for our own callback data, else None."""
    match = _DATA.fullmatch(data)
    if match is None or match.group(2) not in KINDS:
        return None
    action, kind, key = match.groups()
    return ("show" if action == "o" else "hide", kind, key)
