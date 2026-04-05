"""Pluggable embedding backends (OpenAI, Hugging Face local, Ollama)."""

from __future__ import annotations

from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings

from app.config import Config


def get_embeddings(cfg: type[Config] = Config) -> Embeddings:
    p = cfg.EMBEDDING_PROVIDER
    if p == "openai":
        if not cfg.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai")
        return OpenAIEmbeddings(
            model=cfg.OPENAI_EMBEDDING_MODEL,
            api_key=cfg.OPENAI_API_KEY,
        )
    if p == "huggingface":
        try:
            import sentence_transformers  # noqa: F401
        except ImportError as e:
            raise RuntimeError(
                "Hugging Face embeddings need sentence-transformers (pip install sentence-transformers)."
            ) from e
        from langchain_community.embeddings import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(
            model_name=cfg.HUGGINGFACE_EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    if p == "ollama":
        from langchain_community.embeddings import OllamaEmbeddings

        return OllamaEmbeddings(
            model=cfg.OLLAMA_EMBED_MODEL,
            base_url=cfg.OLLAMA_BASE_URL,
        )
    raise ValueError(f"Unknown EMBEDDING_PROVIDER: {p!r}. Use openai, huggingface, or ollama.")
