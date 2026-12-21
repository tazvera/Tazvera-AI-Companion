"""Use the model that is installed, instead of insisting on a name."""

import json

from model_pick import choose, installed_models


class FakeResponse:
    def __init__(self, payload):
        self._payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self._payload


def test_the_installed_models_are_read(monkeypatch):
    import model_pick

    monkeypatch.setattr(
        model_pick.urllib.request,
        "urlopen",
        lambda url, timeout=None: FakeResponse(
            {"models": [{"name": "qwen3.5:4b"}, {"name": "kimi-k3.1:pro:cloud"}]}
        ),
    )

    assert installed_models("http://127.0.0.1:11434") == ["qwen3.5:4b"]


def test_a_cloud_model_is_never_chosen(monkeypatch):
    import model_pick

    monkeypatch.setattr(
        model_pick.urllib.request,
        "urlopen",
        lambda url, timeout=None: FakeResponse({"models": [{"name": "glm-5.3-flash:cloud"}]}),
    )
    model_pick._CHOSEN.clear()

    assert choose("http://127.0.0.1:11434") == ""


def test_a_configured_name_wins(monkeypatch):
    assert choose("http://127.0.0.1:11434", "gemma4:12b") == "gemma4:12b"


def test_no_ollama_means_no_model_not_a_crash(monkeypatch):
    import model_pick

    def boom(url, timeout=None):
        raise OSError("refused")

    monkeypatch.setattr(model_pick.urllib.request, "urlopen", boom)
    model_pick._CHOSEN.clear()

    assert choose("http://127.0.0.1:11434") == ""
