"""Permission gate: nothing sensitive runs without an explicit approval.

Ported from the v0.2.0 archive, trimmed to the parts that hold up:

- An action is created in ``pending`` state and does nothing until approved.
- Approval is serialized so concurrent requests cannot execute one handler twice.
- A failed handler is terminal: its outcome may be uncertain, so it is never
  automatically retried and risk a duplicate external side effect.
- A rejected action can never be approved afterwards.

State lives in process memory on purpose: a restart drops every pending
request, which is the safe direction for an approval queue.
"""

import copy
import threading
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


class ActionRequest(BaseModel):
    action_id: str
    action_type: str
    description: str
    payload: dict[str, Any] = Field(default_factory=dict)
    status: ActionStatus = ActionStatus.PENDING
    created_at: str
    result: Any | None = None
    error: str | None = None


class PermissionDeniedError(Exception):
    """Raised when an action is triggered without approval."""


class UnknownActionError(KeyError):
    """Raised when an action id does not exist."""


ActionHandler = Callable[[dict[str, Any]], Any]


class PermissionGate:
    """Thread-safe two-step request/approve execution gate.

    One re-entrant lock protects both the request state and handler registry.
    The handler runs while the lock is held: this intentionally serializes
    approvals and rejects. It provides at-most-once execution within this
    process, including when two HTTP workers call the gate concurrently.
    Handlers should therefore be short and must not wait for another thread
    that needs this gate.
    """

    def __init__(self) -> None:
        self._requests: dict[str, ActionRequest] = {}
        self._handlers: dict[str, ActionHandler] = {}
        self._lock = threading.RLock()

    def register_handler(self, action_type: str, handler: ActionHandler) -> None:
        """Register what an approved action of this type actually does."""
        if not isinstance(action_type, str) or not action_type.strip():
            raise ValueError("action_type must be a non-empty string.")
        if not callable(handler):
            raise TypeError("handler must be callable.")
        with self._lock:
            self._handlers[action_type] = handler

    def request_action(
        self,
        action_type: str,
        description: str,
        payload: dict[str, Any] | None = None,
    ) -> ActionRequest:
        if not isinstance(action_type, str) or not action_type.strip():
            raise ValueError("action_type must be a non-empty string.")
        if not isinstance(description, str) or not description.strip():
            raise ValueError("description must be a non-empty string.")
        if payload is not None and not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary.")
        request = ActionRequest(
            action_id=str(uuid.uuid4()),
            action_type=action_type,
            description=description,
            payload=copy.deepcopy(payload) if payload is not None else {},
            status=ActionStatus.PENDING,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            self._requests[request.action_id] = request
        return request

    def get_request(self, action_id: str) -> ActionRequest:
        with self._lock:
            try:
                return self._requests[action_id]
            except KeyError:
                raise UnknownActionError(f"Action {action_id} not found.") from None

    def list_pending(self) -> list[ActionRequest]:
        with self._lock:
            return [
                request
                for request in self._requests.values()
                if request.status is ActionStatus.PENDING
            ]

    def approve_and_execute(self, action_id: str) -> ActionRequest:
        """Run the action at most once, and only after approval."""
        with self._lock:
            request = self.get_request(action_id)

            if request.status is ActionStatus.REJECTED:
                raise PermissionDeniedError("A rejected action cannot be executed.")

            if request.status is ActionStatus.FAILED:
                raise PermissionDeniedError(
                    "This action failed previously; automatic retry is blocked."
                )

            if request.status is ActionStatus.EXECUTED:
                return request

            if request.status is not ActionStatus.PENDING:
                raise PermissionDeniedError(
                    f"Action cannot be executed from {request.status.value!r}."
                )

            handler = self._handlers.get(request.action_type)
            if handler is None:
                request.status = ActionStatus.REJECTED
                raise PermissionDeniedError(
                    f"No handler is registered for action type "
                    f"{request.action_type!r}; nothing was executed."
                )

            request.status = ActionStatus.APPROVED
            try:
                request.result = handler(copy.deepcopy(request.payload))
            except Exception:
                # The handler may have performed an external side effect before
                # raising. Do not expose exception text or run it a second time.
                request.status = ActionStatus.FAILED
                request.error = "Handler failed; outcome may be unknown."
                raise

            request.status = ActionStatus.EXECUTED
            return request

    def reject_action(self, action_id: str) -> ActionRequest:
        with self._lock:
            request = self.get_request(action_id)

            if request.status is ActionStatus.EXECUTED:
                raise PermissionDeniedError("An executed action cannot be rejected.")

            if request.status is ActionStatus.FAILED:
                raise PermissionDeniedError("A failed action cannot be rejected.")

            if request.status is ActionStatus.APPROVED:
                raise PermissionDeniedError("An approved action cannot be rejected.")

            request.status = ActionStatus.REJECTED
            return request
