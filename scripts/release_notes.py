"""The next version and what changed since the last one. Standard library only.

    python3 scripts/release_notes.py <owner/repo> release.json release.md
    python3 scripts/release_notes.py --preview <owner/repo> <branch> <login> release.json

The second form is for a branch tried on the test bot: no version of its own,
just who is trying what. The note comes from the branch's open pull request.

Changes are the pull requests merged since the last ``v*`` tag, read from the
squash-merge titles ("Title (#12)") and from GitHub with the job's token. A PR
labelled ``minor`` or ``major`` bumps that part; anything else, the patch.

A PR may say what the group should read under a "## Para el grupo" heading: that
is what the bot announces instead of its title.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

FIRST = (0, 1, 0)
GROUP_HEADING = re.compile(r"^#+\s*para el grupo\s*$", re.IGNORECASE | re.MULTILINE)
MAX_NOTE = 500


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def last_tag() -> str | None:
    tags = git("tag", "--list", "v[0-9]*", "--sort=-v:refname", "--merged", "HEAD").split()
    return tags[0] if tags else None


def bump(tag: str | None, labels: set[str]) -> str:
    if tag is None:
        return "v{}.{}.{}".format(*FIRST)
    major, minor, patch = (int(part) for part in tag.lstrip("v").split("."))
    if "major" in labels:
        return f"v{major + 1}.0.0"
    if "minor" in labels:
        return f"v{major}.{minor + 1}.0"
    return f"v{major}.{minor}.{patch + 1}"


def pull(repo: str, number: int) -> dict[str, object]:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/pulls/{number}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)  # type: ignore[no-any-return]


def group_note(body: str) -> str:
    """The "Para el grupo" section, as one paragraph."""
    match = GROUP_HEADING.search(body)
    if match is None:
        return ""
    rest = body[match.end() :]
    section = re.split(r"^#+\s", rest, maxsplit=1, flags=re.MULTILINE)[0]
    section = re.sub(r"<!--.*?-->", "", section, flags=re.DOTALL)
    return " ".join(section.split())[:MAX_NOTE]


def changes(repo: str, since: str | None) -> list[dict[str, object]]:
    span = f"{since}..HEAD" if since else "HEAD"
    found = []
    for subject in git("log", "--first-parent", "--reverse", "--format=%s", span).splitlines():
        match = re.search(r"\(#(\d+)\)$", subject)
        if match is None:
            continue
        data = pull(repo, int(match[1]))
        user = data.get("user") or {}
        labels = {label["name"] for label in data.get("labels") or []}  # type: ignore[union-attr]
        found.append(
            {
                "number": int(match[1]),
                "title": str(data.get("title") or subject),
                "author": str(user.get("login", "")),  # type: ignore[union-attr]
                "bot": str(user.get("type", "")) == "Bot",  # type: ignore[union-attr]
                "note": group_note(str(data.get("body") or "")),
                "labels": sorted(labels),
            }
        )
    return found


def markdown(release: dict[str, object]) -> str:
    lines = []
    for change in release["changes"]:  # type: ignore[attr-defined]
        lines.append(f"- {change['title']} (#{change['number']}) by @{change['author']}")
        if change["note"]:
            lines.append(f"  > {change['note']}")
    return "\n".join(lines) or "No pull requests since the last release."


def _get(repo: str, path: str) -> object:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def preview(repo: str, branch: str, login: str, json_path: str) -> int:
    owner = repo.split("/")[0]
    query = urllib.parse.urlencode({"head": f"{owner}:{branch}", "state": "open"})
    pulls = _get(repo, f"pulls?{query}")
    body = str(pulls[0].get("body") or "") if isinstance(pulls, list) and pulls else ""
    release = {
        "version": last_tag() or "v{}.{}.{}".format(*FIRST),
        "preview": {
            "branch": branch,
            "author": login,
            "commit": git("rev-parse", "HEAD").strip(),
            "subject": git("log", "-1", "--format=%s").strip(),
            "note": group_note(body),
        },
        "changes": [],
    }
    Path(json_path).write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n")
    print(release["version"])
    return 0


def main() -> int:
    if sys.argv[1] == "--preview":
        return preview(*sys.argv[2:6])
    repo, json_path, markdown_path = sys.argv[1:4]
    since = last_tag()
    found = changes(repo, since)
    labels = {label for change in found for label in change["labels"]}  # type: ignore[attr-defined]
    release = {
        "version": bump(since, labels),
        "previous": since,
        "commit": git("rev-parse", "HEAD").strip(),
        "date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "changes": found,
    }
    Path(json_path).write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n")
    Path(markdown_path).write_text(markdown(release) + "\n")
    print(release["version"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
