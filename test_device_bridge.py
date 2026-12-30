from fastapi.testclient import TestClient

from config import Settings
from device_bridge import DEVICE_ACTION_TYPE, DeviceBridgeError, DeviceQueue
from main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings()))


# --- the queue -------------------------------------------------------------


def test_a_new_queue_is_empty():
    assert DeviceQueue().pending() == []


def test_a_queued_command_waits():
    queue = DeviceQueue()
    queue.enqueue("abc", "walk_forward", {"steps": 2})

    assert [c.command_id for c in queue.pending()] == ["abc"]


def test_a_command_can_only_be_delivered_once():
    queue = DeviceQueue()
    queue.enqueue("abc", "walk_forward", {})
    queue.deliver("abc")

    assert queue.pending() == []
    try:
        queue.deliver("abc")
    except DeviceBridgeError:
        return
    raise AssertionError("a delivered command must not be delivered twice")


def test_a_command_needs_a_name():
    try:
        DeviceQueue().enqueue("abc", "", {})
    except DeviceBridgeError:
        return
    raise AssertionError("an unnamed command must be refused")


# --- through the permission gate -------------------------------------------


def test_nothing_reaches_a_device_before_approval():
    api = client()

    action = api.post(
        "/actions",
        json={
            "action_type": DEVICE_ACTION_TYPE,
            "description": "Open the chat page",
            "payload": {"name": "open_page", "page": "/ui"},
        },
    ).json()

    assert api.get("/device/commands").json()["count"] == 0

    api.post(f"/actions/{action['action_id']}/approve")

    commands = api.get("/device/commands").json()
    assert commands["count"] == 1
    assert commands["commands"][0]["name"] == "open_page"
    assert commands["commands"][0]["payload"]["page"] == "/ui"


def test_a_rejected_command_never_reaches_a_device():
    api = client()

    action = api.post(
        "/actions",
        json={
            "action_type": DEVICE_ACTION_TYPE,
            "description": "Open the face",
            "payload": {"name": "open_page", "page": "/face"},
        },
    ).json()

    api.post(f"/actions/{action['action_id']}/reject")

    assert api.get("/device/commands").json()["count"] == 0


def test_a_delivered_command_disappears_from_the_queue():
    api = client()
    action = api.post(
        "/actions",
        json={
            "action_type": DEVICE_ACTION_TYPE,
            "description": "Set the face to idle",
            "payload": {"name": "set_avatar_state", "state": "idle"},
        },
    ).json()
    api.post(f"/actions/{action['action_id']}/approve")

    command_id = api.get("/device/commands").json()["commands"][0]["command_id"]

    assert api.post(f"/device/commands/{command_id}/deliver").status_code == 200
    assert api.get("/device/commands").json()["count"] == 0
    assert api.post(f"/device/commands/{command_id}/deliver").status_code == 404


def test_the_queue_can_be_cleared():
    api = client()
    action = api.post(
        "/actions",
        json={
            "action_type": DEVICE_ACTION_TYPE,
            "description": "Set the face to idle",
            "payload": {"name": "set_avatar_state", "state": "idle"},
        },
    ).json()
    api.post(f"/actions/{action['action_id']}/approve")

    assert api.delete("/device/commands").json()["cleared"] == 1
    assert api.get("/device/commands").json()["count"] == 0


def test_the_device_endpoints_need_the_client_key():
    locked = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert locked.get("/device/commands").status_code == 401
    assert locked.delete("/device/commands").status_code == 401


def test_duplicate_command_ids_are_refused():
    queue = DeviceQueue()
    queue.enqueue("same-id", "open_page", {"page": "/ui"})
    try:
        queue.enqueue("same-id", "open_page", {"page": "/face"})
    except DeviceBridgeError:
        pass
    else:
        raise AssertionError("duplicate command ids must be refused")
    assert len(queue.pending()) == 1


def test_non_object_command_payload_is_refused():
    try:
        DeviceQueue().enqueue("abc", "open_page", ["not", "an", "object"])
    except DeviceBridgeError:
        return
    raise AssertionError("non-object payload must be refused")
