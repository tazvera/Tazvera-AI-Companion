
# Tazvera AI Companion

A privacy-first multilingual AI companion.

## Project Goals

- Hindi, Marathi and English communication
- Privacy-first architecture
- Secure AI integration
- User-controlled memory
- Voice interaction
- Permission-based actions
- Future desktop and mobile support

## Current Status

Version: 0.1.0

- FastAPI foundation created
- Health endpoint available
- Chat API placeholder available
- Basic API tests implemented
- GitHub Actions testing enabled
- Environment example file added

**Important:** The AI Brain is not connected yet.
The current chat endpoint is only a placeholder.

## Requirements

- Python 3.12+
- pip

## Installation

```bash
pip install -r requirements-dev.txt
```

## Run Tests

```bash
pytest -v
```

## Run Development Server

```bash
uvicorn main:app --reload
```

Open the API documentation at:

http://127.0.0.1:8000/docs

## Security Principles

- Never commit API keys or passwords.
- Keep secrets in environment variables.
- Do not store private user data without consent.
- Require user approval before sensitive actions.
- Test security before adding new features.

## License

To be decided.
