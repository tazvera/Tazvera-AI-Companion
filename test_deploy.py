"""The container carries no data and no model; the docs say what it needs."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_the_image_does_not_carry_personal_data():
    ignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")

    for pattern in ("*.db", "knowledge.json", "static/avatar3d/models/"):
        assert pattern in ignore


def test_the_container_exposes_the_api():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "EXPOSE 8000" in dockerfile
    assert "uvicorn" in dockerfile
    assert "/health" in dockerfile


def test_data_lives_on_a_volume():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert 'VOLUME ["/data"]' in dockerfile
    assert "MEMORY_DB_PATH=/data/tazvera_memory.db" in dockerfile


def test_the_deploy_guide_names_the_required_settings():
    guide = (ROOT / "docs" / "DEPLOY.md").read_text(encoding="utf-8")

    for name in ("AUTH_REQUIRED", "AUTH_PASSWORD_HASH", "AUTH_SESSION_SECRET", "CLIENT_API_KEY"):
        assert name in guide
    assert "TLS" in guide
