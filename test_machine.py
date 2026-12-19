"""A small machine deserves a straight answer, not a model it cannot hold."""

from fastapi.testclient import TestClient

from config import Settings
from machine import fits
from main import create_app


def test_a_small_machine_is_told_to_keep_vision_off():
    answer = fits(free_disk_gb=6.0, total_ram_gb=4.0)

    assert answer.vision_model_fits is False
    assert answer.recommended_text_model in {"qwen2.5:0.5b", "qwen2.5:1.5b"}
    assert any("vision model does not fit" in note for note in answer.notes)


def test_a_big_machine_can_have_the_vision_model():
    answer = fits(free_disk_gb=120.0, total_ram_gb=32.0)

    assert answer.vision_model_fits is True
    assert answer.recommended_text_model == "qwen3.5:4b"
    assert answer.notes == []


def test_the_headroom_is_kept_for_the_system():
    # 5 GB free is not 5 GB usable: three are held back.
    answer = fits(free_disk_gb=6.0, total_ram_gb=32.0)

    assert answer.vision_model_fits is False, "4.7 GB does not fit in 3 GB usable"


def test_very_little_disk_is_called_out():
    answer = fits(free_disk_gb=2.0, total_ram_gb=8.0)

    assert any("free some space" in note for note in answer.notes)


def test_low_memory_is_called_out():
    answer = fits(free_disk_gb=50.0, total_ram_gb=6.0)

    assert any("one model loaded at a time" in note for note in answer.notes)


def test_the_endpoint_answers_with_real_numbers():
    body = TestClient(create_app(Settings(knowledge_path="knowledge.json"))).get("/machine").json()

    assert body["free_disk_gb"] >= 0
    assert body["recommended_text_model"]
    assert isinstance(body["notes"], list)
    assert "vision_model_fits" in body


# --- settings that ask for more than the machine has ------------------------


def test_vision_on_a_machine_that_cannot_hold_it_is_flagged():
    from config import Settings
    from machine import warnings_for

    fit = fits(free_disk_gb=6.0, total_ram_gb=4.0)
    warnings = warnings_for(fit, Settings(vision_enabled=True, vision_model="llava"))

    assert any("cannot hold a vision model" in w for w in warnings)
    assert any("does not fit" in w for w in warnings)


def test_voice_on_a_small_machine_is_flagged():
    from config import Settings
    from machine import warnings_for

    fit = fits(free_disk_gb=50.0, total_ram_gb=4.0)
    warnings = warnings_for(fit, Settings(voice_enabled=True))

    assert any("under 8 GB" in w for w in warnings)


def test_a_fitting_machine_gets_no_warnings():
    from config import Settings
    from machine import warnings_for

    fit = fits(free_disk_gb=200.0, total_ram_gb=32.0)

    assert warnings_for(fit, Settings(vision_enabled=True, vision_model="llava")) == []


def test_the_endpoint_includes_the_warnings_list():
    body = TestClient(create_app(Settings(knowledge_path="knowledge.json"))).get("/machine").json()

    assert isinstance(body["warnings"], list)


# --- settings that fit, ready to copy --------------------------------------


def test_a_small_machine_is_told_to_leave_vision_off():
    from machine import suggested_env

    settings = suggested_env(fits(free_disk_gb=6.0, total_ram_gb=4.0))

    assert settings["VISION_ENABLED"] == "false"
    assert settings["AI_MODEL"] in {"qwen2.5:0.5b", "qwen2.5:1.5b"}


def test_a_big_machine_is_told_it_can_use_vision():
    from machine import suggested_env

    settings = suggested_env(fits(free_disk_gb=200.0, total_ram_gb=32.0))

    assert settings["VISION_ENABLED"] == "true"
    assert settings["AI_MODEL"] == "qwen3.5:4b"


def test_the_endpoint_includes_the_suggested_settings():
    body = TestClient(create_app(Settings(knowledge_path="knowledge.json"))).get("/machine").json()

    assert set(body["suggested_env"]) == {"AI_MODEL", "VISION_ENABLED"}
