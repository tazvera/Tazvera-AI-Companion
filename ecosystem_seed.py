"""Put the shipped chain facts into the store on first run.

The facts live in the repository, and until now only the tests loaded them, so a
fresh install answered every chain question with "nothing documented" while the
answers sat in a file beside it.

Seeding is idempotent: it runs once, marks itself with one entry, and never
overwrites what the person added later.
"""

import hashlib
import json
from pathlib import Path

SEED_MARKER = "ecosystem-seed"


def load_facts(path: Path) -> list[dict]:
    if not Path(path).is_file():
        return []
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def facts_fingerprint(facts_path: Path) -> str:
    """A short hash of the shipped facts, so a changed file can be noticed."""
    data = Path(facts_path).read_bytes() if Path(facts_path).is_file() else b""
    return hashlib.sha256(data).hexdigest()[:12]


def seed(knowledge_base, facts_path: Path) -> int:
    """Load the shipped facts, and refresh them when the file changes.

    An install that was seeded once used to keep its first copy for ever, so a
    corrected fact never reached it. The marker now carries a fingerprint: when
    the file changes, the shipped entries are replaced and the marker updated.
    Facts the person added are never touched.
    """
    fingerprint = facts_fingerprint(facts_path)
    marker = next(
        (entry for entry in knowledge_base.all() if entry.source == SEED_MARKER), None
    )

    if marker is not None:
        if fingerprint in (marker.body or ""):
            return 0

        # The shipped file changed: drop the old shipped entries, keep the rest.
        for entry in knowledge_base.all():
            if entry.source != SEED_MARKER and entry.source.startswith("tazvera/"):
                knowledge_base.delete(entry.id)
        knowledge_base.delete(marker.id)

    added = 0
    for row in load_facts(facts_path):
        knowledge_base.add(
            title=f"{row['topic']}: {row['title']}",
            body=row["body"],
            source=row["source"],
            origin="shipped",
        )
        added += 1

    if added:
        # One marker entry, so a second start does not duplicate everything.
        knowledge_base.add(
            title="ecosystem-seed: shipped chain facts",
            body=f"The {added} chain and wallet facts shipped with this project were loaded. fingerprint {fingerprint}",
            source=SEED_MARKER,
            origin="shipped",
        )

    return added
