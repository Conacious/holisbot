"""The post that tells the group a new version is in. Pure."""

from __future__ import annotations

from collections.abc import Mapping
from html import escape

from holisbot.domain.releases import Preview, Release

MAX_SHOWN = 8

INTROS = (
    "Me han actualizado. Mismo bot, peores intenciones:",
    "Versión nueva recién salida del horno:",
    "Me han abierto en canal y me han dejado así:",
    "Han tocado mis tripas. Esto es lo que cambia:",
    "Parche nuevo. Leed antes de quejaros:",
)


def _intro(version: str) -> str:
    # The same version always says the same thing, in every group and restart.
    return INTROS[sum(map(ord, version)) % len(INTROS)]


def _plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def preview_text(preview: Preview, authors: Mapping[str, str]) -> str:
    who = authors.get(preview.author, preview.author)
    lines = [
        f"🧪 <b>En pruebas</b>: la rama <code>{escape(preview.branch)}</code>"
        + (f" de <i>{escape(who)}</i>" if who else ""),
        f"<i>{escape(preview.subject)}</i> ({escape(preview.commit[:7])})",
    ]
    if preview.note:
        lines += ["", escape(preview.note)]
    lines += ["", "Hasta que alguien pruebe otra o se mergee algo en main."]
    return "\n".join(lines)


def release_text(release: Release, authors: Mapping[str, str]) -> str:
    """``authors`` turns a GitHub login into the name the group knows."""
    if release.preview is not None:
        return preview_text(release.preview, authors)
    lines = [f"🆕 <b>Holisbot {escape(release.version)}</b>", _intro(release.version), ""]
    shown = release.notes[:MAX_SHOWN]
    for change in shown:
        who = authors.get(change.author, change.author)
        credit = f" — <i>{escape(who)}</i>" if who else ""
        lines.append(f"• {escape(change.note)}{credit}")
    inside = release.inside + len(release.notes) - len(shown)
    if not shown:
        lines.append("Nada que se vea: todo por dentro.")
    elif inside:
        lines.append(f"Y {_plural(inside, 'cambio', 'cambios')} por dentro.")
    return "\n".join(lines)


NO_RELEASE_TEXT = "No sé qué versión soy: esta copia no viene de una release."
