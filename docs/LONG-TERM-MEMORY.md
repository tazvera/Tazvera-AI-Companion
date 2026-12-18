# Long-term event memory (Brain component #2)

## Why
- `conversation.py` keeps only **6 recent turns** in RAM (lost on restart).
- `memory.py` stores **facts** with consent.
- This module stores **events** (what happened, when) encrypted on disk so older life events can be recalled.

## API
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

## Not wired into /chat yet
Wire as a separate small task if desired. This package is the store + tests only.
