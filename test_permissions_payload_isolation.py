"""Nested payload isolation tests for the permission gate."""

from permissions import PermissionGate


def test_nested_caller_mutations_do_not_change_approval_payload():
    gate = PermissionGate()
    nested = {
        "transfer": {"amount": 12, "metadata": {"memo": "rent"}},
        "recipients": [{"address": "0xabc", "tags": ["trusted"]}],
    }
    request = gate.request_action("transfer", "Transfer with metadata", nested)

    nested["transfer"]["amount"] = 999
    nested["transfer"]["metadata"]["memo"] = "changed"
    nested["recipients"][0]["tags"].append("attacker-added")

    assert request.payload == {
        "transfer": {"amount": 12, "metadata": {"memo": "rent"}},
        "recipients": [{"address": "0xabc", "tags": ["trusted"]}],
    }


def test_handler_nested_mutations_do_not_change_stored_request():
    gate = PermissionGate()
    request = gate.request_action(
        "update", "Update nested configuration",
        {"settings": {"limits": [1, 2], "labels": {"mode": "safe"}}},
    )

    def handler(payload):
        payload["settings"]["limits"].append(3)
        payload["settings"]["labels"]["mode"] = "unsafe"
        return "updated"

    gate.register_handler("update", handler)
    result = gate.approve_and_execute(request.action_id)

    assert result.result == "updated"
    assert request.payload == {
        "settings": {"limits": [1, 2], "labels": {"mode": "safe"}}
    }


def test_multiple_nested_container_types_are_isolated():
    gate = PermissionGate()
    payload = {
        "items": [{"id": 1}, {"id": 2}],
        "flags": {"enabled": True, "scopes": {"read", "write"}},
        "history": ("created", {"by": "owner"}),
    }
    request = gate.request_action("inspect", "Inspect nested data", payload)
    payload["items"][0]["id"] = 100
    payload["flags"]["scopes"].add("admin")
    payload["history"][1]["by"] = "attacker"

    assert request.payload["items"][0]["id"] == 1
    assert request.payload["flags"]["scopes"] == {"read", "write"}
    assert request.payload["history"][1]["by"] == "owner"


def test_handler_receives_independent_nested_payload_on_each_execution_path():
    gate = PermissionGate()
    seen = []

    def handler(payload):
        payload["nested"]["values"].append(len(seen))
        seen.append(payload["nested"]["values"][:])
        return len(seen)

    gate.register_handler("collect", handler)
    request = gate.request_action("collect", "Collect without mutation", {
        "nested": {"values": ["original"]}
    })

    first = gate.approve_and_execute(request.action_id)
    second = gate.approve_and_execute(request.action_id)

    assert first is second
    assert seen == [["original", 0]]
    assert request.payload == {"nested": {"values": ["original"]}}
