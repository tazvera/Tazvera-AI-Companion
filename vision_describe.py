"""Eyes that can say what they see, using a local vision model.

The Haar-cascade path in local_vision.py answers "is someone there". This module
answers "what is in front of me", and only when a vision model is installed
locally. It never downloads one: a missing model is a clear 503, not a silent
two-hundred-megabyte surprise.

Same rules as the rest of the camera path: explicit consent, a size cap, nothing
stored, and no call to anything that is not loopback.
"""

import base64
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


class VisionModelUnavailableError(RuntimeError):
    """No local vision model is installed, or it could not be reached."""


class SceneDescriptionError(ValueError):
    """The request cannot be answered as asked."""


@dataclass(frozen=True)
class SceneDescription:
    text: str
    model: str
    # Said out loud so a caller cannot mistake this for stored memory.
    stored: bool = False

    def as_dict(self) -> dict:
        return {"text": self.text, "model": self.model, "stored": self.stored}


class SceneDescriber(Protocol):
    name: str

    def describe(self, frame: bytes, question: str = "") -> SceneDescription:
        ...


DEFAULT_QUESTION = "Describe what you see in one or two plain sentences."


class OllamaVisionDescriber:
    """Talks to a local Ollama vision model over loopback.

    Ollama's /api/generate accepts an ``images`` list of base64 strings, which is
    what a vision-tagged model such as llava or qwen2.5-vl reads.
    """

    def __init__(
        self,
        model: str,
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 60.0,
        max_frame_bytes: int = 4 * 1024 * 1024,
    ) -> None:
        if not model:
            raise VisionModelUnavailableError("No vision model is configured.")

        host = base_url.split("//")[-1].split(":")[0]
        if host not in {"127.0.0.1", "localhost", "::1"}:
            raise SceneDescriptionError(
                "The vision model must be on this machine; "
                f"{base_url} is not loopback."
            )

        self.model = model
        self.name = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_frame_bytes = max_frame_bytes

    def describe(self, frame: bytes, question: str = "") -> SceneDescription:
        if not frame:
            raise SceneDescriptionError("An empty frame cannot be described.")
        if len(frame) > self._max_frame_bytes:
            raise SceneDescriptionError(
                f"Frame is {len(frame)} bytes; the limit is {self._max_frame_bytes}."
            )

        payload = json.dumps(
            {
                "model": self.model,
                "prompt": (question or DEFAULT_QUESTION).strip(),
                "images": [base64.b64encode(frame).decode("ascii")],
                "stream": False,
            }
        ).encode("utf-8")

        request = urllib.request.Request(
            f"{self._base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as error:
            raise VisionModelUnavailableError(
                f"Could not reach the vision model on this machine: {error}"
            ) from None
        except (ValueError, OSError) as error:
            raise VisionModelUnavailableError(
                f"The vision model did not answer properly: {error}"
            ) from None

        text = (body.get("response") or "").strip()
        if not text:
            raise VisionModelUnavailableError(
                "The vision model answered with nothing; it may not be a vision model."
            )

        return SceneDescription(text=text[:2000], model=self.model)


def answer_about_frame(
    describer: SceneDescriber,
    brain,
    frame: bytes,
    question: str,
    language: str = "mr",
) -> dict:
    """Look, then answer the question with what was seen.

    The description is passed to the model as context for this one answer and
    then dropped: it is not stored, not remembered, and not added to the thread.
    """
    clean_question = (question or "").strip()
    if not clean_question:
        raise SceneDescriptionError("A question is needed to answer about a frame.")

    scene = describer.describe(frame, question=clean_question)

    if getattr(brain, "name", "none") == "none":
        return {
            "description": scene.text,
            "reply": "",
            "model": scene.model,
            "answered": False,
            "stored": False,
            "detail": "No local model is connected, so only the description is returned.",
        }

    reply = brain.generate(
        clean_question,
        language,
        context=f"[What the camera sees right now]\n{scene.text}",
    )

    return {
        "description": scene.text,
        "reply": reply,
        "model": scene.model,
        "answered": True,
        "stored": False,
    }
