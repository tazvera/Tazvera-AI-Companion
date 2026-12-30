"""Recent turns, so a follow-up question has something to refer to.

Each /chat request used to stand alone: memory carried facts, but the sentence
before was gone, so "त्याबद्दल अजून सांग" had nothing to point at.

This keeps a short rolling window per session, in memory only. A restart
forgets it, which is the honest behaviour for something that was never written
to disk.
"""

from collections import deque
from dataclasses import dataclass, field

MAX_TURNS = 6
MAX_SESSIONS = 200


@dataclass
class Turn:
    role: str
    text: str


@dataclass
class ConversationStore:
    max_turns: int = MAX_TURNS
    max_sessions: int = MAX_SESSIONS
    _sessions: dict[str, deque] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.max_turns, bool) or not isinstance(self.max_turns, int) or self.max_turns <= 0:
            raise ValueError("max_turns must be a positive integer")
        if isinstance(self.max_sessions, bool) or not isinstance(self.max_sessions, int) or self.max_sessions <= 0:
            raise ValueError("max_sessions must be a positive integer")

    def add(self, session_id: str, role: str, text: str) -> None:
        if not session_id:
            return
        if role not in ("user", "assistant"):
            raise ValueError("conversation role must be 'user' or 'assistant'")
        if not isinstance(text, str):
            raise TypeError("conversation text must be a string")

        if session_id not in self._sessions:
            if len(self._sessions) >= self.max_sessions:
                # Drop the oldest session rather than grow without bound.
                self._sessions.pop(next(iter(self._sessions)))
            self._sessions[session_id] = deque(maxlen=self.max_turns)

        self._sessions[session_id].append(Turn(role=role, text=text))

    def recent(self, session_id: str) -> list[Turn]:
        return list(self._sessions.get(session_id, ()))

    def as_context(self, session_id: str) -> str:
        turns = self.recent(session_id)
        if not turns:
            return ""

        lines = []
        for turn in turns:
            who = "User" if turn.role == "user" else "Tazvera"
            lines.append(f"{who}: {turn.text}")

        return "[Earlier in this conversation]\n" + "\n".join(lines)

    def purge_text(self, text: str) -> int:
        """Remove any turn that carries this text, in every session.

        A deleted memory must not survive in a thread that is sent to the model
        on the next turn: that would be a deletion in name only.
        """
        needle = (text or "").strip().casefold()
        if not needle:
            return 0

        removed = 0
        for session_id, turns in list(self._sessions.items()):
            kept = [turn for turn in turns if needle not in turn.text.casefold()]
            removed += len(turns) - len(kept)
            if kept:
                self._sessions[session_id] = deque(kept, maxlen=self.max_turns)
            else:
                self._sessions.pop(session_id, None)
        return removed

    def forget(self, session_id: str) -> int:
        return 1 if self._sessions.pop(session_id, None) is not None else 0

    def session_count(self) -> int:
        return len(self._sessions)
