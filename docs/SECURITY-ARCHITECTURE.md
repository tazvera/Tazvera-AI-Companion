
# Tazvera AI Companion — Security Architecture

## 1. Core Principle

Security and user privacy must come before features.

No feature should bypass security controls.

## 2. Privacy Principles

- Collect only necessary data.
- Do not store conversations without user consent.
- Do not expose private user information.
- Provide a way to disable memory.
- Never use private conversations for training without explicit consent.

## 3. API Key Protection

- Never hardcode API keys.
- Read secrets from environment variables.
- Never return secrets in API responses.
- Never write secrets to application logs.
- Keep `.env` files out of Git.

## 4. User Permission System

The companion must ask for permission before:

- Sending messages on behalf of the user.
- Accessing private files.
- Performing financial actions.
- Executing system commands.
- Sharing personal information.

No automatic financial transaction signing.

## 5. Memory Security

- Memory must be disabled by default.
- Store only information approved by the user.
- Protect stored memory.
- Allow users to review and delete their data.
- Do not store passwords, private keys or recovery phrases.

## 6. AI Provider Security

- Keep AI provider credentials on the backend.
- Validate all provider responses.
- Apply request timeouts.
- Handle provider errors safely.
- Never trust AI output as executable instructions.

## 7. API Security

- Validate incoming requests.
- Limit request size.
- Add rate limiting before public deployment.
- Avoid exposing internal error details.
- Use HTTPS in production.

## 8. Testing Requirements

- Test invalid input.
- Test empty input.
- Test missing configuration.
- Test permission boundaries.
- Test secret leakage prevention.
- Test memory disabled behavior.

## 9. Development Rules

- Write tests before implementation.
- Make one focused change at a time.
- Never weaken tests to make CI pass.
- Require green CI before merging.
- Review security impact before adding features.

## 10. Current Security Status

This document defines design requirements.

It does not mean all security controls are implemented.
Security must be verified through code review and testing.
