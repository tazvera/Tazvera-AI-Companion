# Cryptographic Key Material Handling

## Purpose

Keep cryptographic material out of logs, ordinary application state, and untrusted interfaces.

## Source files and tests to inspect

- `key_safety.py`
- `auth.py`
- `wallet_read.py`
- `test_part53_keys.py`
- `test_auth.py`
- `test_wallet_read.py`

## Operating guidance

Treat private keys, recovery phrases, signing secrets, and session secrets as high-impact credentials. Keep read-only wallet context separate from signing capabilities. Avoid accepting key material in chat prompts, diagnostic endpoints, or ordinary configuration examples. This checklist does not assert that any test has been run.

## Review sequence

1. Identify every input, storage, logging, and output path that could carry key material.
2. Confirm that wallet integrations are read-only unless a separately reviewed signing design exists.
3. Check that error messages do not echo submitted secrets.
4. Check that configuration examples contain placeholders, never usable credentials.
5. Verify that redaction covers common key encodings and multiline formats.
6. Confirm that tests use synthetic fixtures and do not embed real secrets.
7. Record the exact test results for the revision under review.

## Regression checklist

- [ ] Private key and recovery phrase inputs are not requested by read-only features.
- [ ] Secret values are not persisted in logs or diagnostic output.
- [ ] Error messages do not echo credential input.
- [ ] Example configuration uses clearly invalid placeholders.
- [ ] Wallet read endpoints cannot sign or submit transactions.
- [ ] Tests use synthetic non-production values.
- [ ] Secret-handling behavior is covered by regression tests.

## Incident handling

If key material may have been exposed, do not copy it into an issue or chat. Follow the credential owner's rotation and incident process. Preserve only non-sensitive evidence such as affected component, revision, timestamp, and log location.

## Related references

- `key_safety.py`
- `docs/WALLET.md`
- `docs/SECURITY-ARCHITECTURE.md`
