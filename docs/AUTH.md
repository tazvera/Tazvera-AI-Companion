# One password, one machine

By default the app is open on loopback, which is right for a local run. If you
put it somewhere other people can reach, turn the lock on.

## Turn it on

```bash
python -c "from auth import hash_password; print(hash_password('your password'))"
```

Copy the printed hash into the environment, with a session secret of at least
sixteen characters:

```bash
export AUTH_REQUIRED=true
export AUTH_PASSWORD_HASH='scrypt$...'
export AUTH_SESSION_SECRET='a long random string'
```

The app refuses to start if `AUTH_REQUIRED` is on without both values, rather
than starting unlocked by accident.

## How it works

- The password is stored as a salted scrypt hash. It is never written to the
  repository and never returned by any endpoint.
- Logging in sets one signed cookie, valid for twelve hours. There is no
  server-side session table, so nothing grows and nothing to leak.
- A tampered or expired cookie is refused. `POST /logout` deletes it.
- `GET /session` says whether auth is on and whether you are logged in.
- With `AUTH_REQUIRED` off, every endpoint behaves exactly as before.

## What it is not

This is one password for one person, not accounts, roles or a database. It
protects the door; it does not audit who came in.
