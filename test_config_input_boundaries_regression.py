import math
import pytest
from config import Settings, _read_bool, _read_positive_int, _read_unit_float, load_settings, on_vercel, writable

@pytest.mark.parametrize("value", ["true", "TRUE", " True ", "1", "yes", "YES", "on", "On"])
def test_true_boolean_spellings(value):
    assert _read_bool(value, "FEATURE") is True

@pytest.mark.parametrize("value", ["false", "FALSE", " False ", "0", "no", "NO", "off", ""])
def test_false_boolean_spellings(value):
    assert _read_bool(value, "FEATURE") is False

@pytest.mark.parametrize("value", ["maybe", "2", "enabled", "null", "y", "t", "none"])
def test_unknown_boolean_spellings_fail_closed(value):
    with pytest.raises(ValueError, match="FEATURE"):
        _read_bool(value, "FEATURE")

@pytest.mark.parametrize("value", ["1", "2", "100", "65536"])
def test_positive_integer_values(value):
    assert _read_positive_int(value, "LIMIT") == int(value)

@pytest.mark.parametrize("value", ["", " ", "0", "-1", "1.5", "NaN", "abc", None])
def test_invalid_positive_integer_values(value):
    with pytest.raises(ValueError):
        _read_positive_int(value, "LIMIT")

@pytest.mark.parametrize("value,expected", [("0.01", .01), (".5", .5), ("1", 1.0), (" 0.75 ", .75)])
def test_unit_float_accepts_finite_unit_interval(value, expected):
    assert _read_unit_float(value, "THRESHOLD") == expected

@pytest.mark.parametrize("value", ["0", "-0.1", "1.01", "nan", "inf", "-inf", "bad"])
def test_unit_float_rejects_out_of_range_and_non_finite(value):
    with pytest.raises(ValueError):
        _read_unit_float(value, "THRESHOLD")

def test_settings_use_privacy_safe_defaults():
    settings = Settings()
    assert settings.ai_provider == "none"
    assert settings.memory_enabled is False
    assert settings.voice_enabled is False
    assert settings.vision_enabled is False
    assert settings.ai_api_key == ""
    assert settings.client_api_key == ""

def test_secrets_are_hidden_from_repr():
    settings = Settings(ai_api_key="api-secret", client_api_key="client-secret", memory_encryption_key="fernet-secret")
    rendered = repr(settings)
    assert "api-secret" not in rendered
    assert "client-secret" not in rendered
    assert "fernet-secret" not in rendered

def test_settings_are_immutable():
    settings = Settings()
    with pytest.raises((AttributeError, TypeError)):
        settings.voice_enabled = True

def test_explicit_environment_mapping_is_used_without_global_state(monkeypatch):
    monkeypatch.setenv("VOICE_ENABLED", "true")
    settings = load_settings({"VOICE_ENABLED": "false", "AI_PROVIDER": " NONE "})
    assert settings.voice_enabled is False
    assert settings.ai_provider == "none"

@pytest.mark.parametrize("provider", ["", " NONE ", "none", "None"])
def test_empty_or_case_variant_provider_normalizes_to_none(provider):
    assert load_settings({"AI_PROVIDER": provider}).ai_provider == "none"

def test_vercel_relative_path_moves_to_tmp(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    assert writable("data/cache.db") == "/tmp/cache.db"

def test_vercel_absolute_path_is_preserved(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    assert writable("/var/data/cache.db") == "/var/data/cache.db"

def test_non_vercel_path_is_preserved(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    assert writable("data/cache.db") == "data/cache.db"

def test_vercel_detection_uses_environment_presence(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    assert on_vercel() is True
    monkeypatch.delenv("VERCEL")
    assert on_vercel() is False
