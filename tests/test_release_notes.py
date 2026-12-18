"""What the release step decides: the version, and what the group reads."""

from __future__ import annotations

from scripts.release_notes import bump, group_note, markdown


def test_versions_start_at_0_1_0_and_bump_the_patch_unless_labelled() -> None:
    assert bump(None, set()) == "v0.1.0"
    assert bump("v0.1.9", set()) == "v0.1.10"
    assert bump("v0.1.9", {"minor"}) == "v0.2.0"
    assert bump("v0.4.2", {"minor", "major"}) == "v1.0.0"


def test_the_group_section_is_one_paragraph_and_ends_at_the_next_heading() -> None:
    body = (
        "Technical stuff.\n\n## Para el grupo\n<!-- write it for them -->\n"
        "Ya podéis votar\ncon /quien.\n\n## Tests\nmake check"
    )
    assert group_note(body) == "Ya podéis votar con /quien."
    assert group_note("No section here") == ""
    assert group_note("### para el GRUPO\n" + "x" * 900) == "x" * 500


def test_the_release_page_lists_each_change_and_who_made_it() -> None:
    release = {
        "changes": [
            {"number": 9, "title": "Votes", "author": "ana", "note": "Ya hay /quien."},
            {"number": 10, "title": "Bump", "author": "dependabot[bot]", "note": ""},
        ]
    }
    assert markdown(release) == (
        "- Votes (#9) by @ana\n  > Ya hay /quien.\n- Bump (#10) by @dependabot[bot]"
    )
    assert markdown({"changes": []}) == "No pull requests since the last release."
