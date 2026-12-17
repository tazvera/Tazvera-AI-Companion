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

    def add(self, session_id: str, role: str, text: str) -> None:
        if not session_id:
            return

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

    def forget(self, session_id: str) -> int:
        return 1 if self._sessions.pop(session_id, None) is not None else 0

    def session_count(self) -> int:
        return len(self._sessions)
