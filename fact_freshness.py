"""Which shipped facts were read at an older commit than we have now.

The app cannot reach a repository from here — nothing leaves the machine — so it
cannot fetch. What it can do is notice that a fact quotes an older commit than
another fact from the same repository, and say so, so somebody can look.
"""

from collections import defaultdict


def stale_facts(entries) -> list[dict]:
    """Facts whose commit is behind the newest commit seen for their repository."""
    newest: dict[str, str] = defaultdict(str)
    for entry in entries:
        repository = getattr(entry, "repository", "") or ""
        commit = getattr(entry, "commit", "") or ""
        if repository and commit and commit > newest[repository]:
            newest[repository] = commit

    behind = []
    for entry in entries:
        repository = getattr(entry, "repository", "") or ""
        commit = getattr(entry, "commit", "") or ""
        if not repository or not commit:
            continue
        if commit < newest[repository]:
            behind.append(
                {
                    "title": getattr(entry, "title", ""),
                    "repository": repository,
                    "commit": commit,
                    "newest": newest[repository],
                }
            )
    return behind


def summary(entries) -> dict:
    behind = stale_facts(entries)
    return {
        "checked": sum(
            1 for entry in entries if getattr(entry, "repository", "")
        ),
        "behind": len(behind),
        "facts": behind,
        "note": (
            "Nothing is fetched: this compares the commits our own facts quote."
        ),
    }
