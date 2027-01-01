import pytest
from config import Settings, load_settings, writable

def test_optional_features_default_to_disabled():
    s=load_settings({})
    assert s.ai_provider=="none" and not s.memory_enabled and not s.voice_enabled and not s.vision_enabled

@pytest.mark.parametrize("v", ["true","TRUE","1","yes","On"])
def test_true_boolean_spellings(v):
    assert load_settings({"MEMORY_ENABLED":v}).memory_enabled

@pytest.mark.parametrize("v", ["false","FALSE","0","no","off",""])
def test_false_boolean_spellings(v):
    assert not load_settings({"MEMORY_ENABLED":v}).memory_enabled

@pytest.mark.parametrize("name", ["MEMORY_ENABLED","VOICE_ENABLED","VISION_ENABLED"])
def test_unknown_boolean_fails_closed(name):
    with pytest.raises(ValueError, match=name): load_settings({name:"maybe"})

@pytest.mark.parametrize("name", ["VOICE_MAX_BYTES","VOICE_MAX_SECONDS","VISION_MAX_BYTES","VISION_MAX_SEQUENCE_FRAMES","CONTEXT_BUDGET_CHARS","RATE_LIMIT_REQUESTS","RATE_LIMIT_WINDOW_SECONDS","MAX_REQUEST_BYTES","AI_TIMEOUT_SECONDS","AI_MAX_ATTEMPTS"])
@pytest.mark.parametrize("value", ["0","-1","bad",""])
def test_positive_integer_settings_reject_invalid_values(name,value):
    with pytest.raises(ValueError): load_settings({name:value})

def test_explicit_mapping_overrides_process_environment(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER","local")
    s=load_settings({"AI_PROVIDER":"none","AI_MODEL":"fixture"})
    assert s.ai_provider=="none" and s.ai_model=="fixture"

def test_provider_normalization_and_empty_fallback():
    assert load_settings({"AI_PROVIDER":" LOCAL "}).ai_provider=="local"
    assert load_settings({"AI_PROVIDER":" "}).ai_provider=="none"

def test_secret_fields_are_hidden_from_settings_repr():
    s=Settings(ai_api_key="api-secret", memory_encryption_key="memory-secret", client_api_key="client-secret")
    assert all(x not in repr(s) for x in ("api-secret","memory-secret","client-secret"))

def test_vercel_writable_path_rules(monkeypatch):
    monkeypatch.setenv("VERCEL","1")
    assert writable("nested/state.db")=="/tmp/state.db"
    assert writable("/var/state.db")=="/var/state.db"

def test_local_writable_path_is_unchanged(monkeypatch):
    monkeypatch.delenv("VERCEL",raising=False)
    assert writable("nested/state.db")=="nested/state.db"
