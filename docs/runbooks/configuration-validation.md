# Configuration Validation and Safe Defaults

## Purpose

Ensure environment configuration is parsed, validated, and reported safely before the service starts.

## Source files and tests to inspect

- `config.py`
- `test_config.py`
- `test_app_config.py`
- `.env.example`
- `docs/DEPLOY.md`

## Operating guidance

Treat environment variables as untrusted strings until parsed and validated. Keep safe defaults explicit, reject invalid security-sensitive combinations, and avoid exposing secret values in validation errors. A default suitable for local development may not be suitable for a network-facing deployment. This checklist is guidance and does not claim that the implementation has passed.

## Review sequence

1. Inventory supported environment variables and their defaults.
2. Identify settings that affect authentication, network binding, storage, and external providers.
3. Check parsing for booleans, integers, paths, URLs, and comma-separated values.
4. Check behavior for missing, empty, malformed, and conflicting settings.
5. Confirm error messages identify the setting without printing secret contents.
6. Verify that development defaults cannot silently weaken production security.
7. Add tests for each invalid combination and boundary value.

## Regression checklist

- [ ] Boolean settings accept only documented values.
- [ ] Numeric limits reject malformed, negative, and unreasonable values.
- [ ] Paths and URLs are validated before use.
- [ ] Missing security-critical settings fail closed where required.
- [ ] Conflicting settings produce an actionable error.
- [ ] Secret values never appear in exceptions or startup logs.
- [ ] The example environment file contains no live credentials.
- [ ] Tests cover default and explicitly configured deployments.

## Change record

| Field | Record |
| --- | --- |
| Setting | configuration key |
| Environment | local, staging, production |
| Input | absent, valid, or invalid (never record secret value) |
| Expected behavior | accepted default or clear rejection |
| Evidence | test command and observed result |

## Related references

- `config.py`
- `test_config.py`
- `.env.example`
- `docs/DEPLOY.md`
