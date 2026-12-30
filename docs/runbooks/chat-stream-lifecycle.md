# Chat and Streaming Lifecycle Review

## Purpose

Verify that chat and streaming requests share the same safety, context, and error-handling guarantees.

## Source files and tests to inspect

- `main.py`
- `conversation.py`
- `context_budget.py`
- `reply_retry.py`
- `test_chat.py`
- `test_chat_stream.py`
- `test_stream_timeout.py`

## Operating guidance

Streaming is a transport and presentation choice; it must not silently bypass authentication, safety checks, context budgeting, or error handling. Confirm that cancellation and timeouts release resources and that a terminal event is sent exactly once. Do not treat a partial stream as a completed answer. This checklist does not claim tests have been executed.

## Review sequence

1. Trace the normal chat path and the streaming path side by side.
2. Compare authentication, validation, safety, memory, and provider setup.
3. Check provider timeout, client disconnect, cancellation, and retry behavior.
4. Verify framing and terminal events for successful and failed responses.
5. Confirm partial output is not reported as a completed response.
6. Check that secrets are redacted even when split across output chunks.
7. Add regression tests for disconnects, timeouts, and provider errors.

## Regression checklist

- [ ] Both paths enforce the same authorization boundary.
- [ ] Both paths apply the documented input and context limits.
- [ ] Safety checks are not skipped in streaming mode.
- [ ] Provider errors produce a clear terminal failure.
- [ ] Client disconnects release resources.
- [ ] Terminal events are emitted once.
- [ ] Partial output is distinguishable from completion.
- [ ] Secret redaction covers streamed output.

## Related references

- `main.py`
- `conversation.py`
- `docs/STREAMING.md`
- `docs/SECURITY-ARCHITECTURE.md`
