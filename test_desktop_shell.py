"""Desktop companion shell: local window + permission-gated device actions only."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from device_actions import ALLOWED_ACTIONS, ALLOWED_PAGES, ActionRefused, run_action
from main import create_app


def _cmd(name, **payload):
    return type("C", (), {"command_id": "1", "name": name, "payload": payload})()


def client() -> TestClient:
    return TestClient(create_app(Settings(knowledge_path="knowledge.json")))


def test_say_is_an_allowed_action_name():
    assert "say" in ALLOWED_ACTIONS
    assert "focus_composer" in ALLOWED_ACTIONS


def test_desktop_is_a_served_page():
    assert "/desktop" in ALLOWED_PAGES
    result = run_action(_cmd("open_page", page="/desktop"))
    assert result.executed is True
    assert result.result["open"] == "/desktop"


def test_focus_composer_is_safe_and_local():
    result = run_action(_cmd("focus_composer"))
    assert result.executed is True
    assert result.result["focus"] == "composer"


def test_desktop_page_is_served():
    response = client().get("/desktop")
    assert response.status_code == 200
    body = response.text
    assert "Tazvera Desktop" in body
    assert "/device/commands" in body
    assert "/face?embed=1" in body
    assert "no OS shell" in body


def test_desktop_poller_executes_via_bridge_path():
    body = client().get("/desktop").text
    assert "/device/commands/" in body
    assert "execute" in body


def test_shell_still_refuses_os_control():
    with pytest.raises(ActionRefused):
        run_action(_cmd("run_shell", cmd="rm -rf /"))


def test_desktop_shell_has_responsive_brand_tokens_and_accessible_status():
    body = client().get("/desktop").text
    assert "--panel-raised: #132a20" in body
    assert "@media (max-width: 560px)" in body
    assert 'id="status" role="status" aria-live="polite"' in body
    assert 'id="pollPill" class="pill" role="status" aria-live="polite"' in body


def test_desktop_shell_supports_reduced_motion_and_short_landscape_screens():
    body = client().get("/desktop").text
    assert "@media (max-height: 560px)" in body
    assert "prefers-reduced-motion: reduce" in body


def test_notify_is_allowed_and_requires_a_body():
    assert "notify" in ALLOWED_ACTIONS
    result = run_action(_cmd("notify", title="Hi", body="Companion is ready"))
    assert result.executed is True
    assert result.result["body"] == "Companion is ready"
    with pytest.raises(ActionRefused):
        run_action(_cmd("notify", title="Empty"))


def test_desktop_page_mentions_notifications():
    body = client().get("/desktop").text
    assert "notifyBtn" in body
    assert "showLocalNotification" in body
    assert "Notification.requestPermission" in body
