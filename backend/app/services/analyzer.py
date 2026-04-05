"""Structured analysis: summary, insights, risks, abnormal values, keywords."""

from __future__ import annotations

import logging
import re
from typing import Any

from app.config import Config
from app.services import llm_client
from app.services.faiss_store import build_or_load_index, retrieve

logger = logging.getLogger(__name__)

ANALYSIS_SYSTEM = """You analyze medical lab or imaging reports for layperson-friendly explanation.
Extract structured information. Use null for unknown fields.
Fields:
- summary: 2-4 sentence neutral summary of what the document contains.
- key_insights: array of strings, important findings (not diagnosis).
- risk_flags: array of objects with keys: label (string), severity ("low"|"moderate"|"informational"), rationale (string). Only flag items explicitly suggested by the text or clearly out-of-range; otherwise empty array.
- abnormal_values: array of objects: test_name, value_or_finding, context, flag ("high"|"low"|"abnormal"|"borderline"|"unclear").
- medical_keywords: array of unique medical terms mentioned (tests, conditions, anatomy) max 25.
- confidence: number 0-1 your confidence in the extraction quality given the text.
- disclaimer: short reminder that this is not medical advice.

Do not invent values not present in the text."""


def _heuristic_abnormal_snippets(text: str, max_snippets: int = 12) -> list[dict[str, str]]:
    """Lightweight pattern hints to complement LLM (resume demo / transparency)."""
    patterns = [
        (r"\b(H|High|HIGH)\b[:\s]+([^\n,]{1,80})", "high"),
        (r"\b(L|Low|LOW)\b[:\s]+([^\n,]{1,80})", "low"),
        (r"\*\s*([A-Za-z][A-Za-z0-9\s]{2,40})\s*H\b", "high"),
        (r"\*\s*([A-Za-z][A-Za-z0-9\s]{2,40})\s*L\b", "low"),
        (r"(?:elevated|abnormal|critical)\s+([^\n.]{1,100})", "abnormal"),
    ]
    found: list[dict[str, str]] = []
    for pat, flag in patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            snippet = (m.group(2) if m.lastindex and m.lastindex >= 2 else m.group(0)).strip()
            if len(snippet) < 3:
                continue
            found.append(
                {
                    "test_name": "pattern_match",
                    "value_or_finding": snippet[:200],
                    "context": "heuristic",
                    "flag": flag,
                }
            )
            if len(found) >= max_snippets:
                return found
    return found


def analyze_report(
    report_id: str,
    full_text: str,
    cfg: type[Config] = Config,
) -> dict[str, Any]:
    index, docs, emb = build_or_load_index(report_id, full_text, cfg)
    retrieval_query = (
        "Key results, reference ranges, abnormal flags, impressions, diagnoses wording, "
        "medications, and recommendations."
    )
    ctx_docs = retrieve(retrieval_query, index, docs, emb, cfg.RAG_TOP_K)
    context = "\n\n---\n\n".join(d.page_content for d in ctx_docs)

    user = f"""Document excerpts (may be partial):\n{context}\n\n---\n\nFull document length: {len(full_text)} chars.
Use both excerpts and your understanding; do not fabricate specific numbers not in the excerpts or typical doc structure.

Full document for cross-check (truncated if very long):\n{full_text[:12000]}"""

    data = llm_client.invoke_json(cfg, ANALYSIS_SYSTEM, user, temperature=0.15)

    heur = _heuristic_abnormal_snippets(full_text)
    if heur and isinstance(data.get("abnormal_values"), list):
        data["abnormal_values"] = data["abnormal_values"] + heur
    elif heur:
        data["abnormal_values"] = heur

    data["rag_chunks_used"] = len(ctx_docs)
    data["report_id"] = report_id
    return data


def answer_question(
    report_id: str,
    full_text: str,
    question: str,
    cfg: type[Config] = Config,
) -> dict[str, Any]:
    index, docs, emb = build_or_load_index(report_id, full_text, cfg)
    ctx_docs = retrieve(question, index, docs, emb, cfg.RAG_TOP_K)
    context = "\n\n".join(
        f"[chunk {d.metadata.get('chunk_index', '?')}, score={d.metadata.get('score', 0):.3f}]\n{d.page_content}"
        for d in ctx_docs
    )
    system = (
        "Answer using only the provided report context when possible. "
        "If the answer is not in the context, say you cannot find it in the uploaded report. "
        "Keep answers concise. No diagnosis or treatment prescriptions."
    )
    user = f"Context:\n{context}\n\nQuestion: {question}"
    answer = llm_client.invoke_text(cfg, system, user, temperature=0.2)
    avg_score = (
        sum(d.metadata.get("score", 0) for d in ctx_docs) / max(len(ctx_docs), 1)
        if ctx_docs
        else 0.0
    )
    return {
        "answer": answer,
        "citations": [
            {"chunk_index": d.metadata.get("chunk_index"), "score": d.metadata.get("score")}
            for d in ctx_docs
        ],
        "retrieval_confidence_hint": round(min(1.0, max(0.0, avg_score)), 3),
    }
