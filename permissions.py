"""Permission gate: nothing sensitive runs without an explicit approval.

Ported from the v0.2.0 archive, trimmed to the parts that hold up:

- An action is created in ``pending`` state and does nothing until approved.
- Approval runs the registered handler exactly once; a second approval
  returns the stored result instead of running it again.
- A rejected action can never be approved afterwards.

State lives in process memory on purpose: a restart drops every pending
request, which is the safe direction for an approval queue.
"""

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


class ActionRequest(BaseModel):
    action_id: str
    action_type: str
    description: str
    payload: dict[str, Any] = Field(default_factory=dict)
    status: ActionStatus = ActionStatus.PENDING
    created_at: str
    result: Any | None = None


class PermissionDeniedError(Exception):
    """Raised when an action is triggered without approval."""


class UnknownActionError(KeyError):
    """Raised when an action id does not exist."""


ActionHandler = Callable[[dict[str, Any]], Any]


class PermissionGate:
    """Two-step request/approve execution gate."""

    def __init__(self) -> None:
        self._requests: dict[str, ActionRequest] = {}
        self._handlers: dict[str, ActionHandler] = {}

    def register_handler(self, action_type: str, handler: ActionHandler) -> None:
        """Register what an approved action of this type actually does."""
        self._handlers[action_type] = handler

    def request_action(
        self,
        action_type: str,
        description: str,
        payload: dict[str, Any] | None = None,
    ) -> ActionRequest:
        request = ActionRequest(
            action_id=str(uuid.uuid4()),
            action_type=action_type,
            description=description,
            payload=payload or {},
            status=ActionStatus.PENDING,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._requests[request.action_id] = request
        return request

    def get_request(self, action_id: str) -> ActionRequest:
        try:
            return self._requests[action_id]
        except KeyError:
            raise UnknownActionError(f"Action {action_id} not found.") from None

    def list_pending(self) -> list[ActionRequest]:
        return [
            request
            for request in self._requests.values()
            if request.status is ActionStatus.PENDING
        ]

    def approve_and_execute(self, action_id: str) -> ActionRequest:
        """Run the action, once, and only after approval."""
        request = self.get_request(action_id)

        if request.status is ActionStatus.REJECTED:
            raise PermissionDeniedError("A rejected action cannot be executed.")

        if request.status is ActionStatus.EXECUTED:
            return request

        request.status = ActionStatus.APPROVED
        handler = self._handlers.get(request.action_type)

        if handler is None:
            # No handler registered: record the approval without pretending
            # that anything happened.
            request.status = ActionStatus.REJECTED
            raise PermissionDeniedError(
                f"No handler is registered for action type "
                f"{request.action_type!r}; nothing was executed."
            )

        request.result = handler(request.payload)
        request.status = ActionStatus.EXECUTED
        return request

    def reject_action(self, action_id: str) -> ActionRequest:
        request = self.get_request(action_id)

        if request.status is ActionStatus.EXECUTED:
            raise PermissionDeniedError("An executed action cannot be rejected.")

        request.status = ActionStatus.REJECTED
        return request
