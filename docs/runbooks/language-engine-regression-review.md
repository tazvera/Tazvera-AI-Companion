# Language Engine Regression Review

## Purpose

Keep language detection, script handling, and response-language selection consistent across supported input styles.

## Source files and tests to inspect

- `language_engine/detector.py`
- `language_engine/profiles.py`
- `language_engine/calibration.py`
- `mixed_script.py`
- `roman.py`
- `test_language_engine.py`
- `test_prompt_languages.py`

## Operating guidance

Test language behavior using realistic short and long messages, mixed scripts, transliteration, quoted text, and code-switching. Preserve the user's requested response language when it is explicit. Avoid assuming that a single token or script uniquely identifies language. This checklist does not claim that language tests have been executed.

## Review sequence

1. Trace detection inputs and the features used to select a language profile.
2. Check explicit user language preference precedence.
3. Check short messages, mixed-script text, and Romanized Marathi examples.
4. Verify quoted text and code snippets do not dominate language selection.
5. Inspect confidence thresholds and fallback behavior.
6. Confirm unsupported or ambiguous input is handled without overconfident claims.
7. Add regression fixtures for each failure pattern.

## Regression checklist

- [ ] Explicit language requests take precedence.
- [ ] Short messages do not trigger unstable language switching.
- [ ] Mixed scripts are handled without losing meaning.
- [ ] Romanized Marathi cases are represented.
- [ ] Code and quoted text do not incorrectly dominate detection.
- [ ] Low-confidence detection uses a safe fallback.
- [ ] Tests cover supported language profiles and edge cases.

## Change record

Record the input category, expected language, selected profile, confidence/fallback behavior, test command, and observed result. Do not include private conversation content in public test fixtures.

## Related references

- `language_engine/`
- `mixed_script.py`
- `roman.py`
- `docs/UNIVERSAL-LANGUAGE-ENGINE.md`
