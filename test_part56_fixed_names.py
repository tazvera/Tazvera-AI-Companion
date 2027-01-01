"""Part 56: a command name comes from a fixed list, never from the model."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from device_actions import ALLOWED_ACTIONS, ActionRefused
from main import create_app
from permissions import ActionStatus


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_list_is_small_and_fixed():
    assert ALLOWED_ACTIONS == frozenset(
        {"open_page", "set_avatar_state", "say", "focus_composer", "notify"}
    )


def test_an_invented_name_never_reaches_the_queue(tmp_path):
    api = client(tmp_path)
    gate = api.app.state.permissions
    request = gate.request_action(
        "device_command", "Do something else", {"name": "run_shell", "command": "ls"}
    )

    with pytest.raises(ActionRefused):
        gate.approve_and_execute(request.action_id)

    assert api.get("/device/commands").json()["commands"] == []


def test_a_fixed_name_still_works(tmp_path):
    api = client(tmp_path)
    gate = api.app.state.permissions
    request = gate.request_action(
        "device_command", "Show the face", {"name": "set_avatar_state", "state": "idle"}
    )

    gate.approve_and_execute(request.action_id)

    queued = api.get("/device/commands").json()["commands"]
    assert [command["name"] for command in queued] == ["set_avatar_state"]


def test_the_refusal_is_recorded_not_hidden(tmp_path):
    api = client(tmp_path)
    gate = api.app.state.permissions
    request = gate.request_action(
        "device_command", "Do something else", {"name": "rm -rf", "path": "/"}
    )

    with pytest.raises(ActionRefused):
        gate.approve_and_execute(request.action_id)

    assert gate.get_request(request.action_id).status is not ActionStatus.EXECUTED
