import os
from dataclasses import FrozenInstanceError

import pytest

from config import Settings, load_settings


def test_default_configuration_is_safe():
    settings = load_settings(environ={})

    assert settings.ai_provider == "none"
    assert settings.ai_api_key == ""
    assert settings.ai_model == ""
    assert settings.memory_enabled is False
    assert settings.voice_enabled is False


def test_environment_configuration_is_loaded():
    settings = load_settings(
        environ={
            "AI_PROVIDER": "openai",
            "AI_API_KEY": "test-secret-key",
            "AI_MODEL": "test-model",
            "MEMORY_ENABLED": "true",
            "VOICE_ENABLED": "true",
        }
    )

    assert settings.ai_provider == "openai"
    assert settings.ai_api_key == "test-secret-key"
    assert settings.ai_model == "test-model"
    assert settings.memory_enabled is True
    assert settings.voice_enabled is True


def test_secret_is_not_exposed_in_settings_repr():
    settings = load_settings(
        environ={"AI_API_KEY": "do-not-leak-this-secret"}
    )

    assert "do-not-leak-this-secret" not in repr(settings)


def test_invalid_boolean_value_is_rejected():
    with pytest.raises(ValueError):
        load_settings(environ={"MEMORY_ENABLED": "maybe"})


# --- provider normalisation ------------------------------------------------


def test_provider_is_normalised_to_lowercase():
    settings = load_settings(environ={"AI_PROVIDER": "  OpenAI  "})

    assert settings.ai_provider == "openai"


def test_empty_provider_falls_back_to_none():
    settings = load_settings(environ={"AI_PROVIDER": "   "})

    assert settings.ai_provider == "none"


def test_missing_provider_defaults_to_none():
    settings = load_settings(environ={"AI_MODEL": "some-model"})

    assert settings.ai_provider == "none"


# --- boolean parsing -------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("true", True),
        ("TRUE", True),
        ("yes", True),
        ("on", True),
        ("1", True),
        ("false", False),
        ("False", False),
        ("no", False),
        ("off", False),
        ("0", False),
        ("", False),
        ("  ", False),
    ],
)
def test_boolean_values_are_parsed(raw, expected):
    settings = load_settings(environ={"VOICE_ENABLED": raw})

    assert settings.voice_enabled is expected


def test_invalid_voice_flag_is_rejected():
    with pytest.raises(ValueError):
        load_settings(environ={"VOICE_ENABLED": "sometimes"})


def test_error_message_names_the_offending_variable():
    with pytest.raises(ValueError, match="MEMORY_ENABLED"):
        load_settings(environ={"MEMORY_ENABLED": "maybe"})


# --- settings object -------------------------------------------------------


def test_settings_are_immutable():
    settings = load_settings(environ={})

    with pytest.raises(FrozenInstanceError):
        settings.ai_provider = "openai"  # type: ignore[misc]


def test_explicit_environ_takes_precedence_over_process_environment(monkeypatch):
    monkeypatch.setenv("AI_MODEL", "from-process-env")

    settings = load_settings(environ={"AI_MODEL": "from-explicit-mapping"})

    assert settings.ai_model == "from-explicit-mapping"


def test_dotenv_does_not_override_real_environment(monkeypatch, tmp_path):
    dotenv_file = tmp_path / ".env"
    dotenv_file.write_text("AI_MODEL=from-dotenv-file\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AI_MODEL", "from-real-environment")

    settings = load_settings()

    assert settings.ai_model == "from-real-environment"


def test_dotenv_file_is_loaded_when_present(monkeypatch, tmp_path):
    dotenv_file = tmp_path / ".env"
    dotenv_file.write_text("AI_MODEL=from-dotenv-file\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AI_MODEL", raising=False)

    try:
        settings = load_settings()
        assert settings.ai_model == "from-dotenv-file"
    finally:
        # load_dotenv writes into os.environ directly, which monkeypatch
        # does not track; clean up so later tests see a clean environment.
        os.environ.pop("AI_MODEL", None)


def test_settings_defaults_match_safe_dataclass_defaults():
    assert Settings() == load_settings(environ={})


def test_load_settings_without_argument_reads_process_environment(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai")

    settings = load_settings()

    assert isinstance(settings, Settings)
    assert settings.ai_provider == "openai"


# --- request limits --------------------------------------------------------


def test_request_limit_defaults_are_safe():
    settings = load_settings(environ={})

    assert settings.rate_limit_requests == 100
    assert settings.rate_limit_window_seconds == 60
    assert settings.max_request_bytes == 65_536


def test_request_limits_are_loaded_from_the_environment():
    settings = load_settings(
        environ={
            "RATE_LIMIT_REQUESTS": "5",
            "RATE_LIMIT_WINDOW_SECONDS": "30",
            "MAX_REQUEST_BYTES": "1024",
        }
    )

    assert settings.rate_limit_requests == 5
    assert settings.rate_limit_window_seconds == 30
    assert settings.max_request_bytes == 1024


@pytest.mark.parametrize(
    "name,value",
    [
        ("RATE_LIMIT_REQUESTS", "0"),
        ("RATE_LIMIT_REQUESTS", "-3"),
        ("RATE_LIMIT_REQUESTS", "ten"),
        ("RATE_LIMIT_WINDOW_SECONDS", "0"),
        ("MAX_REQUEST_BYTES", "0"),
        ("MAX_REQUEST_BYTES", "lots"),
    ],
)
def test_invalid_request_limits_are_rejected(name, value):
    with pytest.raises(ValueError, match=name):
        load_settings(environ={name: value})


# --- provider timeout ------------------------------------------------------


def test_ai_timeout_default_is_30_seconds():
    assert load_settings(environ={}).ai_timeout_seconds == 30


def test_ai_timeout_is_loaded_from_the_environment():
    assert load_settings(environ={"AI_TIMEOUT_SECONDS": "5"}).ai_timeout_seconds == 5


@pytest.mark.parametrize("value", ["0", "-10", "soon", "nan", "NaN", "inf", "-inf"])
def test_invalid_ai_timeout_is_rejected(value):
    with pytest.raises(ValueError, match="AI_TIMEOUT_SECONDS"):
        load_settings(environ={"AI_TIMEOUT_SECONDS": value})


@pytest.mark.parametrize("value", ["nan", "NaN", "inf", "-inf"])
def test_non_finite_memory_semantic_threshold_is_rejected(value):
    with pytest.raises(ValueError, match="MEMORY_SEMANTIC_THRESHOLD"):
        load_settings(environ={"MEMORY_SEMANTIC_THRESHOLD": value})
