"""/perfil: who does what for a living. Pure.

Profiles make the games personal. They are personal data: they live in the
database, never in this (public) repository.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

MAX_PROFILE = 400
# ``/perfil + odia el cilantro`` adds to what is there instead of replacing it.
ADD = "+"


@dataclass(frozen=True, slots=True)
class Member:
    user_id: int
    name: str
    handle: str | None = None


def clean_profile(text: str) -> str:
    return " ".join(text.replace("@", "").split())[:MAX_PROFILE].strip()


def merged_profile(current: str | None, text: str) -> str | None:
    """What to store for ``text``: a new profile, or the old one and something else.

    None when the addition does not fit. Cutting it would lose what was just typed.
    """
    if not text.startswith(ADD):
        return clean_profile(text)
    added = " ".join(text.removeprefix(ADD).replace("@", "").split())
    whole = f"{current}; {added}" if current and added else current or added
    return whole if len(whole) <= MAX_PROFILE else None


def parse_profiles(text: str) -> list[tuple[str, str]]:
    """``Nombre: perfil`` lines; a leading dash is fine, other lines are ignored."""
    found = []
    for line in text.splitlines():
        name, colon, profile = line.strip().lstrip("-•* ").partition(":")
        if colon and name.strip() and clean_profile(profile):
            found.append((name.strip(), clean_profile(profile)))
    return found


def find_member(needle: str, members: Sequence[Member]) -> Member | None:
    """By @handle or full name, else by a first name only one member has."""
    target = fold(needle.strip().lstrip("@"))
    if not target:
        return None
    exact = [m for m in members if target in (fold(m.handle or ""), fold(m.name))]
    if exact:
        return exact[0] if len(exact) == 1 else None
    first = [m for m in members if fold(m.name).split()[:1] == [target]]
    return first[0] if len(first) == 1 else None


def fold(text: str) -> str:
    """Lowercase without accents, so ``Maria`` finds ``María``."""
    decomposed = unicodedata.normalize("NFKD", " ".join(text.split()).casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))
