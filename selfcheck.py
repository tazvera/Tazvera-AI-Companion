"""One answer to "what works on this machine, and what do I do next".

Every status endpoint already says its own truth. This collects them so a person
does not have to visit five places to find out why the companion feels half
finished.
"""

from dataclasses import asdict, dataclass, field


@dataclass
class Check:
    name: str
    works: bool
    detail: str
    fix: str = ""


@dataclass
class SelfCheck:
    checks: list[Check] = field(default_factory=list)

    def add(self, check: Check) -> None:
        self.checks.append(check)

    def to_dict(self) -> dict:
        working = [c.name for c in self.checks if c.works]
        missing = [c for c in self.checks if not c.works]
        return {
            "working": working,
            "missing": [c.name for c in missing],
            "checks": [asdict(c) for c in self.checks],
            "next_steps": [c.fix for c in missing if c.fix],
            "complete": not missing,
        }


def build_selfcheck(
    model_name: str,
    memory_ready: bool,
    vision: dict,
    voice: dict,
    facts: int,
    events: int,
    machine: dict | None = None,
    ecosystem: dict | None = None,
    wallet_ready: bool = False,
    coverage: dict | None = None,
    self_checks: dict | None = None,
) -> dict:
    """Turn the individual statuses into one list with the next step attached."""
    report = SelfCheck()

    suggested = "qwen2.5:3b"
    if machine is not None and machine.get("recommended_text_model"):
        suggested = machine["recommended_text_model"]

    report.add(
        Check(
            name="brain",
            works=model_name not in ("", "none"),
            detail=f"model: {model_name or 'none'}",
            fix=f"Start Ollama and pull a model: ollama pull {suggested}",
        )
    )

    report.add(
        Check(
            name="memory",
            works=memory_ready,
            detail="encrypted store ready" if memory_ready else "memory is off",
            fix="Set MEMORY_ENABLED=true and MEMORY_ENCRYPTION_KEY",
        )
    )

    report.add(
        Check(
            name="eyes_presence",
            works=bool(vision.get("enabled")),
            detail="camera cues" if vision.get("enabled") else "vision is off",
            fix="Set VISION_ENABLED=true",
        )
    )

    # Never tell someone to download what their machine cannot hold.
    vision_fix = "Pull a vision model and set VISION_MODEL (about 4-5 GB)"
    if machine is not None and machine.get("vision_model_fits") is False:
        vision_fix = (
            "A vision model does not fit on this machine; leave vision off. "
            "Presence cues work without one."
        )

    report.add(
        Check(
            name="eyes_description",
            works=bool(vision.get("can_describe")),
            detail=f"vision model: {vision.get('model') or 'none'}",
            fix=vision_fix,
        )
    )

    report.add(
        Check(
            name="ears",
            works=bool(voice.get("speech_to_text")),
            detail="speech to text ready" if voice.get("speech_to_text") else "no speech to text",
            fix="pip install faster-whisper and set VOICE_ENABLED=true",
        )
    )

    report.add(
        Check(
            name="mouth",
            works=bool(voice.get("text_to_speech")),
            detail="speech out ready" if voice.get("text_to_speech") else "no speech out",
            fix="Install piper with a voice model and set VOICE_ENABLED=true",
        )
    )

    if ecosystem is not None:
        answered = int(ecosystem.get("answered", 0))
        total = int(ecosystem.get("total", 0))
        report.add(
            Check(
                name="chain_knowledge",
                works=bool(total and answered == total),
                detail=f"{answered} of {total} chain questions answered from sourced facts",
                fix=(
                    "Add chain and wallet facts with a source: "
                    "POST /ecosystem/facts, or the panel on /ui"
                ),
            )
        )

    if self_checks is not None:
        fired = ", ".join(f"{name} {count}" for name, count in sorted(self_checks.items()))
        report.add(
            Check(
                name="self_checks",
                works=True,
                detail=(
                    f"checks that fired since start: {fired}"
                    if fired
                    else "no check has fired since start"
                ),
                fix="Nothing to fix; this is a count, not a fault.",
            )
        )

    report.add(
        Check(
            name="wallet",
            works=wallet_ready,
            detail="a read-only balance endpoint is configured"
            if wallet_ready
            else "no wallet endpoint is configured",
            fix="Set WALLET_READ_URL and WALLET_ADDRESS to read a balance.",
        )
    )

    if coverage is not None:
        answered = int(coverage.get("answered", 0))
        total = int(coverage.get("total", 0))
        report.add(
            Check(
                name="knowledge_coverage",
                works=total > 0 and answered == total,
                detail=f"{answered} of {total} shipped questions answered from a sourced fact",
                fix="Add the missing facts with POST /ecosystem/facts, source included.",
            )
        )

    report.add(
        Check(
            name="what_it_knows",
            works=facts > 0 or events > 0,
            detail=f"{facts} facts, {events} events",
            fix="Add a fact on the page, or record an event with memory on",
        )
    )

    return report.to_dict()
