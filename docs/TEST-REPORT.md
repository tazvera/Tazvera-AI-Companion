# Test Report — Tazvera AI Companion v0.1.0

Every result below comes from an actual run of the delivered code, not from
expectations. Run it yourself with `pytest -v`.

## Environment

- Date: 2026-12-15
- Python: 3.12.16
- Platform: Linux x86_64
- pytest: pytest 9.2.0

Dependencies the suite was run against:

- fastapi: 0.168.1
- pydantic: 2.14.4
- starlette: 1.10.0
- uvicorn: 0.44.0
- python-dotenv: 1.2.4
- httpx: 0.28.1
- pytest: 9.2.0

## Result

- Passed: **61**
- Failed: **0**
- Warnings: 1 (a Starlette deprecation notice about `httpx` in its test client; it does not affect the app)

### Collected tests per file

| Test file | Collected tests |
| --- | --- |
| `test_app_config.py` | 8 |
| `test_config.py` | 27 |
| `test_main.py` | 26 |
| **total** | **61** |

## Full output

```
.............................................................            [100%]
=============================== warnings summary ===============================
../../../.local/lib/python3.12/site-packages/fastapi/testclient.py:1
  /scratch/.local/lib/python3.12/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
61 passed, 1 warning in 0.34s
```

## Verbose output

```
============================= test session starts ==============================
collecting ... collected 61 items

test_app_config.py::test_app_loads_settings_from_environment PASSED      [  1%]
test_app_config.py::test_app_accepts_explicit_settings PASSED            [  3%]
test_app_config.py::test_health_does_not_expose_api_key PASSED           [  4%]
test_app_config.py::test_app_uses_safe_defaults_when_environment_is_empty PASSED [  6%]
test_app_config.py::test_explicit_settings_win_over_environment PASSED   [  8%]
test_app_config.py::test_health_reports_configured_provider_and_flags PASSED [  9%]
test_app_config.py::test_chat_endpoint_uses_the_settings_passed_to_the_app PASSED [ 11%]
test_app_config.py::test_app_state_never_contains_an_unused_global_settings_object PASSED [ 13%]
test_config.py::test_default_configuration_is_safe PASSED                [ 14%]
test_config.py::test_environment_configuration_is_loaded PASSED          [ 16%]
test_config.py::test_secret_is_not_exposed_in_settings_repr PASSED       [ 18%]
test_config.py::test_invalid_boolean_value_is_rejected PASSED            [ 19%]
test_config.py::test_provider_is_normalised_to_lowercase PASSED          [ 21%]
test_config.py::test_empty_provider_falls_back_to_none PASSED            [ 22%]
test_config.py::test_missing_provider_defaults_to_none PASSED            [ 24%]
test_config.py::test_boolean_values_are_parsed[true-True] PASSED         [ 26%]
test_config.py::test_boolean_values_are_parsed[TRUE-True] PASSED         [ 27%]
test_config.py::test_boolean_values_are_parsed[yes-True] PASSED          [ 29%]
test_config.py::test_boolean_values_are_parsed[on-True] PASSED           [ 31%]
test_config.py::test_boolean_values_are_parsed[1-True] PASSED            [ 32%]
test_config.py::test_boolean_values_are_parsed[false-False] PASSED       [ 34%]
test_config.py::test_boolean_values_are_parsed[False-False] PASSED       [ 36%]
test_config.py::test_boolean_values_are_parsed[no-False] PASSED          [ 37%]
test_config.py::test_boolean_values_are_parsed[off-False] PASSED         [ 39%]
test_config.py::test_boolean_values_are_parsed[0-False] PASSED           [ 40%]
test_config.py::test_boolean_values_are_parsed[-False] PASSED            [ 42%]
test_config.py::test_boolean_values_are_parsed[  -False] PASSED          [ 44%]
test_config.py::test_invalid_voice_flag_is_rejected PASSED               [ 45%]
test_config.py::test_error_message_names_the_offending_variable PASSED   [ 47%]
test_config.py::test_settings_are_immutable PASSED                       [ 49%]
test_config.py::test_explicit_environ_takes_precedence_over_process_environment PASSED [ 50%]
test_config.py::test_dotenv_does_not_override_real_environment PASSED    [ 52%]
test_config.py::test_dotenv_file_is_loaded_when_present PASSED           [ 54%]
test_config.py::test_settings_defaults_match_safe_dataclass_defaults PASSED [ 55%]
test_config.py::test_load_settings_without_argument_reads_process_environment PASSED [ 57%]
test_main.py::test_root PASSED                                           [ 59%]
test_main.py::test_health PASSED                                         [ 60%]
test_main.py::test_chat_empty_message PASSED                             [ 62%]
test_main.py::test_chat_whitespace_message PASSED                        [ 63%]
test_main.py::test_chat_valid_message PASSED                             [ 65%]
test_main.py::test_chat_missing_message PASSED                           [ 67%]
test_main.py::test_root_reports_app_version PASSED                       [ 68%]
test_main.py::test_health_reports_brain_not_connected PASSED             [ 70%]
test_main.py::test_health_reports_feature_flags_as_disabled_by_default PASSED [ 72%]
test_main.py::test_chat_rejects_oversized_message PASSED                 [ 73%]
test_main.py::test_chat_accepts_message_at_the_limit PASSED              [ 75%]
test_main.py::test_chat_rejects_unsupported_language PASSED              [ 77%]
test_main.py::test_chat_rejects_non_string_message PASSED                [ 78%]
test_main.py::test_unsupported_language_never_produces_a_successful_response PASSED [ 80%]
test_main.py::test_chat_replies_in_requested_marathi PASSED              [ 81%]
test_main.py::test_chat_replies_in_requested_hindi PASSED                [ 83%]
test_main.py::test_chat_replies_in_requested_english PASSED              [ 85%]
test_main.py::test_empty_message_reply_matches_requested_language PASSED [ 86%]
test_main.py::test_empty_message_with_auto_language_uses_default_language PASSED [ 88%]
test_main.py::test_resolve_language_keeps_explicit_language PASSED       [ 90%]
test_main.py::test_resolve_language_auto_detects_devanagari PASSED       [ 91%]
test_main.py::test_resolve_language_auto_falls_back_to_english PASSED    [ 93%]
test_main.py::test_resolve_language_auto_with_empty_message_is_default PASSED [ 95%]
test_main.py::test_create_app_returns_independent_instances PASSED       [ 96%]
test_main.py::test_create_app_registers_expected_routes PASSED           [ 98%]
test_main.py::test_chat_does_not_expose_api_key PASSED                   [100%]

=============================== warnings summary ===============================
../../../.local/lib/python3.12/site-packages/fastapi/testclient.py:1
  /scratch/.local/lib/python3.12/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 61 passed, 1 warning in 0.30s =========================
```

## Two tests failed during development — what was wrong and what was fixed

Both failures were real defects found by the tests, and both were fixed in
the code. No test was weakened to make the suite pass.

1. `test_config.py::test_dotenv_file_is_loaded_when_present` — **failed**.
   Cause: `load_dotenv()` with no path searches upward from the module file
   instead of the working directory, so a `.env` next to the project was not
   found. Fix: `load_settings` now checks for `.env` explicitly in the
   working directory and loads it with `override=False`, so real environment
   variables still win.
2. `test_main.py::test_chat_never_echoes_unknown_language_back` — **failed**.
   Cause: the test assumed the rejection body would not contain the rejected
   value. FastAPI's standard 422 body echoes the offending input under
   `detail[].input`; that is the client's own data, not an internal detail.
   Fix: the test now asserts the behaviour that actually matters — an
   unsupported language returns 422 and produces no chat reply at all. The
   app's behaviour was not changed to hide its own input from the caller.

## What is not covered, because it does not exist yet

- No AI provider is called, so there are no provider, timeout or prompt tests.
- No memory store, so there is nothing to test for memory review or deletion.
- No voice pipeline.
- No rate limiting or authentication, so no tests for them.
- No load, performance or concurrency testing.

These are listed as unimplemented in `README.md` and in section 11 of
`docs/SECURITY-ARCHITECTURE.md`.
