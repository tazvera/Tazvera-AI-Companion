"""Part 55: nothing leaves the machine without an approval first."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from device_actions import ActionRefused, run_action
from device_bridge import DeviceCommand
from main import create_app
from permissions import ActionStatus


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_a_requested_device_action_queues_nothing_until_it_is_approved(tmp_path):
    api = client(tmp_path)
    gate = api.app.state.permissions

    request = gate.request_action(
        "device_command", "Open the wallet page", {"name": "open_page", "page": "/ui"}
    )

    assert request.status is ActionStatus.PENDING
    assert api.get("/device/commands").json()["commands"] == []


def test_approval_is_what_puts_it_in_the_queue(tmp_path):
    api = client(tmp_path)
    gate = api.app.state.permissions
    request = gate.request_action(
        "device_command", "Open the wallet page", {"name": "open_page", "page": "/ui"}
    )

    gate.approve_and_execute(request.action_id)

    queued = api.get("/device/commands").json()["commands"]
    assert [command["name"] for command in queued] == ["open_page"]


def test_an_approved_command_runs_once(tmp_path):
    api = client(tmp_path)
    gate = api.app.state.permissions
    request = gate.request_action(
        "device_command", "Open the wallet page", {"name": "open_page", "page": "/ui"}
    )
    gate.approve_and_execute(request.action_id)
    command_id = api.get("/device/commands").json()["commands"][0]["command_id"]

    first = api.post(f"/device/commands/{command_id}/execute")
    second = api.post(f"/device/commands/{command_id}/execute")

    assert first.status_code == 200
    assert first.json()["executed"] is True
    assert second.status_code == 404


def test_an_unknown_command_cannot_be_executed(tmp_path):
    response = client(tmp_path).post("/device/commands/not-a-command/execute")

    assert response.status_code == 404


def test_an_action_outside_the_list_is_refused():
    command = DeviceCommand(
        command_id="x", name="delete_files", payload={"path": "/"}, queued_at=""
    )

    with pytest.raises(ActionRefused):
        run_action(command)
