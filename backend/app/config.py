"""Application configuration from environment variables."""

from __future__ import annotations

import os
from pathlib import Path


def _env_bool(key: str, default: bool = False) -> bool:
    v = os.getenv(key)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


class Config:
    """Flask and service configuration."""

    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-change-in-production")
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
    API_AUTH_KEY: str | None = os.getenv("API_AUTH_KEY")

    # LLM: "groq" (fast free-tier API), "ollama" (local), or "openai" (optional)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")

    # Embeddings: "huggingface" (local, default), "ollama" (local), or "openai" (optional)
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "huggingface").strip().lower()
    OPENAI_EMBEDDING_MODEL: str = os.getenv(
        "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
    )
    HUGGINGFACE_EMBEDDING_MODEL: str = os.getenv(
        "HUGGINGFACE_EMBEDDING_MODEL", "all-MiniLM-L6-v2"
    )
    OLLAMA_EMBED_MODEL: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOAD_DIR: Path = DATA_DIR / "uploads"
    CACHE_DIR: Path = DATA_DIR / "cache" / "embeddings"

    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "25"))
    ALLOWED_EXTENSIONS: frozenset[str] = frozenset({"pdf", "png", "jpg", "jpeg", "tiff", "tif", "webp"})

    # Chunking
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "900"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "6"))

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

    USE_OCR_FOR_SCANNED_PDF: bool = _env_bool("USE_OCR_FOR_SCANNED_PDF", True)

    @classmethod
    def ensure_dirs(cls) -> None:
        cls.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        cls.CACHE_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def cors_list(cls) -> list[str]:
        return [o.strip() for o in cls.CORS_ORIGINS.split(",") if o.strip()]

    @classmethod
    def embedding_cache_id(cls) -> str:
        """Stable id for FAISS disk cache (provider + model)."""
        if cls.EMBEDDING_PROVIDER == "openai":
            return f"openai:{cls.OPENAI_EMBEDDING_MODEL}"
        if cls.EMBEDDING_PROVIDER == "huggingface":
            return f"huggingface:{cls.HUGGINGFACE_EMBEDDING_MODEL}"
        if cls.EMBEDDING_PROVIDER == "ollama":
            return f"ollama:{cls.OLLAMA_EMBED_MODEL}"
        return f"{cls.EMBEDDING_PROVIDER}:unknown"

    @classmethod
    def ai_pipeline_ready(cls) -> tuple[bool, str | None]:
        """Whether analyze/ask can run with current env."""
        if cls.LLM_PROVIDER == "openai" and not cls.OPENAI_API_KEY:
            return False, "LLM_PROVIDER=openai requires OPENAI_API_KEY"
        if cls.LLM_PROVIDER == "groq" and not cls.GROQ_API_KEY:
            return False, "LLM_PROVIDER=groq requires GROQ_API_KEY (free at https://console.groq.com)"
        if cls.LLM_PROVIDER not in ("openai", "ollama", "groq"):
            return False, f"Invalid LLM_PROVIDER={cls.LLM_PROVIDER!r}"
        if cls.EMBEDDING_PROVIDER == "openai" and not cls.OPENAI_API_KEY:
            return False, "EMBEDDING_PROVIDER=openai requires OPENAI_API_KEY"
        if cls.EMBEDDING_PROVIDER == "huggingface":
            try:
                import sentence_transformers  # noqa: F401
            except ImportError:
                return (
                    False,
                    "EMBEDDING_PROVIDER=huggingface requires sentence-transformers "
                    "(pip install sentence-transformers)",
                )
        if cls.EMBEDDING_PROVIDER not in ("openai", "huggingface", "ollama"):
            return False, f"Invalid EMBEDDING_PROVIDER={cls.EMBEDDING_PROVIDER!r}"
        return True, None
