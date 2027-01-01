from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
import pytest
from permissions import ActionStatus, PermissionDeniedError, PermissionGate, UnknownActionError

def test_payload_is_copied_when_request_is_created():
    gate = PermissionGate()
    payload = {"nested": {"value": 1}}
    request = gate.request_action("store", "Store data", payload)
    payload["nested"]["value"] = 9
    assert request.payload["nested"]["value"] == 1

def test_handler_receives_a_copy_of_payload():
    gate = PermissionGate()
    observed = []
    gate.register_handler("store", lambda value: observed.append(value) or value)
    request = gate.request_action("store", "Store data", {"nested": [1]})
    gate.approve_and_execute(request.action_id)
    observed[0]["nested"].append(2)
    assert request.payload == {"nested": [1]}

def test_concurrent_approvals_execute_handler_once():
    gate = PermissionGate()
    calls = []
    lock = Lock()
    gate.register_handler("run", lambda payload: (lock.acquire(), calls.append(1), lock.release(), "ok")[-1])
    request = gate.request_action("run", "run once")
    barrier = Barrier(12)
    def approve(_):
        barrier.wait(timeout=5)
        return gate.approve_and_execute(request.action_id)
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(approve, range(12)))
    assert len(calls) == 1
    assert all(result.status is ActionStatus.EXECUTED for result in results)

def test_handler_failure_is_terminal_and_not_retried():
    gate = PermissionGate()
    calls = []
    def fail(payload):
        calls.append(payload)
        raise RuntimeError("private exception detail")
    gate.register_handler("run", fail)
    request = gate.request_action("run", "run")
    with pytest.raises(RuntimeError):
        gate.approve_and_execute(request.action_id)
    assert request.status is ActionStatus.FAILED
    assert request.error == "Handler failed; outcome may be unknown."
    with pytest.raises(PermissionDeniedError, match="retry"):
        gate.approve_and_execute(request.action_id)
    assert len(calls) == 1

def test_failed_handler_error_does_not_store_exception_text():
    gate = PermissionGate()
    gate.register_handler("run", lambda _: (_ for _ in ()).throw(RuntimeError("token-secret")))
    request = gate.request_action("run", "run")
    with pytest.raises(RuntimeError):
        gate.approve_and_execute(request.action_id)
    assert "token-secret" not in str(request.error)

def test_reject_racing_approval_has_one_terminal_outcome():
    gate = PermissionGate()
    gate.register_handler("run", lambda _: "done")
    request = gate.request_action("run", "run")
    barrier = Barrier(2)
    def approve():
        barrier.wait(timeout=5)
        try:
            return gate.approve_and_execute(request.action_id).status
        except PermissionDeniedError:
            return request.status
    def reject():
        barrier.wait(timeout=5)
        try:
            return gate.reject_action(request.action_id).status
        except PermissionDeniedError:
            return request.status
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = list(pool.map(lambda f: f(), [approve, reject]))
    assert request.status in (ActionStatus.EXECUTED, ActionStatus.REJECTED)
    assert a in (ActionStatus.EXECUTED, ActionStatus.REJECTED)
    assert b in (ActionStatus.EXECUTED, ActionStatus.REJECTED)

def test_unknown_action_has_stable_error_type():
    with pytest.raises(UnknownActionError):
        PermissionGate().approve_and_execute("not-found")

@pytest.mark.parametrize("action_type", ["", " ", "\n", "\t", None, 1, [], {}])
def test_invalid_action_type_is_refused(action_type):
    with pytest.raises(ValueError):
        PermissionGate().request_action(action_type, "description")

@pytest.mark.parametrize("description", ["", " ", "\n", "\t", None, 1, [], {}])
def test_invalid_description_is_refused(description):
    with pytest.raises(ValueError):
        PermissionGate().request_action("valid", description)

@pytest.mark.parametrize("payload", [[], "text", 1, True, "{}", object()])
def test_non_mapping_payload_is_refused(payload):
    with pytest.raises(TypeError):
        PermissionGate().request_action("valid", "description", payload)

@pytest.mark.parametrize("action_type,handler", [("", lambda _: None), (" ", lambda _: None), ("x", None), ("x", 1)])
def test_handler_registration_validates_inputs(action_type, handler):
    with pytest.raises((ValueError, TypeError)):
        PermissionGate().register_handler(action_type, handler)

def test_pending_list_isolated_from_terminal_requests():
    gate = PermissionGate()
    gate.register_handler("run", lambda _: True)
    first = gate.request_action("run", "one")
    second = gate.request_action("run", "two")
    gate.approve_and_execute(first.action_id)
    assert [x.action_id for x in gate.list_pending()] == [second.action_id]

def test_repeated_rejection_is_idempotent():
    gate = PermissionGate()
    request = gate.request_action("run", "run")
    assert gate.reject_action(request.action_id).status is ActionStatus.REJECTED
    assert gate.reject_action(request.action_id).status is ActionStatus.REJECTED

def test_rejected_action_never_runs_handler():
    gate = PermissionGate()
    calls = []
    gate.register_handler("run", lambda _: calls.append(1))
    request = gate.request_action("run", "run")
    gate.reject_action(request.action_id)
    with pytest.raises(PermissionDeniedError):
        gate.approve_and_execute(request.action_id)
    assert calls == []
