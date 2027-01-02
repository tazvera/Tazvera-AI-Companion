"""Tazvera AI Companion — FastAPI application.

Status: v0.1.0.

Implemented and tested: settings, path-aware request limits and rate limiting,
encrypted consent-gated memory, the permission gate, sensitive-intent routing,
the provider seam with a ``none`` default and a ``local`` Ollama provider that
can only reach loopback, a read-only chain status endpoint, the dataset
pipeline, language detection through the universal language engine, consent-
gated local voice (STT/TTS) and non-identifying local vision (presence only).

Not implemented: local vector search, any trained Tazvera model, real face
recognition or attention measurement, and a real action handler behind the
permission gate. The ``local`` provider has only been exercised against a
mocked runtime in this repository, so a real Ollama answer is unverified here.
Haar-cascade vision reports face presence only; attention and posture are
``unknown`` until a real pose/gaze model is added.
"""

import base64
import re
from pathlib import Path
import shutil
import os
from datetime import datetime, timezone
import binascii
import wave
import secrets
from dataclasses import asdict
from uuid import uuid4
from pathlib import Path as FilePath
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import (
    PlainTextResponse,
    FileResponse,
    HTMLResponse,
    JSONResponse,
    RedirectResponse,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from avatar import map_movement_to_avatar_state
from capabilities import describe as describe_capabilities
from desktop_ui import DESKTOP_PAGE
from chat_ui import CHAT_PAGE
import safety
from auth import COOKIE_NAME, AuthError, SessionSigner, verify_password
from context_budget import TurnCache, fit_context
from conversation import ConversationStore
from redact import redact_pii, redact_secrets, SECRET_PATTERNS
from persona import DEFAULT_PERSONA, PERSONAS, PersonaError, build_persona_directive, resolve_persona
from device_actions import ALLOWED_ACTIONS, ActionRefused, run_action
from device_bridge import DEVICE_ACTION_TYPE, DeviceBridgeError, DeviceQueue
from lip_sync import visemes_from_wav
from chain_intelligence import ChainNodeUnavailableError, TazveraChainMonitor
from language_engine.detector import detect_universal_language
from language_engine.brain_bridge import build_brain_language_context
from language_engine.models import LanguageDetectionResult
from local_vision import (
    CameraConsentError,
    LocalVisionAnalyzer,
    VisionRuntimeUnavailableError,
)
from machine import read_machine, suggested_env, warnings_for
from ecosystem import TOPICS, EcosystemFactError, coverage, topic_of, validate
from ecosystem_seed import seed as seed_ecosystem_facts
from ecosystem_eval import load_questions, run as run_ecosystem_eval
from training.evaluate_local import DatasetError, dataset_inventory
from training.export import export_thread_records
from selfcheck import build_selfcheck
import model_pick
from model_pick import choose as choose_model
import care
import checks_log
import route_map
from contradictions import find as find_contradictions
from fact_freshness import summary as freshness_summary
from mixed_script import correction_line as mixed_correction, is_mixed
from memory_worth import note as memory_note, worth_remembering
from preserve import invented_numbers
from checkin import asks_for_a_checkin, line_for as checkin_line, note as checkin_note
from wallet_context import asks_about_balance, context_line
from wallet_page import WALLET_PAGE
from chain_page import render as render_chain_page
from wallet_read import WalletReadUnavailable, read_balance
from vision_scene import SceneCache, scene_status
from vision_describe import (
    OllamaVisionDescriber,
    answer_about_frame,
    SceneDescriptionError,
    VisionModelUnavailableError,
)
from vision_cues import (
    CameraConsentError as MovementConsentError,
    LocalVisionEngine,
    VisionUnavailableError,
)
from local_voice import (
    AudioInputValidationError,
    LocalVoiceEngine,
    VoiceConsentError,
    VoiceEngineUnavailableError,
)
from brain import (
    APPROVAL_NOTICES,
    MEMORY_CONTEXT_LIMIT,
    SENSITIVE_ACTION_DESCRIPTIONS,
    SENSITIVE_ACTION_TYPE,
    BrainError,
    BrainProvider,
    build_memory_context,
    build_provider,
    detect_sensitive_intent,
    generate_with_attempts,
)
from config import Settings, load_settings
from knowledge_base import KnowledgeBase, KnowledgeError
from long_term_memory import EncryptedEventStore, EventConsentError, EventEntry, EventKeyError
from memory_retrieval import MemoryRetriever
import crypto_basics
import direct_facts
import hinglish
import wallet_help
from khata import Khata
from asking import only_asking
from reply_retry import issue_still_present, marker_for, next_correction
from reasoning import ReasoningEngine
from reasoning_chain import Reasoner as GroundedReasoner, decompose as decompose_question
from semantic_memory import (
    build_memory_retriever,
    try_build_local_embedding_provider,
)
from memory import (
    DEFAULT_CATEGORY,
    EncryptedMemoryStore,
    MemoryEntry,
    MemoryKeyError,
    MemoryLimitError,
    PrivacyConsentError,
)
from permissions import (
    ActionRequest,
    PermissionDeniedError,
    PermissionGate,
    UnknownActionError,
)
from ratelimit import FixedWindowRateLimiter

APP_NAME = "Tazvera AI Companion"
APP_DESCRIPTION = "Privacy-first multilingual AI companion"
APP_VERSION = "0.1.0"

# Reject oversized requests (docs/SECURITY-ARCHITECTURE.md, section 7).
MEMORY_RETRIEVER = MemoryRetriever()
REASONING_ENGINE = ReasoningEngine()
MAX_REPLY_CHARS = 8000
MAX_MESSAGE_LENGTH = 2000

# Expensive routes are rate limited; / and /health stay reachable so
# monitoring never gets a 429.
# A tail that could still become a secret: a hex key, a PEM block, or a token
# prefix that is only half written when the chunk arrives.
# Buffer incomplete credential prefixes until they can be fully redacted.
_PARTIAL_SECRET = re.compile(
    r"(?:0[xX][0-9a-fA-F]{0,64}"
    r"|-----BEGIN[^\n]*"
    r"|AIza[0-9A-Za-z_-]*"
    r"|sk-[0-9A-Za-z_-]*"
    r"|gh[pousr]_[0-9A-Za-z]*"
    r"|github_pat_[0-9A-Za-z_]*"
    r"|xox[baprs]-[0-9A-Za-z-]*"
    r"|AKIA[0-9A-Z]*"
    r"|glpat-[0-9A-Za-z_-]*"
    r"|npm_[0-9A-Za-z]*"
    r"|eyJ[0-9A-Za-z_.-]*"
    r"|Bearer\s+[0-9A-Za-z._-]*)$"
)

RATE_LIMITED_PATHS = frozenset(
    {
        "/chat",
        "/chat/stream",
        "/voice/transcribe",
        "/voice/speak",
        "/vision/analyze",
        "/vision/sequence",
        "/vision/movement",
        "/avatar/state",
    }
)

ECOSYSTEM_NOTICES = {
    "mr": "\n\nटीप: या विषयाबद्दल माझ्याकडे स्रोतासह अधिकृत नोंद नाही.",
    "hi": "\n\nटिप्पणी: इस विषय पर मेरे पास स्रोत के साथ आधिकारिक जानकारी नहीं है।",
    "en": "\n\nNote: I have no documented answer on this topic yet.",
}

Language = Literal["auto", "hi", "mr", "en"]
# Always in the prompt, never dropped to make room: the rules that keep an answer
# honest do not depend on how much context is left.
SAFETY_LINE = (
    "[Rules] Never claim an action you did not take. Never invent a number, a "
    "name or a source. If you do not know, say so. You cannot send money."
)

SUPPORTED_REPLY_LANGUAGES = ("mr", "hi", "en")
DEFAULT_LANGUAGE = "mr"

# Devanagari is shared by Marathi and Hindi, so script alone cannot tell them
# apart. These markers come from the v0.2.0 archive; "ळ" exists only in
# Marathi, and the rest are common function words of each language.
MARATHI_MARKERS = (
    "ळ", "आहे", "नाही", "काय", "मला", "तुम्ह", "मराठी", "आणि",
    "होय", "कसे", "माझ", "तुझ", "आम्ह", "करतो", "हवी", "हवे",
    "पण", "कुठे", "केव्हा", "पाहिजे", "नको", "कसं",
)
HINDI_MARKERS = (
    "है", "हैं", "नहीं", "क्या", "मुझ", "आपक", "और", "हाँ",
    "करना", "था", "थी", "बहुत", "अच्छ", "चाहिए", "करो", "मेरा",
    "मैं", "हूँ", "हूं", "रहता", "रहती", "कहाँ", "क्यों",
    "कब", "मत", "शुक्रिया", "लेकिन", "हुआ", "करते",
)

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
    is rejected with 422 instead of being echoed back. ``remember`` is the
    per-message consent to store this turn in encrypted memory.
    """

    message: str = Field(..., max_length=MAX_MESSAGE_LENGTH)
    language: Language = "auto"
    remember: bool = False
    # Asked once, on the first memory. true grants it, false refuses it,
    # empty means the question has not been answered yet.
    consent: bool | None = None
    # Ask for the exact text that was put in front of the model.
    explain: bool = False
    persona: str = DEFAULT_PERSONA
    # Optional: send the same id on follow-up messages to keep the thread.
    session_id: str = Field(default="", max_length=64)

    @field_validator("persona")
    @classmethod
    def _known_persona(cls, value: str) -> str:
        try:
            return resolve_persona(value).key
        except PersonaError as error:
            raise ValueError(str(error)) from None


class ChatResponse(BaseModel):
    reply: str
    language: str
    status: str
    requires_approval: bool = False
    pending_action: ActionRequest | None = None
    memory_used_count: int = 0
    # Which memories went into this answer. Ids and categories only: the words are
    # already on the person's own machine, and a response is a bad place to copy
    # them again.
    memory_used: list[dict] = Field(default_factory=list)
    memory_saved: bool = False
    # Said plainly: what was kept, or why nothing was.
    memory_note: str | None = None
    persona: str = DEFAULT_PERSONA
    # True when the reply came back in another language and the one retry did
    # not fix it. The answer is still returned; it is just labelled.
    language_mismatch: bool = False
    # Problems the self-check found in the answer. It is still returned.
    self_check_issues: list[str] = Field(default_factory=list)
    # The facts this answer leaned on, each one openable. Empty when the answer
    # used none, which is itself worth knowing.
    sources: list[dict] = Field(default_factory=list)
    # Whether this reply drew on retrieved knowledge (SOURCE / UNSOURCED / GUESS).
    grounding: dict | None = None
    # True when no model answered and this is the standing text. The bubble says
    # so, so a placeholder is never read as an answer.
    placeholder: bool = False
    # Phase 5: surface Universal Language Engine metadata honestly.
    # Only mr / hi / en are used for actual reply text today; other detected
    # languages are reported but mapped to a supported reply language.
    language_confidence: float = 0.0
    requires_language_confirmation: bool = False
    is_code_mixed: bool = False
    confirmation_prompt: str | None = None
    detected_primary_language: str | None = None
    # Said plainly when the answer cannot be in the language asked for.
    notice: str | None = None
    # The steps the model was given. Visible, so nobody has to guess.
    reasoning_steps: list[str] = Field(default_factory=list)
    # Present only when the caller asked: the context exactly as sent.
    context_sent: str | None = None


class MemoryEditRequest(BaseModel):
    """A correction to one stored memory. The id and the date are kept."""

    content: str = Field(min_length=1, max_length=2000)


class MemoryCreateRequest(BaseModel):
    content: str = Field(..., max_length=2000)
    category: str = Field(default=DEFAULT_CATEGORY, max_length=50)
    language: Language = DEFAULT_LANGUAGE
    user_consent: bool = False

    @field_validator("category")
    @classmethod
    def _category_is_not_reserved(cls, value: str) -> str:
        clean = value.strip()
        if not clean or clean.casefold() == "consent":
            raise ValueError("category must be non-empty; 'consent' is reserved.")
        return clean


class EventCreateRequest(BaseModel):
    summary: str = Field(..., min_length=1, max_length=500)
    detail: str = Field(default="", max_length=4000)
    language: Language = DEFAULT_LANGUAGE
    occurred_at: str | None = Field(default=None, max_length=40)
    user_consent: bool = False


class VoiceTranscribeRequest(BaseModel):
    audio_base64: str = Field(..., max_length=8_000_000)
    language: Language = "auto"
    microphone_consent: bool = False


class VoiceSpeakRequest(BaseModel):
    text: str = Field(..., max_length=2000)
    language: Language = DEFAULT_LANGUAGE
    # Ask for the mouth shapes in the same answer, so a caller does not have to
    # send the audio straight back to /avatar/visemes.
    with_visemes: bool = False


class VisionFrameRequest(BaseModel):
    frame_base64: str = Field(..., max_length=6_000_000)
    camera_consent: bool = False
    question: str = Field(default="", max_length=500)
    language: "Language" = DEFAULT_LANGUAGE
    # Answer from the last description instead of uploading the frame again.
    use_last_scene: bool = False


PERSONA_CHOICES = ("auto", "alpha", "beta", "gamma", "delta")

EYE_STATES = (
    "open_steady", "blink_or_closed", "gaze_left", "gaze_right",
    "gaze_up", "gaze_down", "unknown",
)
LIP_STATES = ("still", "speaking_or_moving", "open", "unknown")
BROW_STATES = ("neutral", "raised", "furrowed", "unknown")
HEAD_STATES = (
    "centered", "turned_left", "turned_right", "tilted_up", "tilted_down",
    "moving", "unknown",
)


def _finite_in_range(value: Any, low: float, high: float, name: str) -> float:
    """Accept a real number in range; refuse bools, strings, NaN and infinity."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")

    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"{name} must be finite.")

    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}.")

    return float(value)


class MovementCuePayload(BaseModel):
    """One cue from /vision/movement, checked before it reaches the mapping."""

    state: str
    confidence: float = 0.0

    @field_validator("confidence", mode="before")
    @classmethod
    def _check_confidence(cls, value: Any) -> float:
        return _finite_in_range(value, 0.0, 1.0, "confidence")


class EyeCue(MovementCuePayload):
    state: Literal[
        "open_steady", "blink_or_closed", "gaze_left", "gaze_right",
        "gaze_up", "gaze_down", "unknown",
    ]


class LipCue(MovementCuePayload):
    state: Literal["still", "speaking_or_moving", "open", "unknown"]


class BrowCue(MovementCuePayload):
    state: Literal["neutral", "raised", "furrowed", "unknown"]


class HeadCue(MovementCuePayload):
    state: Literal[
        "centered", "turned_left", "turned_right", "tilted_up", "tilted_down",
        "moving", "unknown",
    ]


class AvatarMovementPayload(BaseModel):
    """The movement payload, fully validated.

    Unknown keys are ignored so a newer cue does not break an older caller,
    but every field that is present must be well formed.
    """

    eye_movement: EyeCue | None = None
    lip_movement: LipCue | None = None
    eyebrow_movement: BrowCue | None = None
    head_movement: HeadCue | None = None
    iris_horizontal_offset: float | None = None
    iris_vertical_offset: float | None = None

    @field_validator("iris_horizontal_offset", "iris_vertical_offset", mode="before")
    @classmethod
    def _check_offset(cls, value: Any, info) -> float:
        # An explicit null is a value that is not a number, so it is refused;
        # leaving the field out is how a caller says "not measured".
        return _finite_in_range(value, -1.0, 1.0, info.field_name)


class EcosystemFactRequest(BaseModel):
    """One chain or wallet fact, with where it came from."""

    topic: str = Field(..., max_length=40)
    title: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1, max_length=4000)
    source: str = Field(..., min_length=1, max_length=300)


class EcosystemImportRequest(BaseModel):
    """A batch of chain or wallet facts."""

    facts: list[EcosystemFactRequest] = Field(..., min_length=1, max_length=200)


class LoginRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=200)


class KnowledgeRequest(BaseModel):
    """A fact the user typed, with where it came from."""

    title: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1, max_length=4000)
    source: str = Field(default="", max_length=300)
    language: Language = DEFAULT_LANGUAGE


class EventRequest(BaseModel):
    """One thing that happened, kept because the user asked for it."""

    summary: str = Field(..., min_length=1, max_length=300)
    detail: str = Field(default="", max_length=4000)
    language: Language = DEFAULT_LANGUAGE
    occurred_at: str = Field(default="", max_length=40)
    user_consent: bool = False


class VisemeRequest(BaseModel):
    """A short WAV clip, base64 encoded, to turn into mouth shapes."""

    audio_base64: str = Field(..., max_length=8_000_000)
    frames_per_second: int = Field(default=25, ge=5, le=60)


class AvatarStateRequest(BaseModel):
    """Either a movement payload from /vision/movement, or a frame to analyse."""

    movement: AvatarMovementPayload | None = None
    frame_base64: str | None = Field(default=None, max_length=6_000_000)
    camera_consent: bool = False
    persona: Literal["auto", "alpha", "beta", "gamma", "delta"] = "auto"


class VisionSequenceRequest(BaseModel):
    frames_base64: list[str] = Field(..., max_length=30)
    camera_consent: bool = False


class ActionCreateRequest(BaseModel):
    action_type: str = Field(..., max_length=100)
    description: str = Field(..., max_length=500)
    payload: dict[str, Any] = Field(default_factory=dict)


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= character <= "\u097f" for character in text)


# Languages the companion can actually produce reply text for today.
REPLY_SUPPORTED_LANGUAGES = frozenset({"en", "hi", "mr"})


def _map_to_reply_language(detected: str) -> str:
    """Map any detected language to one we can actually reply in."""
    if detected in REPLY_SUPPORTED_LANGUAGES:
        return detected
    return "en"


def resolve_language_full(
    requested: Language, message: str
) -> tuple[str, LanguageDetectionResult | None]:
    """Resolve language for the reply and return full detection metadata.

    - Explicit ``language`` from the client always wins (no confirmation).
    - For ``auto``, the Universal Language Engine is used.
    - Reply text is only generated in mr / hi / en; other detected languages
      are reported honestly via metadata but mapped to a supported reply
      language (default English).
    """
    if requested != "auto":
        # Synthetic high-confidence result for explicit user choice.
        synthetic = LanguageDetectionResult(
            primary_language=requested,
            confidence=1.0,
            raw_score=1.0,
            mode=__import__(
                "language_engine.models", fromlist=["DetectionMode"]
            ).DetectionMode.EXPLICIT_USER,
            requires_user_confirmation=False,
            confirmation_prompt=None,
            secondary_languages=[],
            is_code_mixed=False,
            is_calibrated=True,
        )
        return requested, synthetic

    detection = detect_universal_language(message)
    reply_lang = _map_to_reply_language(detection.primary_language)

    # Extra safety for Devanagari ambiguity when engine is unsure.
    if (
        reply_lang not in {"hi", "mr"}
        and _has_devanagari(message)
        and not detection.requires_user_confirmation
    ):
        marathi_score = sum(marker in message for marker in MARATHI_MARKERS)
        hindi_score = sum(marker in message for marker in HINDI_MARKERS)
        if marathi_score or hindi_score:
            reply_lang = "hi" if hindi_score > marathi_score else DEFAULT_LANGUAGE

    return reply_lang, detection


def resolve_language(requested: Language, message: str) -> str:
    """Backward-compatible wrapper used by older tests."""
    language, _ = resolve_language_full(requested, message)
    return language


def create_app(
    settings: Settings | None = None,
    provider: BrainProvider | None = None,
    memory: EncryptedMemoryStore | None = None,
    permissions: PermissionGate | None = None,
    voice: LocalVoiceEngine | None = None,
    vision: LocalVisionAnalyzer | None = None,
    movement: LocalVisionEngine | None = None,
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

    khata = Khata()
    brain = provider if provider is not None else build_provider(config)
    application.state.brain = brain

    memory_store = memory
    if memory_store is None and config.memory_enabled:
        memory_store = EncryptedMemoryStore(
            db_path=config.memory_db_path,
            encryption_key=config.memory_encryption_key,
        )
    application.state.memory = memory_store

    event_store = None
    if config.memory_enabled:
        event_store = EncryptedEventStore(
            db_path=config.memory_db_path.replace(".db", "_events.db"),
            encryption_key=config.memory_encryption_key,
        )
    application.state.events = event_store

    knowledge_base = KnowledgeBase(path=config.knowledge_path)
    # The chain facts ship with the project; a fresh install should know them.
    # ECOSYSTEM_SEED=false keeps a store exactly as the caller left it.
    if config.ecosystem_seed:
        seed_ecosystem_facts(
            knowledge_base,
            Path(__file__).resolve().parent / "training" / "ecosystem_facts.jsonl",
        )
    application.state.knowledge = knowledge_base

    embedding_provider = None
    if config.memory_semantic_enabled:
        embedding_provider = try_build_local_embedding_provider(
            config.memory_embedding_model_path
        )
    application.state.memory_retriever = build_memory_retriever(
        semantic_enabled=config.memory_semantic_enabled,
        embedding_provider=embedding_provider,
        lexical=MEMORY_RETRIEVER,
        threshold=config.memory_semantic_threshold,
        mode=config.memory_semantic_mode,
    )

    voice_engine = voice or LocalVoiceEngine(
        max_audio_bytes=config.voice_max_bytes,
        max_duration_seconds=float(config.voice_max_seconds),
    )
    application.state.voice = voice_engine

    scene_cache = SceneCache()
    application.state.scene_cache = scene_cache

    vision_analyzer = vision or LocalVisionAnalyzer(
        max_frame_bytes=config.vision_max_bytes
    )
    application.state.vision = vision_analyzer

    movement_engine = movement or LocalVisionEngine(
        max_frame_bytes=config.vision_max_bytes,
        max_sequence_frames=config.vision_max_sequence_frames,
    )
    application.state.movement = movement_engine

    chain_monitor = TazveraChainMonitor(rpc_url=config.chain_rpc_url)
    application.state.chain_monitor = chain_monitor

    permission_gate = permissions if permissions is not None else PermissionGate()
    application.state.permissions = permission_gate

    signer = None
    if config.auth_required:
        try:
            signer = SessionSigner(config.auth_session_secret)
        except AuthError:
            signer = None
        if signer is None or not config.auth_password_hash:
            raise RuntimeError(
                "AUTH_REQUIRED is on, so AUTH_PASSWORD_HASH and a "
                "AUTH_SESSION_SECRET of at least 16 characters are required."
            )
    application.state.signer = signer

    def require_session(request: Request) -> None:
        """When auth is on, a signed cookie is required; otherwise nothing changes."""
        if signer is None:
            return

        cookie = request.cookies.get(COOKIE_NAME, "")
        if signer.check(cookie) is None:
            raise HTTPException(status_code=401, detail="Log in first.")

    conversations = ConversationStore()
    application.state.conversations = conversations

    device_queue = DeviceQueue()
    application.state.devices = device_queue

    def queue_device_command(payload: Any) -> dict[str, Any]:
        """Only reachable after the gate approves: this is the action handler.

        The gate hands over the action payload, so the queue mints its own
        command id — a device polls the queue, it never needs the action id.
        """
        body = payload if isinstance(payload, dict) else {}
        name = str(body.get("name", "")).strip()
        if name not in ALLOWED_ACTIONS:
            # A name the model invented is not a command; it is a word.
            raise ActionRefused(f"{name or 'that'} is not one of the fixed actions.")

        command = device_queue.enqueue(
            command_id=uuid4().hex,
            name=name,
            payload=body,
        )
        return {"queued": command.command_id}

    permission_gate.register_handler(DEVICE_ACTION_TYPE, queue_device_command)

    client_api_key = config.client_api_key

    def require_client_key(
        x_tazvera_key: str | None = Header(default=None),
    ) -> None:
        """Enforce the shared client key, but only when one is configured.

        An empty CLIENT_API_KEY means the check is off, which is right for a
        local development run and wrong for a public deployment.
        """
        if not client_api_key:
            return

        if x_tazvera_key is None or not secrets.compare_digest(
            x_tazvera_key, client_api_key
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing X-Tazvera-Key header.",
            )

    def require_memory() -> EncryptedMemoryStore:
        if memory_store is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Memory is disabled. Set MEMORY_ENABLED=true and "
                    "MEMORY_ENCRYPTION_KEY to enable it."
                ),
            )
        return memory_store

    def purge_memory_entries(entries: list[MemoryEntry]) -> None:
        """Remove deleted/corrected memory text from every live chat thread."""
        for entry in entries:
            conversations.purge_text(entry.content)

    limiter = FixedWindowRateLimiter(
        limit=config.rate_limit_requests,
        window_seconds=config.rate_limit_window_seconds,
    )
    application.state.rate_limiter = limiter
    max_request_bytes = config.max_request_bytes
    # Voice/Vision payloads are base64-encoded audio/images. Allow the
    # configured per-feature limits for those routes only. Everything else
    # (including /chat) keeps the smaller default so ordinary JSON cannot
    # force large memory allocation.
    path_request_limits: dict[str, int] = {
        "/voice/transcribe": config.voice_max_bytes,
        "/voice/speak": config.max_request_bytes,  # text only
        "/vision/analyze": config.vision_max_bytes,
        # Sequence may carry several frames; allow a modest multiple but
        # still bound total payload so memory cannot grow unbounded.
        "/vision/sequence": min(config.vision_max_bytes * 4, 16 * 1024 * 1024),
        "/vision/movement": config.vision_max_bytes,
        "/avatar/state": config.vision_max_bytes,
    }

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, error: RequestValidationError):
        """Report a validation failure without echoing the rejected input.

        FastAPI's default body repeats the offending value. That is both a
        privacy leak and a crash: a NaN or Infinity in the input cannot be
        serialised back to JSON, so the handler itself would fail with a 500.
        """
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {
                        "type": item.get("type"),
                        "loc": list(item.get("loc", ())),
                        "msg": item.get("msg"),
                    }
                    for item in error.errors()
                ]
            },
        )

    @application.middleware("http")
    async def guard_request(request: Request, call_next):
        """Cap request size (path-aware), then rate limit the chat endpoint.

        The body cap is checked from Content-Length before the body is read,
        so an oversized payload is never parsed. When Content-Length is
        absent (chunked transfer), the route handlers still enforce their
        own decoded-payload limits after base64 decode. The limiter key is
        the client address only; it is used as a counter key and never logged.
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

            route_limit = path_request_limits.get(
                request.url.path, max_request_bytes
            )
            if declared_bytes > route_limit:
                return JSONResponse(
                    {"detail": "Request body too large"},
                    status_code=413,
                )

        if request.url.path in RATE_LIMITED_PATHS:
            client_key = request.client.host if request.client else "unknown"
            allowed, retry_after = limiter.check(client_key)

            if not allowed:
                return JSONResponse(
                    {"detail": "Too many requests"},
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                )

        return await call_next(request)

    @application.post("/login")
    def login(request: "LoginRequest", response: Response) -> dict[str, Any]:
        """One password, one cookie. Nothing is stored server-side."""
        if signer is None:
            return {"auth": "off"}

        if not verify_password(request.password, config.auth_password_hash):
            raise HTTPException(status_code=401, detail="Wrong password.")

        response.set_cookie(
            COOKIE_NAME,
            signer.issue(),
            httponly=True,
            samesite="lax",
            max_age=12 * 60 * 60,
        )
        return {"auth": "ok"}

    @application.post("/logout")
    def logout(response: Response) -> dict[str, Any]:
        response.delete_cookie(COOKIE_NAME)
        return {"auth": "logged_out"}

    @application.get("/session")
    def session_state(request: Request) -> dict[str, Any]:
        if signer is None:
            return {"auth": "off", "logged_in": True}
        return {
            "auth": "on",
            "logged_in": signer.check(request.cookies.get(COOKIE_NAME, "")) is not None,
        }

    @application.post(
        "/ecosystem/facts",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def ecosystem_add_fact(request: "EcosystemFactRequest") -> dict[str, Any]:
        """Store one chain or wallet fact, with the source it came from.

        No source, no storage: an unsourced chain fact is the kind of thing a
        small model will happily invent and nobody can check.
        """
        try:
            fact = validate(request.model_dump())
        except EcosystemFactError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        entry = knowledge_base.add(
            title=f"{fact.topic}: {fact.title}",
            body=fact.body,
            source=fact.source,
        )
        return asdict(entry)

    @application.post(
        "/ecosystem/import",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def ecosystem_import(request: "EcosystemImportRequest") -> dict[str, Any]:
        """Store several facts at once, and say which ones were refused.

        Pasting a page of chain documentation one field at a time is how a good
        idea gets abandoned, so the whole batch is validated together: the ones
        that carry a source are stored, the ones that do not are listed back.
        """
        stored = []
        refused = []

        for index, item in enumerate(request.facts):
            try:
                fact = validate(item.model_dump())
            except EcosystemFactError as error:
                refused.append({"index": index, "title": item.title, "reason": str(error)})
                continue

            entry = knowledge_base.add(
                title=f"{fact.topic}: {fact.title}",
                body=fact.body,
                source=fact.source,
            )
            stored.append(entry.id)

        return {
            "stored": len(stored),
            "refused": len(refused),
            "ids": stored,
            "problems": refused,
        }

    @application.get(
        "/ecosystem/coverage",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def ecosystem_coverage() -> dict[str, Any]:
        """Which topics are documented, so a missing answer is not a surprise."""

        class Row:
            def __init__(self, topic: str) -> None:
                self.topic = topic

        rows = []
        for entry in knowledge_base.all():
            prefix = entry.title.split(":", 1)[0].strip()
            if prefix in TOPICS:
                row = Row(prefix)
                rows.append(row)

        return coverage(rows)

    @application.get(
        "/ecosystem/eval",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def ecosystem_eval(set_name: str = Query("all", alias="set")) -> dict[str, Any]:
        """How many of the shipped questions the stored facts can answer.

        `set_name` is chain, wallet, or all — the same measurement for both, so
        one call answers "does it know our chain and our wallet".
        """
        root = Path(__file__).resolve().parent / "training"
        wanted = {
            "chain": ["ecosystem_questions.jsonl"],
            "wallet": ["wallet_questions.jsonl"],
            "all": ["ecosystem_questions.jsonl", "wallet_questions.jsonl"],
        }.get(set_name)

        if wanted is None:
            raise HTTPException(
                status_code=422, detail="set must be one of: chain, wallet, all."
            )

        questions = []
        for name in wanted:
            questions.extend(load_questions(root / name))

        report = run_ecosystem_eval(questions, knowledge_base.search)
        return report.to_dict()


    @application.get(
        "/model/eval",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def model_eval() -> dict[str, Any]:
        """Coverage of the local model eval dataset — no model run, no download.

        Live scoring stays on the CLI so a web client cannot start Ollama by
        opening a URL. This endpoint only validates and summarises the cases.
        """
        try:
            return dataset_inventory()
        except DatasetError as error:
            raise HTTPException(status_code=500, detail=str(error)) from None



    @application.get(
        "/training/from-session",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def training_from_session(
        session_id: str = Query(..., min_length=1),
        language: str = Query("mr"),
    ) -> dict[str, Any]:
        """Turn one local chat thread into scrubbed training records.

        Does not train a model and does not write a file. The person can copy
        the records and run ``python -m training.export`` offline. Secrets and
        contact details are stripped before anything is returned.
        """
        if language not in ("mr", "hi", "en"):
            raise HTTPException(
                status_code=422,
                detail="language must be one of: mr, hi, en.",
            )
        thread = conversations.recent(session_id)
        records = export_thread_records(thread, language=language, source="session")
        payload = []
        for record in records:
            payload.append(
                {
                    "record_id": record.record_id,
                    "language": record.language,
                    "category": record.category,
                    "instruction": record.instruction,
                    "response": record.response,
                    "source": record.source,
                }
            )
        return {
            "session_id": session_id,
            "mode": "records_only",
            "count": len(payload),
            "records": payload,
            "note": (
                "Scrubbed for local training use. Nothing was written to disk. "
                "This does not train or download a model."
            ),
        }


    @application.get(
        "/wallet/balance",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def wallet_balance() -> dict[str, Any]:
        """Read-only: a balance and nothing else. No key, no send, no signing."""
        try:
            snapshot = read_balance(
                config.wallet_read_url, config.wallet_address, config.wallet_net
            )
        except WalletReadUnavailable as error:
            raise HTTPException(status_code=503, detail=str(error)) from None

        return snapshot.to_dict()

    @application.get(
        "/machine",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def machine_fit() -> dict[str, Any]:
        """What this machine can hold, and what to leave off if it is small."""
        fit = read_machine()
        payload = fit.to_dict()
        payload["warnings"] = warnings_for(fit, config)
        payload["suggested_env"] = suggested_env(fit)
        return payload

    @application.delete(
        "/selfcheck/checks",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def clear_self_checks() -> dict[str, Any]:
        """Clear the counters. The person may forget what fired; this does that."""
        before = checks_log.counts()
        checks_log.reset()
        return {"cleared": sum(before.values()), "was": before}

    @application.get(
        "/routes",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def routes() -> dict[str, Any]:
        """Every route this machine serves, and what kind each one is."""
        return route_map.build(application.routes)

    @application.get(
        "/selfcheck",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def selfcheck() -> dict[str, Any]:
        """Everything that works, everything that does not, and the next step."""
        from capabilities import _avatar_state, _module_present
        from local_voice import voice_status

        vision = scene_status(
            config,
            backend_present=_module_present("cv2") or _module_present("mediapipe"),
            cache=scene_cache,
        )

        piper_ready = bool(
            shutil.which(getattr(voice_engine, "piper_binary", "piper"))
        ) and bool(
            getattr(voice_engine, "piper_model_path", "")
            and os.path.exists(getattr(voice_engine, "piper_model_path", ""))
        )
        voice = voice_status(
            config, stt_present=_module_present("faster_whisper"), tts_present=piper_ready
        )

        ecosystem_questions = load_questions(
            Path(__file__).resolve().parent / "training" / "ecosystem_questions.jsonl"
        )
        ecosystem_report = run_ecosystem_eval(
            ecosystem_questions, knowledge_base.search
        ).to_dict()

        wallet_questions = load_questions(
            Path(__file__).resolve().parent / "training" / "wallet_questions.jsonl"
        )
        wallet_report = run_ecosystem_eval(wallet_questions, knowledge_base.search).to_dict()
        coverage_report = {
            "answered": ecosystem_report["answered"] + wallet_report["answered"],
            "total": ecosystem_report["total"] + wallet_report["total"],
        }

        return build_selfcheck(
            machine=read_machine().to_dict(),
            ecosystem=ecosystem_report,
            wallet_ready=bool(config.wallet_read_url and config.wallet_address),
            coverage=coverage_report,
            self_checks=checks_log.counts(),
            model_name=brain.name,
            memory_ready=bool(config.memory_enabled and memory_store is not None),
            vision=vision,
            voice=voice,
            facts=len(knowledge_base.all()),
            events=event_store.count_events() if event_store else 0,
        )

    @application.get("/models")
    def models() -> dict[str, Any]:
        """Which models this machine has, and which one the companion uses.

        A person should be able to see what is installed without opening a shell,
        and should know which of them is answering.
        """
        installed = model_pick.installed_models(config.ai_base_url)
        chosen = model_pick.choose(config.ai_base_url, config.ai_model)
        return {
            "installed": installed,
            "chosen": chosen or None,
            "provider": config.ai_provider,
            "count": len(installed),
            # Nothing is downloaded by looking: an empty list means empty.
            "downloads": False,
        }

    @application.get("/capabilities")
    def capabilities() -> dict[str, Any]:
        """What this machine can actually do, checked rather than assumed."""
        report = describe_capabilities(config, brain.name)
        # The stores are separate from the flags, so their contents are counted
        # rather than guessed from a boolean.
        entries = knowledge_base.all()
        report["knowledge"] = {"entries": len(entries), **knowledge_base.usage()}
        # Which topics have nothing behind them, said in every door that reports
        # capabilities, not only on the chain page.
        topic_report = coverage(entries)
        report["ecosystem"] = {
            "documented": topic_report["documented"],
            "missing": topic_report["missing"],
            "complete": topic_report["complete"],
        }
        if memory_store is not None:
            report["memory"] = {**report.get("memory", {}), **memory_store.usage()}
        report["events"] = {
            "count": event_store.count_events() if event_store else 0
        }
        return report

    @application.delete(
        "/chat/session/{session_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def forget_session(session_id: str) -> dict[str, Any]:
        """Forget a conversation thread. In memory only, so this is the only copy."""
        return {"forgotten": conversations.forget(session_id)}

    @application.post(
        "/events",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def save_event(request: "EventRequest") -> dict[str, Any]:
        """Store one past event. Consent is required, as everywhere else."""
        if event_store is None:
            raise HTTPException(
                status_code=503,
                detail="Memory is disabled. Set MEMORY_ENABLED=true to keep events.",
            )
        try:
            entry = event_store.save_event(
                summary=request.summary,
                detail=request.detail,
                language=request.language,
                occurred_at=request.occurred_at or None,
                user_consent=request.user_consent,
            )
        except EventConsentError as error:
            raise HTTPException(status_code=403, detail=str(error)) from None
        except (ValueError, EventKeyError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        return entry.model_dump()

    @application.get(
        "/events",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def list_events(query: str = "", limit: int = 20) -> dict[str, Any]:
        if not 1 <= limit <= 100:
            raise HTTPException(
                status_code=422, detail="limit must be between 1 and 100."
            )

        """Past events, newest first; a query searches instead of listing."""
        if event_store is None:
            raise HTTPException(status_code=503, detail="Memory is disabled.")

        try:
            events = (
                event_store.search_events(query, limit=limit)
                if query.strip()
                else event_store.list_events(limit=limit)
            )
        except EventKeyError:
            raise HTTPException(
                status_code=500,
                detail="Stored events cannot be decrypted with the configured key.",
            ) from None
        return {"events": [e.model_dump() for e in events], "count": len(events)}

    @application.delete(
        "/events/{event_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def delete_event(event_id: str) -> dict[str, Any]:
        """Forget one event."""
        if event_store is None:
            raise HTTPException(status_code=503, detail="Memory is disabled.")

        return {"deleted": event_store.delete_event(event_id)}

    @application.post(
        "/knowledge",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def add_knowledge(request: "KnowledgeRequest") -> dict[str, Any]:
        """Store a fact with the source it came from."""
        try:
            entry = knowledge_base.add(
                title=request.title,
                body=request.body,
                source=request.source,
                language=request.language,
            )
        except KnowledgeError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        return asdict(entry)

    @application.get(
        "/knowledge",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def list_knowledge(query: str = "", limit: int = 20) -> dict[str, Any]:
        """Everything stored, or the entries that match a query."""
        if not 1 <= limit <= 100:
            raise HTTPException(
                status_code=422, detail="limit must be between 1 and 100."
            )

        entries = (
            knowledge_base.search(query, limit=limit)
            if query.strip()
            else knowledge_base.all()[:limit]
        )
        return {"entries": [asdict(e) for e in entries], "count": len(entries)}

    @application.get(
        "/knowledge/audit",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def knowledge_audit(limit: int = 50) -> dict[str, Any]:
        """What changed, in which fact, and when. No fact text is copied here."""
        if not 1 <= limit <= 200:
            raise HTTPException(status_code=422, detail="limit must be between 1 and 200.")
        lines = knowledge_base.audit(limit=limit)
        return {"count": len(lines), "changes": lines}

    @application.get(
        "/knowledge/item/{entry_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def get_knowledge(entry_id: str) -> dict[str, Any]:
        """One fact, with the sentence it came from and where that sentence came from."""
        entry = next((item for item in knowledge_base.all() if item.id == entry_id), None)
        if entry is None:
            raise HTTPException(status_code=404, detail="No such fact.")

        # The older versions of this fact, oldest first, so the change is readable.
        history = sorted(
            (
                item
                for item in knowledge_base.all()
                if item.id.startswith(f"{entry.id}#v")
            ),
            key=lambda item: item.id,
        )

        return {
            "fact": asdict(entry),
            "sentence": entry.body,
            "where_it_came_from": entry.source,
            "checked_at": entry.checked_at,
            "replaced_by": entry.superseded_by,
            "versions": [
                {
                    "id": item.id,
                    "sentence": item.body,
                    "checked_at": item.checked_at,
                    "source": item.source,
                }
                for item in history
            ],
        }

    @application.post(
        "/knowledge/item/{entry_id}/reject",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def reject_knowledge(entry_id: str, request: dict[str, Any] | None = None) -> dict[str, Any]:
        """Mark a fact wrong. It is kept, and it stops being used to answer."""
        reason = str((request or {}).get("reason", ""))
        contradicted_with = str((request or {}).get("contradicted_with", ""))
        try:
            entry = knowledge_base.reject(entry_id, reason, contradicted_with)
        except KnowledgeError:
            raise HTTPException(status_code=404, detail="No such fact.") from None
        return {"rejected": True, "id": entry.id, "reason": entry.rejected_reason}

    @application.post(
        "/knowledge/item/{entry_id}/restore-version/{version_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def restore_knowledge_version(entry_id: str, version_id: str) -> dict[str, Any]:
        """Bring an older version back as the current one; nothing is discarded."""
        try:
            entry = knowledge_base.restore_version(entry_id, version_id)
        except KnowledgeError:
            raise HTTPException(status_code=404, detail="No such fact or version.") from None
        return {"restored_version": version_id, "current": entry.id, "sentence": entry.body}

    @application.post(
        "/knowledge/item/{entry_id}/restore",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def restore_knowledge(entry_id: str) -> dict[str, Any]:
        """Undo a rejection. A mistake in the other direction is still a mistake."""
        try:
            entry = knowledge_base.restore(entry_id)
        except KnowledgeError:
            raise HTTPException(status_code=404, detail="No such fact.") from None
        return {"restored": True, "id": entry.id, "rejected": entry.rejected}

    @application.delete(
        "/knowledge/{entry_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def delete_knowledge(entry_id: str) -> dict[str, Any]:
        """Forget one entry."""
        return {"deleted": knowledge_base.delete(entry_id)}

    @application.get(
        "/export",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def export_everything(format: str = Query("json")) -> Any:
        """Everything this machine keeps about the user, as one document.

        It is their data: they should be able to take it and leave. Nothing is
        deleted here — this is a copy, not a move.
        """
        memories: list[dict[str, Any]] = []
        if memory_store is not None:
            try:
                memories = [entry.model_dump() for entry in memory_store.list_memories()]
            except MemoryKeyError:
                # A wrong key must not turn the export into a 500.
                memories = []

        try:
            events = (
                [entry.model_dump() for entry in event_store.list_events(limit=100)]
                if event_store is not None
                else []
            )
        except EventKeyError:
            raise HTTPException(
                status_code=500,
                detail="Stored events cannot be decrypted with the configured key.",
            ) from None
        facts = [asdict(entry) for entry in knowledge_base.all()]

        document = {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "memories": memories,
            "events": events,
            "facts": facts,
            "counts": {
                "memories": len(memories),
                "events": len(events),
                "facts": len(facts),
            },
        }

        if format != "text":
            return document

        # The same data as a page anyone can read without a tool.
        lines = [
            "Tazvera AI — your data",
            f"Taken on {document['exported_at']}",
            "",
            f"Memories: {document['counts']['memories']}",
        ]
        for entry in memories:
            when = str(entry.get("created_at", ""))[:10]
            lines.append(f"- [{when}] {entry.get('content', '')}")
            if entry.get("source"):
                lines.append(f"    from: {entry['source']}")
        lines.append("")
        lines.append(f"Events: {document['counts']['events']}")
        for entry in events:
            lines.append(f"- [{str(entry.get('occurred_at', ''))[:10]}] {entry.get('text', '')}")
        lines.append("")
        lines.append(f"Facts: {document['counts']['facts']}")
        for entry in facts:
            lines.append(f"- {entry.get('title', '')}: {entry.get('body', '')} (source: {entry.get('source', '')})")

        return PlainTextResponse("\n".join(lines) + "\n")

    @application.get("/personas")
    def list_personas() -> dict[str, Any]:
        """The personas a caller may ask for. Presentation only, never inferred."""
        return {
            "personas": [
                {"key": item.key, "label": item.label, "tone": item.tone}
                for item in PERSONAS.values()
            ],
            "default": DEFAULT_PERSONA,
        }

    @application.get("/ui", response_class=HTMLResponse, include_in_schema=False)
    def chat_page() -> str:
        """A minimal chat window, so talking to the companion does not need Swagger."""
        return CHAT_PAGE

    static_dir = FilePath(__file__).resolve().parent / "static"
    if static_dir.is_dir():
        application.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

        @application.post(
            "/chat/stream",
            dependencies=[Depends(require_client_key), Depends(require_session)],
        )
        def chat_stream(request: ChatRequest) -> StreamingResponse:
            """Stream only safe, non-sensitive chat; delegate gated actions to /chat."""
            import json as json_module

            message = request.message.strip()
            if not message:
                raise HTTPException(status_code=422, detail="Message cannot be empty.")

            refusal = safety.check(message)
            if refusal is not None:
                raise HTTPException(
                    status_code=403,
                    detail={"category": refusal.category, "message": refusal.message},
                )

            # Sensitive actions must use /chat, which creates the pending approval.
            if detect_sensitive_intent(message) and not only_asking(message):
                raise HTTPException(
                    status_code=409,
                    detail="This request needs the full approval flow. Retry through /chat.",
                )

            def safe_chunks(chunks):
                """Redact secrets even when a token is split between provider chunks.

                Only a tail that could still grow into a secret is held back, so an
                ordinary answer keeps arriving piece by piece.
                """
                pending = ""
                for chunk in chunks:
                    pending += str(chunk or "")
                    match = _PARTIAL_SECRET.search(pending)
                    hold = len(pending) - match.start() if match else 0
                    if not hold and pending and pending[-1] in "0ABsgh":
                        # one character may still turn into the start of a secret
                        hold = 1
                    safe_end = len(pending) - hold
                    if safe_end > 0:
                        yield redact_secrets(pending[:safe_end])
                        pending = pending[safe_end:]
                if pending:
                    yield redact_secrets(pending)

            def events():
                if brain.name == "none":
                    # Use the provider selected by create_app, not only the
                    # optional test-injection argument. Production providers
                    # are constructed from Settings when that argument is None.
                    no_model_message = (
                        "No local model is connected. Install one with: "
                        f"ollama pull {config.ai_model or 'qwen2.5:3b'}"
                    )
                    yield f"data: {json_module.dumps({'error': no_model_message}, ensure_ascii=False)}\n\n"
                    return

                # Streaming turns share the same short-lived session thread
                # as ordinary chat. This context is not saved as long-term memory.
                language, _detection = resolve_language_full(
                    request.language, message
                )
                thread = (
                    conversations.as_context(request.session_id)
                    if request.session_id else ""
                )
                persona_directive = build_persona_directive(
                    request.persona, language
                )
                facts = knowledge_base.search(request.message, limit=3)
                fact_context = knowledge_base.as_context(request.message, limit=3)
                context = fit_context(
                    {
                        "persona": f"[Persona]\n{persona_directive}",
                        "safety": SAFETY_LINE,
                        "thread": thread,
                        "facts": fact_context,
                    },
                    budget=config.context_budget_chars,
                ).text
                sources = [
                    {
                        "id": entry.id,
                        "title": entry.title,
                        "source": entry.source,
                        "checked_at": entry.checked_at,
                        "href": f"/knowledge/item/{entry.id}",
                    }
                    for entry in facts
                ]

                try:
                    answer_chunks: list[str] = []
                    stream = getattr(brain, "generate_stream", None)
                    if callable(stream):
                        for chunk in safe_chunks(stream(message, language, context)):
                            if chunk:
                                answer_chunks.append(chunk)
                                yield f"data: {json_module.dumps({'chunk': chunk}, ensure_ascii=False)}\n\n"
                    else:
                        reply = brain.generate(message, language, context)
                        safe_reply = redact_secrets(reply or "")
                        answer_chunks.append(safe_reply)
                        yield f"data: {json_module.dumps({'chunk': safe_reply}, ensure_ascii=False)}\n\n"
                except Exception:  # noqa: BLE001 - do not expose provider internals
                    yield f"data: {json_module.dumps({'error': 'The local model request failed. Check the local runtime and server logs.'}, ensure_ascii=False)}\n\n"
                    return

                # Commit the turn only after generation finishes successfully.
                # PII is scrubbed because this thread is sent to the model again.
                if request.session_id and answer_chunks:
                    conversations.add(
                        request.session_id, "user", redact_pii(message)
                    )
                    conversations.add(
                        request.session_id,
                        "assistant",
                        redact_pii("".join(answer_chunks)),
                    )

                # The last event carries what the answer leaned on, so the links
                # can appear under a streamed bubble too.
                yield (
                    "data: "
                    + json_module.dumps({"done": True, "sources": sources}, ensure_ascii=False)
                    + "\n\n"
                )
                yield "data: [DONE]\n\n"

            return StreamingResponse(events(), media_type="text/event-stream")

        @application.get(
            "/knowledge/contradictions",
            dependencies=[Depends(require_client_key), Depends(require_session)],
        )
        def knowledge_contradictions() -> dict[str, Any]:
            """Pairs of facts that disagree on a number. Neither is picked as right."""
            pairs = find_contradictions(knowledge_base.all())
            return {
                "count": len(pairs),
                "pairs": pairs,
                "note": "Both facts are shown; nothing is guessed about which is right.",
            }

        @application.get(
            "/ecosystem/freshness",
            dependencies=[Depends(require_client_key), Depends(require_session)],
        )
        def ecosystem_freshness() -> dict[str, Any]:
            """Which shipped facts quote an older commit than we have now."""
            return freshness_summary(knowledge_base.all())

        @application.get(
            "/checkin",
            dependencies=[Depends(require_client_key), Depends(require_session)],
        )
        def checkin(language: str = Query("mr")) -> dict[str, Any]:
            """A question, never a diagnosis. It cannot see how you feel."""
            return {
                "line": checkin_line(language),
                "claims_to_read_feelings": False,
                "reads_heartbeat": False,
                "note": checkin_note(),
            }

        @application.get("/chain", include_in_schema=False)
        def chain_page() -> HTMLResponse:
            """The chain door: which topics have a sourced fact, and which do not."""
            entries = knowledge_base.all()
            readings = [
                {"label": "sourced facts", "fetched_at": entry.checked_at}
                for entry in entries
                if getattr(entry, "checked_at", "")
            ][:1]
            return HTMLResponse(
                render_chain_page(
                    coverage(entries)["counts"],
                    readings,
                    len(find_contradictions(entries)),
                    knowledge_base.usage(),
                )
            )

        @application.get("/wallet", include_in_schema=False)
        def wallet_page() -> HTMLResponse:
            """The wallet door: one balance, read-only, nothing else."""
            return HTMLResponse(WALLET_PAGE)

        @application.get("/desktop", include_in_schema=False)
        def desktop_page() -> HTMLResponse:
            """One-window companion shell: face + chat + device command poller."""
            return HTMLResponse(DESKTOP_PAGE)

        @application.get("/face", include_in_schema=False)
        def face_page() -> FileResponse:
            """The one face this project shows: a visor, not a human likeness."""
            return FileResponse(static_dir / "face" / "index.html")

        @application.get("/robot2050", include_in_schema=False)
        def robot_2050_page() -> RedirectResponse:
            """The old name for the face. Kept so an old bookmark still works."""
            return RedirectResponse("/face", status_code=307)

        @application.get("/avatar", include_in_schema=False)
        def avatar_page() -> RedirectResponse:
            """The old 2D face. There is one face now, so old links point at it."""
            return RedirectResponse("/face", status_code=307)

        @application.get("/avatar3d", include_in_schema=False)
        def avatar_3d_page() -> RedirectResponse:
            """The old 3D head. Kept as a redirect so a bookmark still works."""
            return RedirectResponse("/face", status_code=307)

    @application.get("/")
    def home() -> dict[str, str]:
        return {
            "project": APP_NAME,
            "version": APP_VERSION,
            "status": "running",
        }

    @application.get("/health")
    def health() -> dict[str, Any]:
        """Liveness plus a truthful readiness summary.

        The API key is never included here (or anywhere else in a response).
        """
        config = application.state.settings
        return {
            "status": "healthy",
            "version": APP_VERSION,
            # "configured" is the honest word: a provider is set, but this
            # endpoint does not call it, so it cannot claim it is answering.
            # /brain/status does the real check.
            "brain": "configured" if brain.name != "none" else "not_connected",
            "brain_checked": False,
            "ai_provider": config.ai_provider,
            "ai_model": config.ai_model or None,
            "memory_enabled": config.memory_enabled,
            "voice_enabled": config.voice_enabled,
        }

    @application.post(
        "/chat",
        response_model=ChatResponse,
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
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
                language_confidence=1.0 if request.language != "auto" else 0.0,
            )

        # Only three languages can be written well. For anything else, answer in
        # English and say so, instead of letting the model drift into half a
        # language nobody asked for.
        notice: str | None = None
        asked = request.language
        if asked not in ("auto", *SUPPORTED_REPLY_LANGUAGES):
            notice = (
                f"This companion answers in Marathi, Hindi and English only. "
                f"{asked} is not supported yet, so this answer is in English."
            )
            request = request.model_copy(update={"language": "en"})

        language, detection = resolve_language_full(request.language, message)

        # A self-harm signal is answered here, with care, before anything else:
        # no model, no memory, no record.
        if care.signals(message):
            return ChatResponse(
                reply=care.reply(language),
                language=language,
                status="care_needed",
                language_confidence=1.0,
            )
        # The udhar khata is arithmetic on the owner's own records: no model.
        if provider is None and config.ai_provider == "local":
            noted = khata.answer(message)
            if noted is not None:
                return ChatResponse(reply=noted[0], language=noted[1], status="ok")

        # A greeting needs no model and no "which language?" question.
        hello = None
        if provider is None and config.ai_provider == "local":
            chosen = "hi" if request.language == "auto" else request.language
            hello = direct_facts.greeting(message, chosen) or direct_facts.who(
                message, chosen
            )
        if hello is not None:
            return ChatResponse(reply=hello[0], language=hello[1], status="ok")

        brain_ctx = (
            build_brain_language_context(detection) if detection is not None else None
        )

        # Confirmation rules (Phase 5 fix):
        # 1. Explicit client language always wins — never force confirmation.
        # 2. Detected language not in REPLY_SUPPORTED_LANGUAGES → always ask,
        #    regardless of confidence (prevents mapping to English while the
        #    brain_bridge directive still names the unsupported language).
        # 3. Supported language with low confidence / engine flag → ask.
        force_confirmation = False
        if detection is not None and request.language == "auto":
            unsupported = (
                detection.primary_language not in REPLY_SUPPORTED_LANGUAGES
            )
            low_confidence_supported = (
                not unsupported
                and (
                    detection.requires_user_confirmation
                    and detection.confidence < 0.55
                )
            )
            force_confirmation = unsupported or low_confidence_supported

        if force_confirmation:
            detected_code = (
                detection.primary_language if detection is not None else "?"
            )
            prompt = (
                detection.confirmation_prompt
                if detection is not None and detection.confirmation_prompt
                else (
                    "I detected a language I cannot reply in yet "
                    f"({detected_code}). Please choose Marathi, Hindi or "
                    "English, or set the language field explicitly."
                )
            )
            return ChatResponse(
                reply=prompt,
                language=language,
                status="language_confirmation_needed",
                language_confidence=(
                    detection.confidence if detection is not None else 0.0
                ),
                requires_language_confirmation=True,
                is_code_mixed=(
                    detection.is_code_mixed if detection is not None else False
                ),
                confirmation_prompt=prompt,
                detected_primary_language=(
                    detection.primary_language if detection is not None else None
                ),
            )

        pending_action = None
        if detect_sensitive_intent(message) and not only_asking(message):
            pending_action = permission_gate.request_action(
                action_type=SENSITIVE_ACTION_TYPE,
                description=SENSITIVE_ACTION_DESCRIPTIONS.get(
                    language, SENSITIVE_ACTION_DESCRIPTIONS["en"]
                ),
                payload={"original_request": message},
            )

        refusal = safety.check(message)
        if refusal is not None:
            raise HTTPException(
                status_code=403,
                detail={"category": refusal.category, "message": refusal.message},
            )

        # A clear Tazvera question gets the checked fact, after every safety
        # check above and without asking the model.
        fact = (
            direct_facts.find(hinglish.hindi(message), knowledge_base.all(), language)
            if language in ("hi", "mr", "en")
            else None
        )
        # The real local model invents answers about Tazvera: never let it.
        if fact is None and provider is None and config.ai_provider == "local":
            honest = direct_facts.unknown(message, language)
            if honest is not None:
                return ChatResponse(
                    reply=honest,
                    language=direct_facts.spoken(message, language),
                    status="ok",
                )
        # How to do something in the wallet, from the wallet's own guide.
        if fact is None and provider is None and config.ai_provider == "local":
            howto = wallet_help.answer(hinglish.hindi(message))
            if howto is not None:
                return ChatResponse(reply=howto[0], language=howto[1], status="ok")

        # General blockchain questions: checked text, not the small model's guess.
        if fact is None and provider is None and config.ai_provider == "local":
            basic = crypto_basics.answer(hinglish.hindi(message))
            if basic is not None:
                return ChatResponse(reply=basic[0], language=basic[1], status="ok")

        if fact is not None:
            return ChatResponse(
                reply=fact.body,
                language=direct_facts.spoken(message, language),
                status="ok",
                sources=[
                    {
                        "id": fact.id,
                        "title": fact.title,
                        "source": fact.source,
                        "checked_at": fact.checked_at,
                        "href": f"/knowledge/item/{fact.id}",
                    }
                ],
                grounding={
                    "status": "grounded",
                    "label": "SOURCE",
                    "matched_ids": [fact.id],
                    "matched_titles": [fact.title],
                },
            )

        # Multi-part questions use the deterministic evidence reasoner before
        # a language model. Each supported part is answered from its fact body;
        # missing parts and conflicts stay visible instead of being guessed.
        if (
            pending_action is None
            and not request.remember
            and len(decompose_question(message)) > 1
        ):
            chain_answer = GroundedReasoner(
                knowledge_base, limit=3, language=language
            ).answer(message)
            evidence_ids = chain_answer.evidence_ids()
            if evidence_ids:
                entries_by_id = {
                    entry.id: entry for entry in knowledge_base.all()
                }
                matched_entries = [
                    entries_by_id[entry_id]
                    for entry_id in evidence_ids
                    if entry_id in entries_by_id
                ]
                chain_sources = [
                    {
                        "id": entry.id,
                        "title": entry.title,
                        "source": entry.source,
                        "checked_at": entry.checked_at,
                        "href": f"/knowledge/item/{entry.id}",
                    }
                    for entry in matched_entries
                ]
                if request.session_id:
                    conversations.add(
                        request.session_id, "user", redact_pii(message)
                    )
                    conversations.add(
                        request.session_id, "assistant",
                        redact_pii(chain_answer.text),
                    )
                return ChatResponse(
                    reply=chain_answer.text,
                    language=language,
                    status="ok",
                    reasoning_steps=[
                        f"{step.index}. {step.question} — {step.status}"
                        for step in chain_answer.steps
                    ],
                    sources=chain_sources,
                    grounding={
                        "status": (
                            "grounded"
                            if chain_answer.complete and not chain_answer.conflicts
                            else "partial"
                        ),
                        "label": "SOURCE",
                        "matched_ids": evidence_ids,
                        "matched_titles": [
                            entry.title for entry in matched_entries
                        ],
                        "missing": chain_answer.missing,
                        "conflicts": chain_answer.conflicts,
                    },
                )

        memory_used_count = 0
        memory_used: list[dict] = []
        memory_context = ""
        if memory_store is not None and brain.name != "none":
            try:
                entries = memory_store.list_memories()
            except MemoryKeyError:
                # A wrong key must not take the whole endpoint down; the chat
                # answer simply goes out without memory context.
                entries = []
            # Only the memories that share words with the question. Dumping
            # the newest ones instead made the model answer an old topic.
            entries = application.state.memory_retriever.retrieve(
                entries, message, limit=MEMORY_CONTEXT_LIMIT
            )
            memory_context = build_memory_context(entries)
            memory_used_count = len(entries)
            memory_used = [
                {
                    "id": entry.id,
                    "category": entry.category,
                    "created_at": entry.created_at,
                }
                for entry in entries
            ]

        # Events and facts are separate stores, so they are added whatever the
        # memory flag says: a fact you typed is useful even with memory off.
        past_context = ""
        if event_store is not None:
            try:
                past = event_store.as_context(message, limit=3)
            except EventKeyError:
                # A wrong event key must not make ordinary chat unavailable.
                past = ""
            if past:
                past_context = past

        told = knowledge_base.as_context(message, limit=3)

        # If the words themselves say somebody is low, the answer opens with a
        # question instead of an answer. It never claims to know how they feel.
        if asks_for_a_checkin(message):
            checkin_text = checkin_line(request.language if request.language != "auto" else "mr")
            told = f"{told}\n[Check-in] {checkin_text}" if told else f"[Check-in] {checkin_text}"

        # The wallet is read only when the question is about it, so an ordinary
        # chat never waits on a network call.
        if config.wallet_read_url and config.wallet_address and asks_about_balance(message):
            try:
                snapshot = read_balance(
                    config.wallet_read_url, config.wallet_address, config.wallet_net
                )
            except WalletReadUnavailable:
                pass
            else:
                line = context_line(snapshot)
                told = f"{told}\n{line}" if told else line
        if told:
            memory_context = f"{memory_context}\n{told}" if memory_context else told

        # Enrich context with language directive only when the directive's
        # target language matches a language we can actually reply in.
        # This avoids "reply in Gujarati" while the reply channel is English.
        language_directive = ""
        if (
            brain_ctx is not None
            and brain_ctx.system_directive
            and brain_ctx.target_language in REPLY_SUPPORTED_LANGUAGES
        ):
            language_directive = f"[Language directive] {brain_ctx.system_directive}"

        # Who the companion is being goes first: it colours the reply, and it
        # is a choice the user made, never something read off their face.
        thread = conversations.as_context(request.session_id) if request.session_id else ""
        persona_directive = build_persona_directive(request.persona, language)

        # A small model stops reading once the prompt is long, so the parts are
        # ranked and the weakest one is dropped whole rather than cut in half.
        turn_cache = TurnCache()
        budgeted = turn_cache.fit(
            {
                "persona": f"[Persona]\n{persona_directive}",
                "language": language_directive,
                "safety": SAFETY_LINE,
                "thread": thread,
                "facts": told,
                "events": past_context,
                "memory": memory_context,
            },
            budget=config.context_budget_chars,
        )
        memory_context = budgeted.text

        # The facts that actually went into this prompt, so the answer can point
        # at them instead of asking the person to take its word.
        knowledge_hits = knowledge_base.search(message, limit=3)
        used_facts = [
            {
                "id": entry.id,
                "title": entry.title,
                "source": entry.source,
                "checked_at": entry.checked_at,
                "href": f"/knowledge/item/{entry.id}",
            }
            for entry in knowledge_hits
        ]

        # A short plan goes in front of the model, so a small one has an order to
        # follow instead of guessing where to start. The steps are ordinary, and
        # they are returned to the caller: nothing is hidden.
        reasoning_steps: list[str] = []
        if config.reasoning_plan_enabled:
            plan = REASONING_ENGINE.plan(message, language=language)
            reasoning_steps = [f"{step.index}. {step.title}" for step in plan.steps]
            if reasoning_steps:
                budgeted = turn_cache.fit(
                    {
                        "persona": f"[Persona]\n{persona_directive}",
                        "safety": SAFETY_LINE,
                        "language": language_directive,
                        "reasoning": "[Reasoning plan]\n" + "\n".join(reasoning_steps),
                        "thread": thread,
                        "facts": told,
                        "events": past_context,
                        "memory": memory_context,
                    },
                    budget=config.context_budget_chars,
                )
                memory_context = budgeted.text

        try:
            brain_reply = generate_with_attempts(
                brain,
                message,
                language,
                memory_context,
                attempts=config.ai_max_attempts,
            )
        except BrainError:
            # Provider details stay in logs, never in the response.
            raise HTTPException(
                status_code=503,
                detail="AI provider unavailable",
            ) from None

        self_check_issues: list[str] = []
        is_placeholder = False

        if brain_reply is None:
            reply = PLACEHOLDER_REPLIES.get(language, PLACEHOLDER_REPLIES["en"])
            status = "brain_not_connected"
            is_placeholder = True
            language_mismatch = False
        else:
            # A small model will sometimes answer in the wrong language. One
            # corrective retry, then the truth: the reply is labelled, not hidden.
            language_mismatch = False
            # One correction per turn, whichever check asked for it: three
            # retries in a row is a slow turn and a worse answer.
            retries_left = 1
            reply_text = brain_reply if isinstance(brain_reply, str) else ""

            if language in ("mr", "hi", "en") and len(reply_text.strip()) > 20:
                seen = detect_universal_language(reply_text).primary_language
                if seen != language and retries_left > 0:
                    retries_left -= 1
                    correction = (
                        f"[Correction] That answer was in {seen}. "
                        f"Answer the same question again in {language}, nothing else."
                    )
                    try:
                        retried = generate_with_attempts(
                            brain,
                            message,
                            language,
                            f"{memory_context}\n{correction}",
                            attempts=1,
                        )
                    except BrainError:
                        language_mismatch = True
                    else:
                        if detect_universal_language(retried).primary_language == language:
                            brain_reply = retried
                        else:
                            language_mismatch = True
                            notice = (
                                "The answer below came back in another language. "
                                "The model could not be corrected this time."
                            )

            # A reply that mixes two scripts gets one correction, then the truth.
            if (
                language in ("mr", "hi")
                and retries_left > 0
                and is_mixed(brain_reply if isinstance(brain_reply, str) else "")
            ):
                retries_left -= 1
                try:
                    fixed = generate_with_attempts(
                        brain,
                        message,
                        language,
                        f"{memory_context}\n{mixed_correction(language)}",
                        attempts=1,
                    )
                except BrainError:
                    fixed = ""
                if isinstance(fixed, str) and fixed.strip() and not is_mixed(fixed):
                    brain_reply = fixed
                else:
                    notice = (
                        "This answer mixes two scripts. The model could not be "
                        "corrected this time."
                    )

            # A model can run away and return thousands of characters. The
            # answer is kept, but bounded, and the cut is marked.
            reply = brain_reply
            if isinstance(reply, str) and len(reply) > MAX_REPLY_CHARS:
                reply = reply[:MAX_REPLY_CHARS].rstrip() + "…"
            # A cheap check on the answer itself: empty, a claim that money was
            # moved, or an answer that ignores the question. It labels the reply
            # and never rewrites or blocks it.
            invented = invented_numbers(reply or "", f"{told}\n{message}")
            self_check_issues = list(
                REASONING_ENGINE.self_check(
                    message, reply or "", language, given_facts=told
                ).issues
            )
            if invented:
                # A number that was never given is not a detail, it is a risk.
                self_check_issues.append(
                    "number not in the given facts: " + ", ".join(invented)
                )

            # A full store is the person's business, said where they are reading,
            # not only in a drawer they may never open.
            if memory_store is not None:
                usage = memory_store.usage()
                if usage.get("near_full"):
                    notice = notice or (
                        f"Memory is {usage['percent']}% full ({usage['used']} of "
                        f"{usage['limit']}); new memories will stop being kept soon."
                    )

            # Only the kind of issue is counted: never the words themselves.
            checks_log.record(self_check_issues)

            # One retry, chosen from the table in reply_retry.py: a loop, an
            # ignored fact, or an answer too thin for the question. The retry is
            # kept only if it clears the issue it was sent for.
            correction = next_correction(self_check_issues)
            if correction is not None and retries_left <= 0:
                notice = notice or (
                    "One correction was already tried this turn; this answer is "
                    "what the model settled on."
                )
            if correction is not None and retries_left > 0:
                retries_left -= 1
                marker = marker_for(correction)
                try:
                    retried = generate_with_attempts(
                        brain,
                        message,
                        language,
                        f"{memory_context}\n{correction}",
                        attempts=1,
                    )
                except BrainError:
                    retried = ""

                if isinstance(retried, str) and retried.strip():
                    candidate = retried[:MAX_REPLY_CHARS].rstrip()
                    retried_issues = list(
                        REASONING_ENGINE.self_check(
                            message, candidate, language, given_facts=told
                        ).issues
                    )
                    if not issue_still_present(marker, retried_issues):
                        reply = candidate
                        self_check_issues = retried_issues

            # A chain question with nothing documented gets said out loud: a
            # wrong fee or a wrong key instruction costs money.
            asked_topic = topic_of(message)
            if asked_topic is not None:
                documented = any(
                    entry.title.split(":", 1)[0].strip() == asked_topic
                    for entry in knowledge_base.all()
                )
                if not documented:
                    reply += ECOSYSTEM_NOTICES.get(language, ECOSYSTEM_NOTICES["en"])
                    self_check_issues.append(
                        f"No documented facts on '{asked_topic}'."
                    )

            status = "ok"

        if pending_action is not None:
            reply += APPROVAL_NOTICES.get(language, APPROVAL_NOTICES["en"])
            status = "approval_required"

        remember_requested = request.remember
        memory_saved = False
        memory_reason = ""
        consent_needed = False
        if request.remember and memory_store is not None:
            # The question is asked once, on the first memory, and never again.
            try:
                granted = any(
                    entry.category == "consent"
                    for entry in memory_store.list_memories(category="consent")
                )
            except MemoryKeyError:
                granted = False

            if request.consent is False:
                request = request.model_copy(update={"remember": False})
                memory_reason = "you said no to saving"
            elif request.consent is True and not granted:
                memory_store.save_memory(
                    content="Memory consent granted on this device.",
                    category="consent",
                    language=language,
                    user_consent=True,
                    source="consent",
                )
            elif not granted:
                request = request.model_copy(update={"remember": False})
                consent_needed = True

        if request.remember and memory_store is not None:
            keep, memory_reason = worth_remembering(message)
            if keep:
                # A day has a limit, so a runaway script cannot fill the disk.
                today = datetime.now(timezone.utc).date().isoformat()
                try:
                    saved_today = memory_store.count_since(f"{today}T00:00:00+00:00")
                except Exception:  # noqa: BLE001 - counting must never block a reply
                    saved_today = 0
                if saved_today >= config.memory_daily_max:
                    keep, memory_reason = False, "the daily limit is reached"
            if not keep:
                request = request.model_copy(update={"remember": False})
        if request.remember and memory_store is not None:
            try:
                # A stored conversation keeps the meaning, not the number.
                memory_store.save_memory(
                    content=redact_pii(message),
                    category="conversation",
                    language=language,
                    user_consent=True,
                    # The words that produced it, so the memory can be recognised.
                    source=redact_pii(message),
                )
                memory_saved = True
            except MemoryLimitError as error:
                memory_saved = False
                memory_reason = str(error)
            except (PrivacyConsentError, ValueError, MemoryKeyError):
                # A failed save must not swallow the reply the user is waiting for.
                memory_saved = False

        if request.session_id:
            # The thread is fed back to the model on the next turn, so it keeps
            # the meaning and not the phone number, exactly like memory does.
            conversations.add(request.session_id, "user", redact_pii(message))
            # A reply in the wrong language is not kept in the thread: the next
            # question would be answered from a Hindi paragraph after a Marathi
            # one, and the drift would compound.
            if isinstance(reply, str) and not language_mismatch:
                # The reply goes back to the model next turn too, so the stored
                # copy is scrubbed; the user still sees what the model said.
                conversations.add(
                    request.session_id, "assistant", redact_pii(reply)
                )

        grounding_report = knowledge_base.ground_answer(
            reply if isinstance(reply, str) else "",
            hits=knowledge_hits,
        )
        if knowledge_hits:
            conflicts = knowledge_base.conflicts_among(knowledge_hits)
            if conflicts:
                grounding_report = {
                    **grounding_report,
                    "conflicts": conflicts,
                }

        return ChatResponse(
            reply=reply,
            language=language,
            status=status,
            requires_approval=pending_action is not None,
            pending_action=pending_action,
            memory_used_count=memory_used_count,
            memory_used=memory_used,
            placeholder=is_placeholder,
            memory_saved=memory_saved,
            reasoning_steps=reasoning_steps,
            sources=used_facts,
            grounding=grounding_report,
            context_sent=memory_context if request.explain else None,
            memory_note=(
                "May I keep this on this machine? Answer once and I will not ask again."
                if consent_needed
                else (
                    memory_note(memory_saved, memory_reason or "memory is unavailable")
                    if remember_requested or memory_saved or memory_reason
                    else None
                )
            ),
            persona=request.persona,
            language_mismatch=language_mismatch,
            notice=notice,
            self_check_issues=self_check_issues,
            language_confidence=(
                detection.confidence if detection is not None else 1.0
            ),
            requires_language_confirmation=False,
            is_code_mixed=(
                detection.is_code_mixed if detection is not None else False
            ),
            confirmation_prompt=None,
            detected_primary_language=(
                detection.primary_language if detection is not None else language
            ),
        )

    @application.post(
        "/memory",
        response_model=MemoryEntry,
        status_code=201,
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def create_memory(request: MemoryCreateRequest) -> MemoryEntry:
        store = require_memory()
        try:
            return store.save_memory(
                content=request.content,
                category=request.category,
                language=request.language,
                user_consent=request.user_consent,
            )
        except MemoryLimitError as error:
            raise HTTPException(status_code=409, detail=str(error)) from None
        except PrivacyConsentError:
            raise HTTPException(
                status_code=403,
                detail="User consent is required before storing a memory.",
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

    @application.get(
        "/memory",
        response_model=list[MemoryEntry],
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def list_memory(category: str | None = None) -> list[MemoryEntry]:
        store = require_memory()
        try:
            return store.list_memories(category=category)
        except MemoryKeyError:
            # The key does not match the stored rows; say so without dumping
            # anything about the data or the key.
            raise HTTPException(
                status_code=500,
                detail="Stored memories cannot be decrypted with the configured key.",
            ) from None

    @application.delete(
        "/memory/category/{category}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def delete_memory_category(category: str) -> dict[str, Any]:
        """Forget a whole category of memories, and say how many went."""
        store = require_memory()
        try:
            entries = store.list_memories(category=category)
        except MemoryKeyError:
            entries = []
        try:
            removed = store.delete_category(category)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        purge_memory_entries(entries)
        return {"category": category, "deleted": removed}

    @application.delete(
        "/memory/{memory_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def delete_memory(memory_id: str) -> dict[str, bool]:
        store = require_memory()
        content = ""
        try:
            content = next(
                (entry.content for entry in store.list_memories() if entry.id == memory_id), ""
            )
        except MemoryKeyError:
            content = ""

        if not store.delete_memory(memory_id):
            raise HTTPException(status_code=404, detail="Memory not found.")

        # A deletion that leaves the words in a live thread is a deletion in name
        # only: they would be sent to the model on the very next turn.
        if content:
            conversations.purge_text(content)

        return {"deleted": True}

    @application.patch(
        "/memory/{memory_id}",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def edit_memory(memory_id: str, request: MemoryEditRequest) -> dict[str, bool]:
        """Correct a memory instead of deleting it and losing its date."""
        store = require_memory()
        old_content = ""
        try:
            old_content = next(
                (entry.content for entry in store.list_memories() if entry.id == memory_id), ""
            )
        except MemoryKeyError:
            old_content = ""
        try:
            updated = store.update_memory(memory_id, request.content)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        if not updated:
            raise HTTPException(status_code=404, detail="Memory not found.")
        if old_content:
            conversations.purge_text(old_content)
        return {"updated": True}

    @application.delete(
        "/memory",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def wipe_memory() -> dict[str, int]:
        store = require_memory()
        try:
            entries = store.list_memories()
        except MemoryKeyError:
            entries = []
        wiped = store.wipe_all_memories()
        purge_memory_entries(entries)
        return {"wiped_count": wiped}

    @application.post(
        "/actions",
        response_model=ActionRequest,
        status_code=201,
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def request_action(request: ActionCreateRequest) -> ActionRequest:
        return permission_gate.request_action(
            action_type=request.action_type,
            description=request.description,
            payload=request.payload,
        )

    @application.get(
        "/actions/pending",
        response_model=list[ActionRequest],
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def list_pending_actions() -> list[ActionRequest]:
        return permission_gate.list_pending()

    @application.post(
        "/actions/{action_id}/approve",
        response_model=ActionRequest,
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def approve_action(action_id: str) -> ActionRequest:
        try:
            return permission_gate.approve_and_execute(action_id)
        except UnknownActionError:
            raise HTTPException(status_code=404, detail="Action not found.") from None
        except PermissionDeniedError as error:
            raise HTTPException(status_code=403, detail=str(error)) from None

    @application.post(
        "/actions/{action_id}/reject",
        response_model=ActionRequest,
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def reject_action(action_id: str) -> ActionRequest:
        try:
            return permission_gate.reject_action(action_id)
        except UnknownActionError:
            raise HTTPException(status_code=404, detail="Action not found.") from None
        except PermissionDeniedError as error:
            raise HTTPException(status_code=403, detail=str(error)) from None

    @application.get(
        "/brain/status",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def brain_status() -> dict[str, Any]:
        """Say whether a real model is reachable, without asking a question.

        For a local provider this asks the runtime which models it has, so a
        caller can tell "not configured", "runtime down" and "model missing"
        apart from a browser, with no terminal.
        """
        status: dict[str, Any] = {
            "provider": brain.name,
            "configured_model": getattr(brain, "model", None),
            "base_url": getattr(brain, "base_url", None),
            "connected": brain.name != "none",
            "status": "not_connected" if brain.name == "none" else "configured_unverified",
            "checked": False,
        }

        check = getattr(brain, "check_runtime_health", None)
        if not callable(check):
            return status

        try:
            health = check()
        except BrainError:
            raise HTTPException(
                status_code=503,
                detail="The local model runtime is unreachable.",
            ) from None

        reachable = bool(health["reachable"])
        installed = bool(health["model_installed"])
        status.update(
            {
                "reachable": reachable,
                "runtime_reachable": reachable,
                "model_installed": installed,
                "installed_models": health["installed_models"],
                "configured_model": status["configured_model"] or health.get("configured_model"),
                "status": "ready" if reachable and installed else (
                    "model_not_installed" if reachable else "runtime_unavailable"
                ),
                "checked": True,
            }
        )
        return status

    @application.get(
        "/voice/status",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def voice_state() -> dict[str, Any]:
        """Whether the ears and the mouth work, and what is missing."""
        from capabilities import _module_present
        from local_voice import voice_status

        piper_ready = bool(
            shutil.which(getattr(voice_engine, "piper_binary", "piper"))
        ) and bool(
            getattr(voice_engine, "piper_model_path", "")
            and os.path.exists(getattr(voice_engine, "piper_model_path", ""))
        )

        return voice_status(
            config,
            stt_present=_module_present("faster_whisper"),
            tts_present=piper_ready,
        )

    @application.post(
        "/voice/transcribe",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def voice_transcribe(request: VoiceTranscribeRequest) -> dict[str, Any]:
        if not config.voice_enabled:
            raise HTTPException(
                status_code=503,
                detail="Voice is disabled. Set VOICE_ENABLED=true to enable it.",
            )

        try:
            audio = base64.b64decode(request.audio_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="audio_base64 is not valid base64."
            ) from None

        try:
            result = voice_engine.transcribe(
                wav_bytes=audio,
                microphone_consent=request.microphone_consent,
                preferred_language=request.language,
            )
        except VoiceConsentError:
            raise HTTPException(
                status_code=403,
                detail="Explicit microphone consent is required.",
            ) from None
        except AudioInputValidationError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except VoiceEngineUnavailableError:
            raise HTTPException(
                status_code=503,
                detail="No local speech-to-text runtime is available.",
            ) from None

        return asdict(result)

    @application.post(
        "/voice/speak",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def voice_speak(request: VoiceSpeakRequest) -> dict[str, Any]:
        if not config.voice_enabled:
            raise HTTPException(
                status_code=503,
                detail="Voice is disabled. Set VOICE_ENABLED=true to enable it.",
            )

        try:
            result = voice_engine.synthesize(request.text, request.language)
        except AudioInputValidationError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except VoiceEngineUnavailableError:
            raise HTTPException(
                status_code=503,
                detail="No local text-to-speech runtime is available.",
            ) from None

        payload = asdict(result)

        if request.with_visemes:
            try:
                audio = base64.b64decode(result.audio_base64, validate=True)
                frames = visemes_from_wav(audio)
            except (binascii.Error, ValueError, wave.Error, EOFError):
                payload["visemes"] = []
                payload["viseme_error"] = "The speech backend did not return a readable WAV."
            else:
                payload["visemes"] = [
                    {
                        "index": frame.index,
                        "time_ms": frame.time_ms,
                        "viseme": frame.viseme,
                        "mouth_open": frame.mouth_open,
                    }
                    for frame in frames
                ]
                payload["viseme_count"] = len(frames)

        return payload

    @application.get(
        "/vision/status",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_status() -> dict[str, Any]:
        """Whether the eyes can describe, and what is missing if they cannot."""
        from capabilities import _module_present

        return scene_status(
            config,
            backend_present=_module_present("cv2") or _module_present("mediapipe"),
            cache=scene_cache,
        )

    @application.post(
        "/vision/forget",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_forget() -> dict[str, Any]:
        """Drop the last description. It was only ever in memory."""
        scene_cache.forget()
        return {"forgotten": True, "stored": False}

    @application.post(
        "/vision/look",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_look(request: VisionFrameRequest) -> dict[str, Any]:
        """Presence and description together, the way the eyes work.

        The presence cue is local and cheap; the description needs a vision
        model. If only the first is possible, that is what comes back, labelled.
        """
        if not config.vision_enabled:
            raise HTTPException(
                status_code=503,
                detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
            )

        if not request.camera_consent:
            raise HTTPException(
                status_code=403, detail="Explicit camera consent is required."
            )

        try:
            frame = base64.b64decode(request.frame_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="frame_base64 is not valid base64."
            ) from None

        if len(frame) > config.vision_max_bytes:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Frame is {len(frame)} bytes; the limit is "
                    f"{config.vision_max_bytes}."
                ),
            )

        payload: dict[str, Any] = {"stored": False}

        try:
            cue = vision_analyzer.analyze_frame(
                frame_bytes=frame, camera_consent=request.camera_consent
            )
            payload["cue"] = asdict(cue.signal)
        except (CameraConsentError, VisionRuntimeUnavailableError, ValueError):
            payload["cue"] = None

        if not config.vision_model:
            payload["description"] = None
            payload["detail"] = (
                "No vision model is configured; only the presence cue is available."
            )
            return payload

        try:
            description = OllamaVisionDescriber(
                model=config.vision_model, max_frame_bytes=config.vision_max_bytes
            ).describe(frame, question=request.question)
        except (SceneDescriptionError, VisionModelUnavailableError) as error:
            payload["description"] = None
            payload["detail"] = str(error)
            return payload

        scene_cache.keep(description.text, description.model)
        payload["description"] = description.text
        payload["model"] = description.model
        return payload

    @application.post(
        "/vision/describe",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_describe(request: VisionFrameRequest) -> dict[str, Any]:
        """Say what the camera sees, using a vision model installed here.

        No model means 503 with the exact setting to change — never a download.
        """
        if not config.vision_enabled:
            raise HTTPException(
                status_code=503,
                detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
            )

        if not request.camera_consent:
            raise HTTPException(
                status_code=403, detail="Explicit camera consent is required."
            )

        if not config.vision_model:
            raise HTTPException(
                status_code=503,
                detail=(
                    "No vision model is configured. Pull one locally with "
                    "`ollama pull llava` and set VISION_MODEL=llava."
                ),
            )

        try:
            frame = base64.b64decode(request.frame_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="frame_base64 is not valid base64."
            ) from None

        if len(frame) > config.vision_max_bytes:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Frame is {len(frame)} bytes; the limit is "
                    f"{config.vision_max_bytes}."
                ),
            )

        try:
            describer = OllamaVisionDescriber(
                model=config.vision_model, max_frame_bytes=config.vision_max_bytes
            )
            description = describer.describe(frame, question=request.question)
        except SceneDescriptionError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except VisionModelUnavailableError as error:
            raise HTTPException(status_code=503, detail=str(error)) from None

        scene_cache.keep(description.text, description.model)
        return description.as_dict()

    @application.post(
        "/vision/ask",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_ask(request: VisionFrameRequest) -> dict[str, Any]:
        """Look at a frame and answer a question about it.

        The description is used for this answer only: not stored, not remembered,
        and not added to the conversation thread.
        """
        if not config.vision_enabled:
            raise HTTPException(
                status_code=503,
                detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
            )

        if not request.camera_consent:
            raise HTTPException(
                status_code=403, detail="Explicit camera consent is required."
            )

        if not config.vision_model:
            raise HTTPException(
                status_code=503,
                detail=(
                    "No vision model is configured. Pull one locally with "
                    "`ollama pull llava` and set VISION_MODEL=llava."
                ),
            )

        try:
            frame = base64.b64decode(request.frame_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="frame_base64 is not valid base64."
            ) from None

        try:
            if request.use_last_scene:
                scene = scene_cache.get()
                if scene is None:
                    raise HTTPException(
                        status_code=409,
                        detail="Nothing was seen recently; look first or send a frame.",
                    )
                if brain.name == "none":
                    return {
                        "description": scene["text"],
                        "reply": "",
                        "model": scene["model"],
                        "answered": False,
                        "stored": False,
                        "detail": "No local model is connected, so only the description is returned.",
                    }
                return {
                    "description": scene["text"],
                    "reply": brain.generate(
                        request.question,
                        request.language if request.language != "auto" else DEFAULT_LANGUAGE,
                        context=f"[What the camera sees right now]\n{scene['text']}",
                    ),
                    "model": scene["model"],
                    "answered": True,
                    "stored": False,
                }

            result = answer_about_frame(
                describer=OllamaVisionDescriber(
                    model=config.vision_model, max_frame_bytes=config.vision_max_bytes
                ),
                brain=brain,
                frame=frame,
                question=request.question,
                language=request.language if request.language != "auto" else DEFAULT_LANGUAGE,
            )
            scene_cache.keep(result["description"], result["model"])
            return result
        except SceneDescriptionError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except VisionModelUnavailableError as error:
            raise HTTPException(status_code=503, detail=str(error)) from None

    @application.post(
        "/vision/analyze",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_analyze(request: VisionFrameRequest) -> dict[str, Any]:
        if not config.vision_enabled:
            raise HTTPException(
                status_code=503,
                detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
            )

        try:
            frame = base64.b64decode(request.frame_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="frame_base64 is not valid base64."
            ) from None

        try:
            result = vision_analyzer.analyze_frame(
                frame_bytes=frame, camera_consent=request.camera_consent
            )
        except CameraConsentError:
            raise HTTPException(
                status_code=403, detail="Explicit camera consent is required."
            ) from None
        except VisionRuntimeUnavailableError:
            raise HTTPException(
                status_code=503, detail="No local vision runtime is available."
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        return {
            "signal": asdict(result.signal),
            "frame_retained": result.frame_retained,
            "biometric_identity_stored": result.biometric_identity_stored,
            "backend": result.backend,
        }

    @application.post(
        "/avatar/visemes",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def avatar_visemes(request: VisemeRequest) -> dict[str, Any]:
        """Turn speech into a mouth-shape timeline.

        This reads the audio the companion is about to speak, not the
        microphone, so it needs no camera or microphone consent. Nothing is
        stored; the timeline is returned and forgotten.
        """
        try:
            audio = base64.b64decode(request.audio_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="audio_base64 is not valid base64."
            ) from None

        try:
            frames = visemes_from_wav(audio, frames_per_second=request.frames_per_second)
        except (wave.Error, EOFError):
            raise HTTPException(
                status_code=422, detail="audio_base64 is not a readable WAV file."
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        return {
            "frames": [
                {
                    "index": frame.index,
                    "time_ms": frame.time_ms,
                    "viseme": frame.viseme,
                    "amplitude": frame.amplitude,
                    "mouth_open": frame.mouth_open,
                }
                for frame in frames
            ],
            "frame_count": len(frames),
            "stored": False,
        }

    @application.get(
        "/device/commands",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def device_commands() -> dict[str, Any]:
        """Commands a device may act on now. Nothing appears here unapproved."""
        return {
            "commands": [
                {
                    "command_id": command.command_id,
                    "name": command.name,
                    "payload": command.payload,
                    "queued_at": command.queued_at,
                }
                for command in device_queue.pending()
            ],
            "count": len(device_queue.pending()),
        }

    @application.post(
        "/device/commands/{command_id}/deliver",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def device_deliver(command_id: str) -> dict[str, Any]:
        """Hand a command over once; a second call cannot replay it."""
        try:
            command = device_queue.deliver(command_id)
        except DeviceBridgeError:
            raise HTTPException(
                status_code=404, detail="No such command waiting."
            ) from None

        return {"delivered": command.command_id, "name": command.name}

    @application.post(
        "/device/commands/{command_id}/execute",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def device_execute(command_id: str) -> dict[str, Any]:
        """Perform one approved command, and only one of the safe actions.

        Delivery happens first, so a command cannot be executed twice.
        """
        try:
            command = device_queue.deliver(command_id)
        except DeviceBridgeError:
            raise HTTPException(
                status_code=404, detail="No such command waiting."
            ) from None

        try:
            return run_action(command).as_dict()
        except ActionRefused as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

    @application.delete(
        "/device/commands",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def device_clear() -> dict[str, Any]:
        """Forget every queued command."""
        return {"cleared": device_queue.clear()}

    @application.post(
        "/avatar/state",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def avatar_state(request: AvatarStateRequest) -> dict[str, Any]:
        """Map movement cues to avatar parameters.

        Accepts either a movement payload or a frame. A frame needs camera
        consent and vision switched on, exactly like /vision/movement.
        """
        movement = (
            request.movement.model_dump(exclude_none=True)
            if request.movement is not None
            else None
        )

        if movement is None:
            if request.frame_base64 is None:
                raise HTTPException(
                    status_code=422,
                    detail="Send either movement or frame_base64.",
                )

            if not config.vision_enabled:
                raise HTTPException(
                    status_code=503,
                    detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
                )

            try:
                frame = base64.b64decode(request.frame_base64, validate=True)
            except (binascii.Error, ValueError):
                raise HTTPException(
                    status_code=422, detail="frame_base64 is not valid base64."
                ) from None

            try:
                analysis, _observation = movement_engine.analyze_frame(
                    frame_bytes=frame, camera_consent=request.camera_consent
                )
            except MovementConsentError:
                raise HTTPException(
                    status_code=403, detail="Explicit camera consent is required."
                ) from None
            except VisionUnavailableError:
                raise HTTPException(
                    status_code=503, detail="No local vision runtime is available."
                ) from None
            except ValueError as error:
                raise HTTPException(status_code=422, detail=str(error)) from None

            movement = analysis.to_dict()

        return map_movement_to_avatar_state(movement, user_choice=request.persona).to_dict()

    @application.post(
        "/vision/movement",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_movement(request: VisionFrameRequest) -> dict[str, Any]:
        """Eye, lip, eyebrow and head movement cues from one frame.

        Every cue can be ``unknown``: that is the honest answer when the
        landmarks are not good enough. No emotion is claimed and no identity is
        stored.
        """
        if not config.vision_enabled:
            raise HTTPException(
                status_code=503,
                detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
            )

        try:
            frame = base64.b64decode(request.frame_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(
                status_code=422, detail="frame_base64 is not valid base64."
            ) from None

        try:
            analysis, _observation = movement_engine.analyze_frame(
                frame_bytes=frame, camera_consent=request.camera_consent
            )
        except MovementConsentError:
            raise HTTPException(
                status_code=403, detail="Explicit camera consent is required."
            ) from None
        except VisionUnavailableError:
            raise HTTPException(
                status_code=503, detail="No local vision runtime is available."
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        return analysis.to_dict()

    @application.post(
        "/vision/sequence",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def vision_sequence(request: VisionSequenceRequest) -> dict[str, Any]:
        if not config.vision_enabled:
            raise HTTPException(
                status_code=503,
                detail="Vision is disabled. Set VISION_ENABLED=true to enable it.",
            )

        if len(request.frames_base64) > config.vision_max_sequence_frames:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Too many frames: "
                    f"{len(request.frames_base64)} sent, limit is "
                    f"{config.vision_max_sequence_frames}."
                ),
            )

        frames = []
        for encoded in request.frames_base64:
            try:
                frames.append(base64.b64decode(encoded, validate=True))
            except (binascii.Error, ValueError):
                raise HTTPException(
                    status_code=422, detail="frames_base64 contains invalid base64."
                ) from None

        try:
            movement_result = movement_engine.analyze_sequence(
                frames=frames, camera_consent=request.camera_consent
            )
        except MovementConsentError:
            raise HTTPException(
                status_code=403, detail="Explicit camera consent is required."
            ) from None
        except VisionUnavailableError:
            raise HTTPException(
                status_code=503, detail="No local vision runtime is available."
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

        total = int(movement_result.get("total_frames", len(frames)))
        faces = int(movement_result.get("face_detected_frames", 0))
        presence_rate = (faces / total) if total else 0.0
        # Honest: we do not invent attention from movement cues.
        average_attention = 0.0
        dominant_posture = "unknown"
        head_summary = movement_result.get("head_movement_summary") or {}
        if head_summary.get("dominant_state") not in (None, "unknown"):
            dominant_posture = str(head_summary["dominant_state"])

        return {
            # Backward-compatible presence fields
            "frames_analysed": total,
            "frames_with_face": faces,
            "presence_rate": presence_rate,
            "average_attention": average_attention,
            "dominant_posture": dominant_posture,
            "frame_retained": False,
            "biometric_identity_stored": False,
            # Vision Test 2.1 movement summaries
            "eye_movement_summary": movement_result.get("eye_movement_summary"),
            "lip_movement_summary": movement_result.get("lip_movement_summary"),
            "eyebrow_movement_summary": movement_result.get(
                "eyebrow_movement_summary"
            ),
            "head_movement_summary": movement_result.get("head_movement_summary"),
            "attention_claimed": False,
            "emotion_claimed": False,
            "frames_retained": False,
            "per_frame": movement_result.get("per_frame"),
        }

    @application.get(
        "/chain/status",
        dependencies=[Depends(require_client_key), Depends(require_session)],
    )
    def chain_status() -> dict[str, Any]:
        """Read-only node status.

        The payload is returned as the node sends it: this endpoint has no
        opinion about chain state, and it can never write to the chain.
        """
        try:
            return chain_monitor.query_read_only("status")
        except ChainNodeUnavailableError:
            raise HTTPException(
                status_code=503,
                detail="Local chain node is unreachable.",
            ) from None

    return application


app = create_app()
