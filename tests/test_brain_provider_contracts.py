import pytest
from brain import BrainError,NullProvider,build_provider,generate_with_attempts
from config import Settings

class Flaky:
    name="flaky"; timeout_seconds=2
    def __init__(self,failures): self.failures=failures; self.calls=0
    def generate(self,message,language,context=""):
        self.calls+=1
        if self.calls<=self.failures: raise BrainError("temporary provider failure")
        return "reply"

class Broken:
    def __init__(self): self.calls=0
    def generate(self,message,language,context=""):
        self.calls+=1; raise RuntimeError("programming defect")

def test_null_provider_returns_none_without_side_effects():
    p=NullProvider(timeout_seconds=3)
    assert p.generate("hello","en") is None and p.timeout_seconds==3

def test_default_settings_select_null_provider():
    p=build_provider(Settings())
    assert isinstance(p,NullProvider) and p.generate("hello","en") is None

def test_unknown_provider_fails_explicitly():
    with pytest.raises(ValueError,match="Unsupported AI_PROVIDER"): build_provider(Settings(ai_provider="remote"))

def test_transient_brain_errors_are_retried():
    p=Flaky(2)
    assert generate_with_attempts(p,"hello","en",attempts=3)=="reply" and p.calls==3

def test_exhausted_retries_reraise_last_brain_error():
    p=Flaky(4)
    with pytest.raises(BrainError,match="temporary"): generate_with_attempts(p,"hello","en",attempts=2)
    assert p.calls==2

@pytest.mark.parametrize("attempts",[0,-1])
def test_attempt_count_must_be_positive(attempts):
    with pytest.raises(ValueError): generate_with_attempts(Flaky(0),"hello","en",attempts=attempts)

def test_programming_errors_are_not_retried():
    p=Broken()
    with pytest.raises(RuntimeError,match="programming defect"): generate_with_attempts(p,"hello","en",attempts=5)
    assert p.calls==1

def test_message_language_and_context_are_forwarded_unchanged():
    class Recorder:
        def generate(self,message,language,context=""): return "|".join((message,language,context))
    assert generate_with_attempts(Recorder(),"नमस्कार","mr","thread")=="नमस्कार|mr|thread"
