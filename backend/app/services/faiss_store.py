"""Build and query FAISS vector store from document chunks."""

from __future__ import annotations

import logging

import faiss
import numpy as np
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import Config
from app.services.embedding_cache import save_faiss, try_load_faiss
from app.services.embeddings_factory import get_embeddings

logger = logging.getLogger(__name__)


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    return vectors / norms


def chunk_text(text: str, cfg: type[Config] = Config) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=cfg.CHUNK_SIZE,
        chunk_overlap=cfg.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    return [Document(page_content=c, metadata={"chunk_index": i}) for i, c in enumerate(chunks)]


def build_or_load_index(
    report_id: str,
    text: str,
    cfg: type[Config] = Config,
) -> tuple[faiss.IndexFlatIP, list[Document], Embeddings]:
    cache_key = cfg.embedding_cache_id()
    emb = get_embeddings(cfg)
    cached = try_load_faiss(report_id, text, cache_key, cfg)
    if cached[0] is not None and cached[1] is not None:
        return cached[0], cached[1], emb

    docs = chunk_text(text, cfg)
    if not docs:
        raise ValueError("No text chunks produced from document")

    texts = [d.page_content for d in docs]
    vectors = np.array(emb.embed_documents(texts), dtype="float32")
    vectors = _normalize(vectors)
    dim = vectors.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(vectors)
    save_faiss(report_id, text, cache_key, index, docs, cfg)
    logger.info("Built FAISS index: %s chunks for report %s", len(docs), report_id)
    return index, docs, emb


def retrieve(
    query: str,
    index: faiss.IndexFlatIP,
    docs: list[Document],
    emb: Embeddings,
    k: int,
) -> list[Document]:
    q = np.array(emb.embed_query(query), dtype="float32").reshape(1, -1)
    q = _normalize(q)
    scores, idxs = index.search(q, min(k, len(docs)))
    out: list[Document] = []
    for rank, i in enumerate(idxs[0]):
        if i < 0:
            continue
        d = docs[i]
        meta = dict(d.metadata)
        meta["score"] = float(scores[0][rank])
        out.append(Document(page_content=d.page_content, metadata=meta))
    return out
