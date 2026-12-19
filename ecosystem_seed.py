"""Put the shipped chain facts into the store on first run.

The facts live in the repository, and until now only the tests loaded them, so a
fresh install answered every chain question with "nothing documented" while the
answers sat in a file beside it.

Seeding is idempotent: it runs once, marks itself with one entry, and never
overwrites what the person added later.
"""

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


def seed(knowledge_base, facts_path: Path) -> int:
    """Load the shipped facts once. Returns how many were added."""
    if any(entry.source == SEED_MARKER for entry in knowledge_base.all()):
        return 0

    added = 0
    for row in load_facts(facts_path):
        knowledge_base.add(
            title=f"{row['topic']}: {row['title']}",
            body=row["body"],
            source=row["source"],
        )
        added += 1

    if added:
        # One marker entry, so a second start does not duplicate everything.
        knowledge_base.add(
            title="ecosystem-seed: shipped chain facts",
            body=f"The {added} chain and wallet facts shipped with this project were loaded.",
            source=SEED_MARKER,
        )

    return added
