"""Concurrency and failure tests for the permission gate.

These tests exercise the same gate instance from multiple threads. They do
not claim cross-process or durable exactly-once execution; the gate is
intentionally in-memory and process-local.
"""

from concurrent.futures import ThreadPoolExecutor
import threading
import time

import pytest

from permissions import (
    ActionStatus,
    PermissionDeniedError,
    PermissionGate,
)


def _race_calls(callables):
    """Start every callable together and return its result or exception."""
    ready = threading.Barrier(len(callables))

    def run(callable_):
        ready.wait(timeout=3)
        try:
            return callable_()
        except Exception as error:
            return error

    with ThreadPoolExecutor(max_workers=len(callables)) as pool:
        futures = [pool.submit(run, callable_) for callable_ in callables]
        return [future.result(timeout=5) for future in futures]


def test_concurrent_approvals_execute_handler_once():
    gate = PermissionGate()
    calls = []
    calls_lock = threading.Lock()

    def handler(payload):
        with calls_lock:
            calls.append(payload)
        time.sleep(0.02)
        return {"saved": payload["value"]}

    gate.register_handler("save", handler)
    request = gate.request_action("save", "Save one value", {"value": 7})
    results = _race_calls(
        [lambda: gate.approve_and_execute(request.action_id) for _ in range(16)]
    )

    assert len(calls) == 1
    assert all(result.status is ActionStatus.EXECUTED for result in results)
    assert all(result.result == {"saved": 7} for result in results)
    assert gate.get_request(request.action_id).status is ActionStatus.EXECUTED


def test_concurrent_approval_and_rejection_have_one_winner():
    gate = PermissionGate()
    calls = []
    gate.register_handler("write", lambda payload: calls.append(payload) or "done")
    request = gate.request_action("write", "Write once", {"id": 3})

    results = _race_calls(
        [
            lambda: gate.approve_and_execute(request.action_id),
            lambda: gate.reject_action(request.action_id),
        ]
    )

    final = gate.get_request(request.action_id)
    assert final.status in (ActionStatus.EXECUTED, ActionStatus.REJECTED)
    assert len(calls) <= 1
    if final.status is ActionStatus.EXECUTED:
        assert calls == [{"id": 3}]
        assert sum(not isinstance(item, Exception) for item in results) == 2
    else:
        assert calls == []
        assert sum(isinstance(item, PermissionDeniedError) for item in results) == 1


def test_handler_failure_is_terminal_and_never_retried():
    gate = PermissionGate()
    calls = []

    def handler(_payload):
        calls.append("called")
        raise RuntimeError("provider token=do-not-leak")

    gate.register_handler("external", handler)
    request = gate.request_action("external", "Call external service")

    with pytest.raises(RuntimeError):
        gate.approve_and_execute(request.action_id)

    failed = gate.get_request(request.action_id)
    assert failed.status is ActionStatus.FAILED
    assert failed.result is None
    assert failed.error == "Handler failed; outcome may be unknown."
    assert "do-not-leak" not in str(failed.model_dump())

    with pytest.raises(PermissionDeniedError, match="retry is blocked"):
        gate.approve_and_execute(request.action_id)

    assert calls == ["called"]


def test_handler_receives_a_copy_of_the_request_payload():
    gate = PermissionGate()
    received = []

    def handler(payload):
        payload["changed"] = True
        received.append(payload)
        return "ok"

    gate.register_handler("mutate", handler)
    request = gate.request_action("mutate", "Do not mutate stored request", {"safe": 1})

    gate.approve_and_execute(request.action_id)

    assert received == [{"safe": 1, "changed": True}]
    assert request.payload == {"safe": 1}


@pytest.mark.parametrize("bad_type", ["", "   ", None, 12])
def test_register_handler_rejects_invalid_action_type(bad_type):
    gate = PermissionGate()

    with pytest.raises(ValueError):
        gate.register_handler(bad_type, lambda _payload: None)


def test_register_handler_rejects_non_callable_handler():
    gate = PermissionGate()

    with pytest.raises(TypeError, match="callable"):
        gate.register_handler("save", "not a function")


@pytest.mark.parametrize("payload", ["text", 4, ["item"], True])
def test_request_rejects_non_dictionary_payload(payload):
    gate = PermissionGate()

    with pytest.raises(TypeError, match="dictionary"):
        gate.request_action("save", "Save data", payload)


def test_request_copies_payload_so_caller_cannot_change_approval_data():
    gate = PermissionGate()
    original = {"amount": 25}
    request = gate.request_action("transfer", "Transfer request", original)
    original["amount"] = 999

    assert request.payload == {"amount": 25}


def test_failed_action_is_not_listed_as_pending():
    gate = PermissionGate()
    gate.register_handler("broken", lambda _payload: (_ for _ in ()).throw(ValueError()))
    request = gate.request_action("broken", "Fail safely")

    with pytest.raises(ValueError):
        gate.approve_and_execute(request.action_id)

    assert request not in gate.list_pending()


def test_rejected_action_is_terminal_even_under_repeated_approval():
    gate = PermissionGate()
    calls = []
    gate.register_handler("write", lambda payload: calls.append(payload))
    request = gate.request_action("write", "Reject me")
    gate.reject_action(request.action_id)

    for _ in range(3):
        with pytest.raises(PermissionDeniedError, match="rejected"):
            gate.approve_and_execute(request.action_id)

    assert calls == []
    assert request.status is ActionStatus.REJECTED


def test_executed_action_cannot_be_rejected_after_concurrent_approval():
    gate = PermissionGate()
    gate.register_handler("write", lambda _payload: "ok")
    request = gate.request_action("write", "Execute first")
    gate.approve_and_execute(request.action_id)

    with pytest.raises(PermissionDeniedError, match="executed"):
        gate.reject_action(request.action_id)


def test_pending_snapshot_does_not_include_resolved_requests():
    gate = PermissionGate()
    gate.register_handler("save", lambda _payload: "ok")
    first = gate.request_action("save", "First")
    second = gate.request_action("save", "Second")

    gate.approve_and_execute(first.action_id)
    gate.reject_action(second.action_id)

    assert gate.list_pending() == []


def test_handler_exception_does_not_change_another_requests_state():
    gate = PermissionGate()
    gate.register_handler("broken", lambda _payload: 1 / 0)
    gate.register_handler("good", lambda _payload: "ok")
    broken = gate.request_action("broken", "Broken action")
    good = gate.request_action("good", "Good action")

    with pytest.raises(ZeroDivisionError):
        gate.approve_and_execute(broken.action_id)

    assert gate.approve_and_execute(good.action_id).result == "ok"
    assert broken.status is ActionStatus.FAILED
    assert good.status is ActionStatus.EXECUTED


def test_rejecting_failed_action_is_refused():
    gate = PermissionGate()
    gate.register_handler("broken", lambda _payload: (_ for _ in ()).throw(ValueError()))
    request = gate.request_action("broken", "May have side effects")

    with pytest.raises(ValueError):
        gate.approve_and_execute(request.action_id)

    with pytest.raises(PermissionDeniedError, match="failed"):
        gate.reject_action(request.action_id)


def test_approval_returns_the_same_completed_result_for_repeated_calls():
    gate = PermissionGate()
    calls = []
    gate.register_handler("once", lambda _payload: calls.append(1) or {"id": "result"})
    request = gate.request_action("once", "One execution")

    first = gate.approve_and_execute(request.action_id)
    second = gate.approve_and_execute(request.action_id)

    assert first is second
    assert second.result == {"id": "result"}
    assert calls == [1]


def test_empty_action_description_is_rejected():
    gate = PermissionGate()

    with pytest.raises(ValueError, match="description"):
        gate.request_action("save", "  ")


def test_empty_action_type_is_rejected():
    gate = PermissionGate()

    with pytest.raises(ValueError, match="action_type"):
        gate.request_action(" ", "Description")
