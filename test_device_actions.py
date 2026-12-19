"""Approved commands may open a page, set the face, or speak. Nothing else."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from device_actions import ActionRefused, run_action
from device_bridge import DeviceCommand
from main import create_app


def command(name: str, **payload) -> DeviceCommand:
    return DeviceCommand(
        command_id="c1",
        name=name,
        payload=payload,
        queued_at="2026-12-19T00:00:00+00:00",
    )


# --- the executor ----------------------------------------------------------


def test_a_served_page_can_be_opened():
    result = run_action(command("open_page", page="/ui"))

    assert result.executed is True
    assert result.result["open"] == "/ui"


def test_a_page_this_machine_does_not_serve_is_refused():
    with pytest.raises(ActionRefused):
        run_action(command("open_page", page="https://example.com"))


def test_the_avatar_state_is_limited_to_known_states():
    assert run_action(command("set_avatar_state", state="thinking")).result["avatar_state"] == "thinking"

    with pytest.raises(ActionRefused):
        run_action(command("set_avatar_state", state="meltdown"))


def test_saying_something_needs_something_to_say():
    assert run_action(command("say", text="नमस्कार")).result["say"] == "नमस्कार"

    with pytest.raises(ActionRefused):
        run_action(command("say", text="   "))


def test_an_unknown_action_is_named_in_the_refusal():
    with pytest.raises(ActionRefused) as caught:
        run_action(command("delete_files", path="/"))

    assert "delete_files" in str(caught.value)
    assert "open a page" in str(caught.value)


# --- through the API -------------------------------------------------------


def api() -> TestClient:
    return TestClient(create_app(Settings(knowledge_path="knowledge.json")))


def queue(client: TestClient, command_id: str, name: str, **payload) -> None:
    """Commands only reach the queue through the permission gate, so queue here."""
    client.app.state.devices.enqueue(command_id=command_id, name=name, payload=payload)


def test_an_approved_command_can_be_executed_once():
    client = api()
    queue(client, "abc", "open_page", page="/ui")

    first = client.post("/device/commands/abc/execute")
    second = client.post("/device/commands/abc/execute")

    assert first.status_code == 200
    assert first.json()["executed"] is True
    assert second.status_code == 404, "a command cannot be replayed"


def test_an_unknown_command_is_a_404():
    assert api().post("/device/commands/nope/execute").status_code == 404


def test_a_dangerous_action_is_refused_with_a_reason():
    client = api()
    queue(client, "bad", "format_disk")

    response = client.post("/device/commands/bad/execute")

    assert response.status_code == 422
    assert "format_disk" in response.json()["detail"]
