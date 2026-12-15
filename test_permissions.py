import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from permissions import (
    ActionStatus,
    PermissionDeniedError,
    PermissionGate,
    UnknownActionError,
)


# --- gate behaviour --------------------------------------------------------


def test_a_new_action_is_pending_and_executes_nothing():
    gate = PermissionGate()
    request = gate.request_action("save_note", "Save a note", {"text": "hi"})

    assert request.status is ActionStatus.PENDING
    assert request.result is None
    assert gate.list_pending() == [request]


def test_approval_runs_the_registered_handler():
    gate = PermissionGate()
    calls: list[dict] = []
    gate.register_handler("save_note", lambda payload: calls.append(payload) or "ok")
    request = gate.request_action("save_note", "Save a note", {"text": "hi"})

    executed = gate.approve_and_execute(request.action_id)

    assert calls == [{"text": "hi"}]
    assert executed.status is ActionStatus.EXECUTED
    assert executed.result == "ok"


def test_a_handler_runs_only_once():
    gate = PermissionGate()
    calls: list[dict] = []
    gate.register_handler("save_note", lambda payload: calls.append(payload) or "ok")
    request = gate.request_action("save_note", "Save a note", {})

    gate.approve_and_execute(request.action_id)
    gate.approve_and_execute(request.action_id)

    assert len(calls) == 1


def test_an_unregistered_action_type_does_not_execute():
    gate = PermissionGate()
    request = gate.request_action("send_money", "Send money", {"amount": 10})

    with pytest.raises(PermissionDeniedError, match="No handler"):
        gate.approve_and_execute(request.action_id)


def test_a_rejected_action_cannot_be_approved():
    gate = PermissionGate()
    gate.register_handler("save_note", lambda payload: "ok")
    request = gate.request_action("save_note", "Save a note", {})

    gate.reject_action(request.action_id)

    with pytest.raises(PermissionDeniedError):
        gate.approve_and_execute(request.action_id)


def test_an_executed_action_cannot_be_rejected():
    gate = PermissionGate()
    gate.register_handler("save_note", lambda payload: "ok")
    request = gate.request_action("save_note", "Save a note", {})
    gate.approve_and_execute(request.action_id)

    with pytest.raises(PermissionDeniedError):
        gate.reject_action(request.action_id)


def test_unknown_action_id_raises():
    gate = PermissionGate()

    with pytest.raises(UnknownActionError):
        gate.get_request("nope")


def test_pending_list_drops_resolved_actions():
    gate = PermissionGate()
    gate.register_handler("save_note", lambda payload: "ok")
    first = gate.request_action("save_note", "one", {})
    second = gate.request_action("save_note", "two", {})

    gate.approve_and_execute(first.action_id)
    gate.reject_action(second.action_id)

    assert gate.list_pending() == []


# --- HTTP endpoints --------------------------------------------------------


def test_action_flow_over_http():
    app = create_app(Settings())
    app.state.permissions.register_handler("save_note", lambda payload: {"saved": True})
    client = TestClient(app)

    created = client.post(
        "/actions",
        json={"action_type": "save_note", "description": "Save a note"},
    )
    assert created.status_code == 201
    action_id = created.json()["action_id"]
    assert created.json()["status"] == "pending"

    assert [a["action_id"] for a in client.get("/actions/pending").json()] == [action_id]

    approved = client.post(f"/actions/{action_id}/approve")

    assert approved.status_code == 200
    assert approved.json()["status"] == "executed"
    assert approved.json()["result"] == {"saved": True}


def test_approving_an_unhandled_action_returns_403():
    client = TestClient(create_app(Settings()))
    action_id = client.post(
        "/actions",
        json={"action_type": "send_money", "description": "Send money"},
    ).json()["action_id"]

    response = client.post(f"/actions/{action_id}/approve")

    assert response.status_code == 403
    assert "No handler" in response.json()["detail"]


def test_rejecting_an_action_over_http():
    client = TestClient(create_app(Settings()))
    action_id = client.post(
        "/actions",
        json={"action_type": "save_note", "description": "Save a note"},
    ).json()["action_id"]

    rejected = client.post(f"/actions/{action_id}/reject")

    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"


def test_unknown_action_returns_404():
    client = TestClient(create_app(Settings()))

    assert client.post("/actions/unknown/approve").status_code == 404
    assert client.post("/actions/unknown/reject").status_code == 404


# --- client key ------------------------------------------------------------


def test_client_key_is_not_required_by_default():
    client = TestClient(create_app(Settings()))

    assert client.post("/chat", json={"message": "hello"}).status_code == 200


def test_client_key_is_enforced_when_configured():
    client = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert client.post("/chat", json={"message": "hello"}).status_code == 401
    assert client.post(
        "/chat",
        json={"message": "hello"},
        headers={"X-Tazvera-Key": "wrong"},
    ).status_code == 401
    assert client.post(
        "/chat",
        json={"message": "hello"},
        headers={"X-Tazvera-Key": "s3cret"},
    ).status_code == 200


def test_client_key_protects_memory_and_actions():
    client = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert client.get("/memory").status_code == 401
    assert client.get("/actions/pending").status_code == 401


def test_client_key_is_not_leaked_in_responses():
    client = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert "s3cret" not in client.get("/health").text
