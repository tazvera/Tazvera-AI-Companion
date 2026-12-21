"""On Vercel the working directory is read-only, so data goes to /tmp."""

import os

from config import load_settings, on_vercel, writable


def test_vercel_is_noticed(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    assert on_vercel() is True
    monkeypatch.delenv("VERCEL")
    assert on_vercel() is False


def test_a_relative_path_moves_to_tmp(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    assert writable("knowledge.json") == "/tmp/knowledge.json"
    assert writable("data/memory.db") == "/tmp/memory.db"


def test_an_absolute_path_is_left_alone(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    assert writable("/var/data/knowledge.json") == "/var/data/knowledge.json"


def test_the_settings_point_somewhere_writable_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    settings = load_settings()

    assert settings.knowledge_path.startswith("/tmp/")
