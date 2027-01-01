"""What an approved device command is allowed to actually do.

The queue holds commands a person approved. Until now nothing performed them,
so "approved" meant "sitting in a list". This runs a small, fixed set of
actions that cannot touch files, money or settings — and refuses everything
else by name rather than doing something surprising.
"""

from dataclasses import dataclass

# Pages this project serves. A command may open one of these and nothing else.
ALLOWED_PAGES = {
    "/ui": "the chat page",
    "/face": "the face",
    "/docs": "the API documentation",
    "/desktop": "the desktop companion shell",
}

ALLOWED_AVATAR_STATES = {"idle", "listening", "thinking", "speaking"}

# The only names a command may carry. Nothing a model writes becomes a name: the
# text is read for intent, and the intent maps onto this list or to nothing.
# No file, shell, money or network actions — only what the companion window can do.
ALLOWED_ACTIONS = frozenset({
    "open_page",
    "set_avatar_state",
    "say",
    "focus_composer",
    "notify",
})


class ActionRefused(ValueError):
    """The command asked for something this executor will not do."""


@dataclass(frozen=True)
class ActionResult:
    command_id: str
    action: str
    executed: bool
    result: dict
    reason: str = ""

    def as_dict(self) -> dict:
        return {
            "command_id": self.command_id,
            "action": self.action,
            "executed": self.executed,
            "result": self.result,
            "reason": self.reason,
        }


def run_action(command) -> ActionResult:
    """Perform one approved command, or say why it will not.

    Nothing here writes a file, spends anything, or changes a setting. The worst
    an action can do is ask the page to show a different face.
    """
    name = (getattr(command, "name", "") or "").strip()
    payload = dict(getattr(command, "payload", {}) or {})
    command_id = getattr(command, "command_id", "")

    if name == "open_page":
        page = (payload.get("page") or "").strip()
        if page not in ALLOWED_PAGES:
            raise ActionRefused(
                f"{page or 'that page'} is not one of the pages this machine serves."
            )
        return ActionResult(
            command_id=command_id,
            action=name,
            executed=True,
            result={"open": page, "title": ALLOWED_PAGES[page]},
        )

    if name == "set_avatar_state":
        state = (payload.get("state") or "").strip()
        if state not in ALLOWED_AVATAR_STATES:
            raise ActionRefused(
                f"{state or 'that state'} is not one of the avatar states."
            )
        return ActionResult(
            command_id=command_id,
            action=name,
            executed=True,
            result={"avatar_state": state},
        )

    if name == "say":
        text = (payload.get("text") or "").strip()
        if not text:
            raise ActionRefused("There is nothing to say.")
        return ActionResult(
            command_id=command_id,
            action=name,
            executed=True,
            result={"say": text[:500]},
        )

    if name == "focus_composer":
        return ActionResult(
            command_id=command_id,
            action=name,
            executed=True,
            result={"focus": "composer"},
        )

    if name == "notify":
        title = (payload.get("title") or "").strip() or "Tazvera"
        body = (payload.get("body") or payload.get("text") or "").strip()
        if not body:
            raise ActionRefused("A notification needs a body.")
        # Local UI only: short text, no URLs forced open, no OS shell.
        return ActionResult(
            command_id=command_id,
            action=name,
            executed=True,
            result={
                "title": title[:80],
                "body": body[:280],
            },
        )

    raise ActionRefused(
        f"'{name or 'unnamed'}' is not an action this machine performs. "
        "It can open a page, set the avatar state, say something, "
        "focus the composer, or show a local notification."
    )
