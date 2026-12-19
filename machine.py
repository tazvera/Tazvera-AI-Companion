"""What this machine can carry, and what to turn off if it is small.

A 4 GB vision model on a laptop with 6 GB free is not a feature, it is a
mistake waiting to happen. This reads the two numbers that decide it — free
disk and total memory — and gives a straight recommendation.

It reads nothing else, sends nothing anywhere, and does not install anything.
"""

import shutil
from dataclasses import dataclass

# Rough footprints, from the model cards. Deliberately rounded up.
MODEL_FOOTPRINTS = {
    "qwen2.5:0.5b": 0.5,
    "qwen2.5:1.5b": 1.2,
    "qwen2.5:3b": 2.0,
    "qwen3.5:4b": 2.6,
    "llava": 4.7,
}

# Leave room for the system, the database and the user's own files.
DISK_HEADROOM_GB = 3.0
# The operating system and a browser are already using memory before the model
# starts, so the model cannot have all of it.
RAM_RESERVE_GB = 2.0


@dataclass(frozen=True)
class MachineFit:
    free_disk_gb: float
    total_ram_gb: float
    recommended_text_model: str
    vision_model_fits: bool
    notes: list[str]

    def to_dict(self) -> dict:
        return {
            "free_disk_gb": round(self.free_disk_gb, 1),
            "total_ram_gb": round(self.total_ram_gb, 1),
            "recommended_text_model": self.recommended_text_model,
            "vision_model_fits": self.vision_model_fits,
            "notes": self.notes,
        }


def fits(free_disk_gb: float, total_ram_gb: float) -> MachineFit:
    """Say which models this machine can actually hold."""
    usable_disk = max(free_disk_gb - DISK_HEADROOM_GB, 0.0)
    usable_ram = max(total_ram_gb - RAM_RESERVE_GB, 0.0)
    notes: list[str] = []

    text_choice = "qwen2.5:0.5b"
    for name in ("qwen2.5:1.5b", "qwen2.5:3b", "qwen3.5:4b"):
        if MODEL_FOOTPRINTS[name] <= usable_disk and MODEL_FOOTPRINTS[name] * 1.2 <= usable_ram:
            text_choice = name

    vision_fits = (
        MODEL_FOOTPRINTS["llava"] <= usable_disk
        and MODEL_FOOTPRINTS["llava"] * 1.2 <= usable_ram
    )

    if not vision_fits:
        notes.append(
            "A vision model does not fit here. Leave vision off; presence cues "
            "still work without one."
        )
    if total_ram_gb < 8:
        notes.append(
            "Under 8 GB of memory: keep one model loaded at a time, and do not "
            "run the browser and the model together if it feels slow."
        )
    if usable_disk < 1.0:
        notes.append("Very little free disk: free some space before pulling any model.")

    return MachineFit(
        free_disk_gb=free_disk_gb,
        total_ram_gb=total_ram_gb,
        recommended_text_model=text_choice,
        vision_model_fits=vision_fits,
        notes=notes,
    )


def warnings_for(fit: MachineFit, config) -> list[str]:
    """Settings that ask this machine for more than it can give.

    A flag being on does not make the hardware bigger. Saying so here means the
    mismatch is visible before a request fails.
    """
    warnings = []

    if getattr(config, "vision_enabled", False) and not fit.vision_model_fits:
        warnings.append(
            "Vision is on, but this machine cannot hold a vision model. "
            "Presence cues will work; descriptions will not."
        )

    if getattr(config, "voice_enabled", False) and fit.total_ram_gb < 8:
        warnings.append(
            "Voice is on with under 8 GB of memory. Speech models load on top of "
            "the text model; expect slowness or a swap."
        )

    model = (getattr(config, "vision_model", "") or "").strip()
    if model and not fit.vision_model_fits:
        warnings.append(
            f"VISION_MODEL is set to {model}, which does not fit on this machine."
        )

    return warnings


def suggested_env(fit: MachineFit) -> dict[str, str]:
    """The settings that fit this machine, ready to copy into the environment.

    Advice that has to be translated into variable names is advice that gets
    skipped, so this returns the names and values directly.
    """
    settings = {"AI_MODEL": fit.recommended_text_model}

    if fit.vision_model_fits:
        settings["VISION_ENABLED"] = "true"
    else:
        # Turning it on would only produce 503s and a slow machine.
        settings["VISION_ENABLED"] = "false"

    return settings


def read_machine(path: str = "/") -> MachineFit:
    """The real numbers, from this machine."""
    free_disk_gb = shutil.disk_usage(path).free / (1024 ** 3)
    total_ram_gb = _total_ram_gb()
    return fits(free_disk_gb, total_ram_gb)


def _total_ram_gb() -> float:
    try:
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemTotal:"):
                    kib = float(line.split()[1])
                    return kib / (1024 ** 2)
    except OSError:
        pass
    return 0.0
