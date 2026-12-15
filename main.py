"""Tazvera AI Companion — FastAPI application.

Status: v0.1.0 skeleton. The AI Brain is NOT connected yet. ``/chat``
returns a fixed placeholder reply and reports ``status="brain_not_connected"``.
No memory, no voice and no task execution is implemented.
"""

from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from brain import BrainError, BrainProvider, build_provider
from config import Settings, load_settings
from ratelimit import FixedWindowRateLimiter

APP_NAME = "Tazvera AI Companion"
APP_DESCRIPTION = "Privacy-first multilingual AI companion"
APP_VERSION = "0.1.0"

# Reject oversized requests (docs/SECURITY-ARCHITECTURE.md, section 7).
MAX_MESSAGE_LENGTH = 2000

# Only the expensive endpoint is rate limited; /health stays reachable so
# monitoring never gets a 429.
RATE_LIMITED_PATH = "/chat"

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


def create_app(
    settings: Settings | None = None,
    provider: BrainProvider | None = None,
) -> FastAPI:
    """Build the FastAPI application.

    Settings are resolved once here and stored on ``app.state.settings`` so
    handlers never read the environment directly. Passing ``settings``
    explicitly is what tests use; production reads the environment. Passing
    ``provider`` replaces the configured AI Brain, which is how a fake
    provider is used in tests.
    """
    application = FastAPI(
        title=APP_NAME,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
    )
    application.state.settings = settings if settings is not None else load_settings()
    config = application.state.settings

    brain = provider if provider is not None else build_provider(config)
    application.state.brain = brain

    limiter = FixedWindowRateLimiter(
        limit=config.rate_limit_requests,
        window_seconds=config.rate_limit_window_seconds,
    )
    application.state.rate_limiter = limiter
    max_request_bytes = config.max_request_bytes

    @application.middleware("http")
    async def guard_request(request: Request, call_next):
        """Cap request size, then rate limit the chat endpoint.

        The body cap is checked from Content-Length before the body is read,
        so an oversized payload is never parsed. The limiter key is the
        client address only; it is used as a counter key and never logged.
        """
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                declared_bytes = int(content_length)
            except ValueError:
                return JSONResponse(
                    {"detail": "Invalid Content-Length header"},
                    status_code=400,
                )

            if declared_bytes > max_request_bytes:
                return JSONResponse(
                    {"detail": "Request body too large"},
                    status_code=413,
                )

        if request.url.path == RATE_LIMITED_PATH:
            client_key = request.client.host if request.client else "unknown"
            allowed, retry_after = limiter.check(client_key)

            if not allowed:
                return JSONResponse(
                    {"detail": "Too many requests"},
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                )

        return await call_next(request)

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
            "brain": "connected" if brain.name != "none" else "not_connected",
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

        try:
            brain_reply = brain.generate(message, language)
        except BrainError:
            # Provider details stay in logs, never in the response.
            raise HTTPException(
                status_code=503,
                detail="AI provider unavailable",
            ) from None

        if brain_reply is None:
            return ChatResponse(
                reply=PLACEHOLDER_REPLIES[language],
                language=language,
                status="brain_not_connected",
            )

        return ChatResponse(
            reply=brain_reply,
            language=language,
            status="ok",
        )

    return application


app = create_app()
