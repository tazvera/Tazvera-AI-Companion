# Streaming answers

`POST /chat/stream` sends the same reply as `/chat`, but as it is written.

## The shape

Server-sent events, one JSON object per event:

```
data: {"chunk": "नमस्कार"}
data: {"chunk": " भाऊ"}
data: [DONE]
```

A failure is an event with a reason, never half a sentence:

```
data: {"error": "Local model 'qwen2.5:3b' is not installed in Ollama."}
```

## What it does not do

- It does not save memory or run the full answer self-check. Those live in
  `/chat`, which remains the complete path.
- Prompt-injection and private-key requests are refused before the model runs.
- Sensitive actions are handed back to `/chat` (HTTP 409) so the Permission
  Gate approval flow is used; streaming never executes them itself.
- The stream route has the same fixed-window rate limiter as ordinary chat.
- Secret-shaped output is redacted across chunk boundaries; provider exception
  details are not returned to the client.
- It never invents text: if the runtime returns nothing, the client gets an error.

## When to use which

| Need | Use |
| --- | --- |
| the full answer with memory, persona and checks | `POST /chat` |
| words on screen as they arrive | `POST /chat/stream` |
