"""Tazvera AI Companion — FastAPI application.

Status: v0.1.0 skeleton. The AI Brain is NOT connected yet. ``/chat``
returns a fixed placeholder reply and reports ``status="brain_not_connected"``.
No memory, no voice and no task execution is implemented.
"""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from config import Settings, load_settings

APP_NAME = "Tazvera AI Companion"
APP_DESCRIPTION = "Privacy-first multilingual AI companion"
APP_VERSION = "0.1.0"

# Reject oversized requests (docs/SECURITY-ARCHITECTURE.md, section 7).
MAX_MESSAGE_LENGTH = 2000

Language = Literal["auto", "hi", "mr", "en"]
DEFAULT_LANGUAGE = "mr"

# Placeholder text only: the AI Brain is not connected yet.
PLACEHOLDER_REPLIES: dict[str, str] = {
    "mr": "नमस्कार! मी Tazvera AI Companion आहे. माझे AI Brain अजून विकसित होत आहे.",
    "hi": "नमस्ते! मैं Tazvera AI Companion हूँ। मेरा AI Brain अभी विकसित हो रहा है।",
    "en": "Hello! I am Tazvera AI Companion. My AI Brain is still being developed.",
}

EMPTY_MESSAGE_REPLIES: dict[str, str] = {
    "mr": "कृपया तुमचा संदेश लिहा.",
    "hi": "कृपया अपना संदेश लिखें।",
    "en": "Please write your message.",
}


class ChatRequest(BaseModel):
    """Incoming chat message.

    ``message`` is required and capped at MAX_MESSAGE_LENGTH characters;
    ``language`` accepts only the supported values, so an unknown language
    is rejected with 422 instead of being echoed back.
    """

    message: str = Field(..., max_length=MAX_MESSAGE_LENGTH)
    language: Language = "auto"


class ChatResponse(BaseModel):
    reply: str
    language: str
    status: str


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= character <= "\u097f" for character in text)


def resolve_language(requested: Language, message: str) -> str:
    """Resolve ``language="auto"`` into the language used for the reply.

    This is a placeholder heuristic, not real language detection:
    Devanagari input maps to the project's primary language (Marathi),
    anything else to English. Hindi and Marathi share the script, so Hindi
    input currently receives the Marathi placeholder reply. Real detection
    is a future feature and is not implemented yet.
    """
    if requested != "auto":
        return requested

    if _has_devanagari(message):
        return DEFAULT_LANGUAGE

    return "en"


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application.

    Settings are resolved once here and stored on ``app.state.settings`` so
    handlers never read the environment directly. Passing ``settings``
    explicitly is what tests use; production reads the environment.
    """
    application = FastAPI(
        title=APP_NAME,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
    )
    application.state.settings = settings if settings is not None else load_settings()

    @application.get("/")
    def home() -> dict[str, str]:
        return {
            "project": APP_NAME,
            "version": APP_VERSION,
            "status": "running",
        }

    @application.get("/health")
    def health() -> dict[str, str | bool]:
        """Liveness plus a truthful readiness summary.

        The API key is never included here (or anywhere else in a response).
        """
        config = application.state.settings
        return {
            "status": "healthy",
            "version": APP_VERSION,
            "brain": "not_connected",
            "ai_provider": config.ai_provider,
            "memory_enabled": config.memory_enabled,
            "voice_enabled": config.voice_enabled,
        }

    @application.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        message = request.message.strip()

        if not message:
            language = (
                DEFAULT_LANGUAGE
                if request.language == "auto"
                else request.language
            )
            return ChatResponse(
                reply=EMPTY_MESSAGE_REPLIES[language],
                language=language,
                status="empty_message",
            )

        language = resolve_language(request.language, message)
        return ChatResponse(
            reply=PLACEHOLDER_REPLIES[language],
            language=language,
            status="brain_not_connected",
        )

    return application


app = create_app()
