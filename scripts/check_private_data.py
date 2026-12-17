"""Refuse secrets and real Telegram ids in tracked files. Standard library only.

The repository is public and the bot is for private groups, so nothing about a
real one may land here. Names cannot be guessed: list yours, one per line, in
``.private-terms`` (ignored by git) or in the PRIVATE_TERMS variable, and they
are refused too. Findings say where, never what.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

PLACEHOLDER_CHAT = "-1001234567890"
PATTERNS = {
    "Telegram bot token": re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}"),
    "OpenRouter key": re.compile(r"sk-or-v1-[A-Za-z0-9]{10,}"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}"),
    "private key": re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
    "real Telegram chat id": re.compile(rf"(?!{PLACEHOLDER_CHAT}\b)-100\d{{10}}\b"),
}


def private_terms() -> list[str]:
    local = Path(".private-terms")
    text = os.environ.get("PRIVATE_TERMS", "")
    if local.exists():
        text += "\n" + local.read_text(encoding="utf-8")
    return [term.strip() for term in text.splitlines() if term.strip()]


def findings(name: str, text: str, terms: list[str]) -> list[str]:
    checks = dict(PATTERNS)
    if terms:
        words = "|".join(re.escape(term) for term in terms)
        checks["private term"] = re.compile(rf"(?<!\w)(?:{words})(?!\w)", re.IGNORECASE)
    return [
        f"{name}:{number}: {what}"
        for number, line in enumerate(text.splitlines(), start=1)
        for what, pattern in checks.items()
        if pattern.search(line)
    ]


def main() -> int:
    listed = subprocess.run(  # new files too: the point is to catch them in time
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    terms = private_terms()
    found: list[str] = []
    for name in filter(None, listed.split("\0")):
        path = Path(name)
        if path.is_file():
            found += findings(name, path.read_text(encoding="utf-8", errors="ignore"), terms)
    print("\n".join(found) or f"no private data found ({len(terms)} private terms checked)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
