# What an approved command may do

Nothing reaches a device without passing the permission gate first. This page
describes what happens after you approve — and the short list of things that
cannot happen at all.

## The path

1. The companion asks for something, and the request lands in
   `GET /actions/pending`.
2. You approve or reject it on the page. Rejecting ends it there.
3. An approved request is queued as a command: `GET /device/commands`.
4. You run it once: `POST /device/commands/{id}/execute`.

Delivery happens before the action runs, so a command cannot be replayed. A
second call answers 404.

## The whole allowlist

| Action | What it does | Limits |
| --- | --- | --- |
| `open_page` | asks the page to open a route | only `/ui`, `/avatar`, `/avatar3d`, `/robot2050`, `/docs` |
| `set_avatar_state` | changes the face | only `idle`, `listening`, `thinking`, `speaking` |
| `say` | hands a line to the page to speak | 500 characters, nothing empty |

Anything else is refused with its own name in the message, for example
`'format_disk' is not an action this machine performs`.

## What it can never do

- Write, move or delete a file.
- Spend, sign or send anything.
- Change a setting, a key or a password.
- Reach another machine.
- Run twice.

## Why the list is short

A short list is easy to read, easy to test and hard to abuse. If a new action is
needed it gets added here with a test that proves its limits, not bolted on
inside a handler.
