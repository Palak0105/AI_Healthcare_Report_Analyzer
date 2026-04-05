"""Config / provider wiring (no network)."""

from __future__ import annotations


def test_ai_pipeline_ready_ollama_without_openai(monkeypatch):
    from app.config import Config

    monkeypatch.setattr(Config, "OPENAI_API_KEY", None)
    monkeypatch.setattr(Config, "GROQ_API_KEY", None)
    monkeypatch.setattr(Config, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(Config, "EMBEDDING_PROVIDER", "huggingface")
    ok, reason = Config.ai_pipeline_ready()
    assert ok is True
    assert reason is None


def test_ai_pipeline_ready_groq_missing_key(monkeypatch):
    from app.config import Config

    monkeypatch.setattr(Config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(Config, "GROQ_API_KEY", None)
    monkeypatch.setattr(Config, "EMBEDDING_PROVIDER", "ollama")
    ok, reason = Config.ai_pipeline_ready()
    assert ok is False
    assert reason and "GROQ_API_KEY" in reason
