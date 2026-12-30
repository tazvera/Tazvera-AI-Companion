# API Request Size and Input Boundaries

## Purpose

Keep inbound request bodies and user-controlled fields bounded at API boundaries.

## Source files and tests to inspect

- `main.py`
- `test_request_limits.py`
- `test_chat_stream.py`
- `test_chat.py`
- `Content-Length`, JSON parsing, and streaming route handlers

## Operational guidance

Validate request size before expensive parsing or model invocation. Reject malformed content types and invalid field shapes with stable client errors. Ensure limits apply consistently to normal and streaming routes and do not rely solely on browser-side validation. This document is a review checklist, not a claim that the implementation has passed these checks.

## Review sequence

1. Identify every public route that accepts a request body.
2. Trace when the body is read and parsed relative to size validation.
3. Check behavior when Content-Length is missing, invalid, or inaccurate.
4. Check chunked and streaming requests against the same intended limits.
5. Confirm nested fields and strings have appropriate bounds.
6. Confirm rejection occurs before provider calls, file writes, or other expensive work.
7. Add regression tests for boundary values and malformed payloads.

## Regression checklist

- [ ] Requests below the documented limit are handled normally.
- [ ] Requests above the limit are rejected with an appropriate client error.
- [ ] Missing or malformed length metadata cannot bypass the body limit.
- [ ] Invalid content types and JSON are rejected predictably.
- [ ] Streaming and non-streaming routes enforce consistent limits.
- [ ] Rejected requests do not invoke model providers.
- [ ] Error responses do not expose stack traces or secrets.
- [ ] Existing client behavior remains compatible within documented limits.

## Failure handling

Record route, payload size, environment, and response status without retaining private request contents. Do not increase limits solely to suppress a failure without measuring memory and processing impact. Keep validation at the server boundary even when clients perform their own checks.

## Related references

- `main.py`
- `test_request_limits.py`
- `docs/SECURITY-ARCHITECTURE.md`
- `docs/TEST-REPORT.md`
