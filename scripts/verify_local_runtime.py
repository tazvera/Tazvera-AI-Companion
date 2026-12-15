"""Check a local Ollama runtime before wiring it in.

    python scripts/verify_local_runtime.py --model gemma2:2b
    python scripts/verify_local_runtime.py --model gemma2:2b --live-prompt

What it will not do: it never pulls a model, never touches the network beyond
loopback, and never prints a key or a stored memory. If the model is missing it
tells you the command to run yourself.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from errors import BrainError
from local_provider import DEFAULT_BASE_URL, LocalModelProvider

SMOKE_CHECKS = (
    ("en", "Reply in one short English sentence: confirm the local AI is online."),
    ("hi", "एक छोटे हिंदी वाक्य में पुष्टि करें कि लोकल AI सक्रिय है।"),
    ("mr", "एका छोट्या मराठी वाक्यात पुष्टी करा की स्थानिक AI सुरू आहे."),
)


def run_verification(
    base_url: str, model: str, timeout: float, live_prompt: bool
) -> int:
    try:
        provider = LocalModelProvider(
            model=model, base_url=base_url, timeout_seconds=timeout
        )
    except ValueError as error:
        print(f"[CONFIG ERROR] {error}")
        return 2

    print(f"[1/2] Checking the local runtime at {provider.base_url} ...")

    try:
        health = provider.check_runtime_health()
    except BrainError as error:
        print(f"[UNAVAILABLE] {error}")
        return 1

    print(f"      installed models: {', '.join(health['installed_models']) or 'none'}")

    if not health["model_installed"]:
        print(
            f"[MISSING MODEL] {model!r} is not installed. Run this yourself: "
            f"ollama pull {model}"
        )
        return 1

    if not live_prompt:
        print("[OK] Runtime reachable and the model is installed.")
        return 0

    print("[2/2] Sending one short prompt in English, Hindi and Marathi ...")

    for language, prompt in SMOKE_CHECKS:
        try:
            reply = provider.generate(prompt, language)
        except BrainError as error:
            print(f"      [{language}] FAILED -> {error}")
            return 1
        print(f"      [{language}] {reply[:100]}")

    print("[SUCCESS] The local model answered in all three languages.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify a local Ollama runtime without downloading anything."
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default="gemma2:2b")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--live-prompt",
        action="store_true",
        help="Also send one prompt in each language",
    )
    args = parser.parse_args(argv)

    return run_verification(
        base_url=args.base_url,
        model=args.model,
        timeout=args.timeout,
        live_prompt=args.live_prompt,
    )


if __name__ == "__main__":
    raise SystemExit(main())
