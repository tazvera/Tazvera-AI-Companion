# Putting it on a network

This project is built to run on one machine for one person. That does not mean
it cannot be reached from elsewhere — it means every step away from loopback
needs a deliberate answer.

## What must be true before it is reachable

1. **A password.** `AUTH_REQUIRED=true` with `AUTH_PASSWORD_HASH` and a
   `AUTH_SESSION_SECRET` of at least sixteen characters. See
   [AUTH.md](AUTH.md). Without both, the app refuses to start.
2. **A client key** if anything calls the API directly: `CLIENT_API_KEY`.
3. **TLS.** The cookie is `httponly` and `samesite=lax` but not `secure`, so it
   belongs behind a reverse proxy that terminates HTTPS.
4. **Memory off or keyed.** `MEMORY_ENABLED=true` needs
   `MEMORY_ENCRYPTION_KEY`, and the database belongs on a volume.

## Container

```
docker build -t tazvera .
docker run --rm -p 8000:8000 \
  -v tazvera-data:/data \
  -e AI_PROVIDER=local \
  -e AI_BASE_URL=http://host.docker.internal:11434 \
  -e AUTH_REQUIRED=true \
  -e AUTH_PASSWORD_HASH='scrypt$...' \
  -e AUTH_SESSION_SECRET='a long random string' \
  tazvera
```

Ollama stays on the host: the image carries no model weights, and the provider
still refuses anything that is not loopback. `host.docker.internal` is the host
from inside the container.

## What this is not

No multi-user accounts, no rate limiting per user, no audit log. One password
protects the door. If several people need their own space, this is the wrong
shape and should be rebuilt around accounts — do not pretend it already is.
