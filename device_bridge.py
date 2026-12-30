"""A queue a local device can poll — filled only by approved actions.

Layer 10 of the 10D plan starts here, and it starts small on purpose: no ROS2,
no network protocol, just a list the device can read and a rule that nothing
reaches it without the permission gate saying yes.

A command exists in three states: pending (nothing sent), approved (queued for
the device), rejected (never sent). The queue is in memory, so a restart
forgets everything rather than replaying an old order at a machine.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

DEVICE_ACTION_TYPE = "device_command"


class DeviceBridgeError(ValueError):
    """A command that cannot be queued."""


@dataclass(frozen=True)
class DeviceCommand:
    command_id: str
    name: str
    payload: dict[str, Any]
    queued_at: str


@dataclass
class DeviceQueue:
    """Commands that have been approved and are waiting for a device."""

    _commands: list[DeviceCommand] = field(default_factory=list)
    _delivered: set[str] = field(default_factory=set)

    def enqueue(self, command_id: str, name: str, payload: dict[str, Any]) -> DeviceCommand:
        if not command_id:
            raise DeviceBridgeError("A command needs an id.")
        if not name or not isinstance(name, str):
            raise DeviceBridgeError("A command needs a name.")
        if any(command.command_id == command_id for command in self._commands):
            raise DeviceBridgeError("A command with this id already exists.")
        if payload is not None and not isinstance(payload, dict):
            raise DeviceBridgeError("A command payload must be an object.")

        command = DeviceCommand(
            command_id=command_id,
            name=name,
            payload=dict(payload or {}),
            queued_at=datetime.now(timezone.utc).isoformat(),
        )
        self._commands.append(command)
        return command

    def pending(self) -> list[DeviceCommand]:
        """Everything approved and not yet handed to a device."""
        return [
            command
            for command in self._commands
            if command.command_id not in self._delivered
        ]

    def deliver(self, command_id: str) -> DeviceCommand:
        for command in self._commands:
            if command.command_id == command_id and command_id not in self._delivered:
                self._delivered.add(command_id)
                return command
        raise DeviceBridgeError("No such command waiting.")

    def clear(self) -> int:
        count = len(self.pending())
        self._commands.clear()
        self._delivered.clear()
        return count
