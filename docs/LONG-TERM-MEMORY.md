# Long-term event memory (Brain component #2)

## Why
- `conversation.py` keeps only **6 recent turns** in RAM (lost on restart).
- `memory.py` stores **facts** with consent.
- This module stores **events** (what happened, when) encrypted on disk so older life events can be recalled.

## API

The encrypted event store is also available through authenticated HTTP routes:

- `POST /events` — save an event; requires `user_consent: true`.
- `GET /events? q=...&limit=...` — list recent events or search by keywords (limit 1–100).
- `DELETE /events/{event_id}` — delete one event.
- `DELETE /events` — delete all events.

All routes require the configured client key and session, and return 503 when memory is disabled. Event content remains encrypted at rest.

```python
from long_term_memory import EncryptedEventStore

store = EncryptedEventStore("tazvera_events.db", fernet_key)
store.save_event(summary="...", detail="...", occurred_at="2019-05-20T00:00:00+00:00", user_consent=True)
store.search_events("Nagpur college")
store.as_context(query="college", limit=3)
```

## Guarantees
- Consent required to write
- Fernet at rest; plaintext not on disk
- Does not change `conversation.py` (still 6 turns) or `memory.py`
- No cloud

## Chat integration

The FastAPI app creates the encrypted event store when `MEMORY_ENABLED=true`. `/chat` searches it by lexical overlap and adds only relevant events to the provider context. `POST /events` requires explicit consent; `GET /events` lists or searches with a bounded `limit` (1–100); `DELETE /events/{id}` removes one event. Events are also included in the user export. The event store is separate from the six-turn RAM conversation window and from companion facts in `memory.py`.
