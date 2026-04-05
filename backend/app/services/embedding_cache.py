"""Disk cache for FAISS indices keyed by content hash."""

from __future__ import annotations

import hashlib
import json
import logging
import pickle
from pathlib import Path

import faiss
from langchain_core.documents import Document

from app.config import Config

logger = logging.getLogger(__name__)


def _hash_payload(text: str, embedding_model: str) -> str:
    h = hashlib.sha256()
    h.update(embedding_model.encode())
    h.update(b"\0")
    h.update(text.encode("utf-8", errors="replace"))
    return h.hexdigest()


def cache_paths(report_id: str, content_hash: str, cfg: type[Config] = Config) -> tuple[Path, Path]:
    base = cfg.CACHE_DIR / report_id
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{content_hash}.faiss", base / f"{content_hash}.pkl"


def try_load_faiss(
    report_id: str,
    text: str,
    embedding_model: str,
    cfg: type[Config] = Config,
) -> tuple[faiss.IndexFlatIP | None, list[Document] | None]:
    ch = _hash_payload(text, embedding_model)
    fpath, ppath = cache_paths(report_id, ch, cfg)
    if not fpath.is_file() or not ppath.is_file():
        return None, None
    try:
        index = faiss.read_index(str(fpath))
        with ppath.open("rb") as f:
            docs = pickle.load(f)
        logger.info("Loaded FAISS cache for report %s", report_id)
        return index, docs
    except Exception as e:
        logger.warning("Failed to load embedding cache: %s", e)
        return None, None


def save_faiss(
    report_id: str,
    text: str,
    embedding_model: str,
    index: faiss.IndexFlatIP,
    docs: list[Document],
    cfg: type[Config] = Config,
) -> None:
    ch = _hash_payload(text, embedding_model)
    fpath, ppath = cache_paths(report_id, ch, cfg)
    faiss.write_index(index, str(fpath))
    with ppath.open("wb") as f:
        pickle.dump(docs, f)
    meta = fpath.parent / "latest.json"
    meta.write_text(json.dumps({"content_hash": ch, "embedding_model": embedding_model}))
