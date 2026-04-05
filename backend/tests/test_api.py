"""Sample API tests (no live LLM calls)."""

from __future__ import annotations

import io


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_upload_rejects_empty(client):
    r = client.post("/upload")
    assert r.status_code == 400


def test_upload_accepts_text_pdf_placeholder(client, monkeypatch):
    """Upload validation without real PDF binary: patch extract to return text."""

    import app.routes.reports as reports_mod

    def fake_extract(path, cfg=None):
        return "Patient: Demo\nGlucose 90 mg/dL\nWBC 7.2\n" * 5

    monkeypatch.setattr(reports_mod, "extract_text", fake_extract)

    data = {
        "file": (io.BytesIO(b"%PDF-1.4 fake"), "report.pdf"),
    }
    r = client.post("/upload", data=data, content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()
    body = r.get_json()
    assert "report_id" in body
    assert body["char_count"] > 50


def test_analyze_requires_openai_when_openai_llm(client, monkeypatch):
    from app.config import Config
    import app.routes.reports as reports_mod

    monkeypatch.setattr(Config, "OPENAI_API_KEY", None)
    monkeypatch.setattr(Config, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(Config, "EMBEDDING_PROVIDER", "openai")

    def fake_extract(path, cfg=None):
        return "HbA1c 5.6%\nLDL 110 mg/dL\n" * 10

    monkeypatch.setattr(reports_mod, "extract_text", fake_extract)

    up = client.post(
        "/upload",
        data={"file": (io.BytesIO(b"%PDF"), "x.pdf")},
        content_type="multipart/form-data",
    )
    rid = up.get_json()["report_id"]
    r = client.post("/analyze", json={"report_id": rid})
    assert r.status_code == 503
    assert "OPENAI_API_KEY" in (r.get_json().get("detail") or "")


def test_analyze_requires_groq_key_when_groq_llm(client, monkeypatch):
    from app.config import Config
    import app.routes.reports as reports_mod

    monkeypatch.setattr(Config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(Config, "GROQ_API_KEY", None)
    monkeypatch.setattr(Config, "EMBEDDING_PROVIDER", "ollama")

    def fake_extract(path, cfg=None):
        return "HbA1c 5.6%\nLDL 110 mg/dL\n" * 10

    monkeypatch.setattr(reports_mod, "extract_text", fake_extract)

    up = client.post(
        "/upload",
        data={"file": (io.BytesIO(b"%PDF"), "x.pdf")},
        content_type="multipart/form-data",
    )
    rid = up.get_json()["report_id"]
    r = client.post("/analyze", json={"report_id": rid})
    assert r.status_code == 503
    assert "GROQ_API_KEY" in (r.get_json().get("detail") or "")
