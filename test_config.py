
from config import load_settings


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
    try:
        load_settings(environ={"MEMORY_ENABLED": "maybe"})
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid boolean value must be rejected")
