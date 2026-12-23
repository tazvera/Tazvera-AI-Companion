"""Use the model that is installed, instead of insisting on a name.

A person who pulls a model in Ollama should not then have to copy its name into
a setting. When no model is configured, this asks Ollama what it has and picks
the first local one. Cloud models (the ones Ollama lists with a ":cloud" tag)
are never chosen: this project does not send anything out.
"""

import json
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "http://127.0.0.1:11434"
TIMEOUT_SECONDS = 3.0

_CHOSEN: dict[str, str] = {}


def installed_models(base_url: str = DEFAULT_BASE_URL, timeout: float = TIMEOUT_SECONDS) -> list[str]:
    """The names Ollama says it has, local ones only."""
    # A value pasted from a shell often carries a space; a URL with one is not a URL.
    base_url = (base_url or DEFAULT_BASE_URL).strip()
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return []

    names = []
    for entry in body.get("models", []) or []:
        name = str(entry.get("name") or entry.get("model") or "").strip()
        if not name or name.endswith(":cloud"):
            continue
        names.append(name)
    return names


def choose(base_url: str = DEFAULT_BASE_URL, configured: str = "") -> str:
    """The configured model, or the first local one, or an empty string."""
    # A model name with a trailing space matches nothing Ollama lists.
    configured = (configured or "").strip()
    if configured:
        return configured

    if base_url in _CHOSEN:
        return _CHOSEN[base_url]

    names = installed_models(base_url)
    chosen = names[0] if names else ""
    if chosen:
        _CHOSEN[base_url] = chosen
    return chosen
