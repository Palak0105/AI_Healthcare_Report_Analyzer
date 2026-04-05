"""Upload, analyze, and Q&A endpoints."""

from __future__ import annotations

import logging
import uuid

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from app.config import Config
from app.services import analyzer as analyzer_svc
from app.services.document_processor import extract_text
from app.store import ReportRecord, get_report, save_report

logger = logging.getLogger(__name__)

reports_bp = Blueprint("reports", __name__)


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def _optional_auth():
    if not Config.API_AUTH_KEY:
        return None
    if request.headers.get("X-API-Key") != Config.API_AUTH_KEY:
        return jsonify({"error": "Invalid or missing X-API-Key"}), 401
    return None


@reports_bp.post("/upload")
def upload():
    bad = _optional_auth()
    if bad is not None:
        return bad
    cfg: type[Config] = Config
    if "file" not in request.files:
        return jsonify({"error": "Missing file field"}), 400
    f = request.files["file"]
    if not f or not f.filename:
        return jsonify({"error": "Empty filename"}), 400
    if not _allowed_file(f.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    ext = secure_filename(f.filename).rsplit(".", 1)[-1].lower()
    report_id = str(uuid.uuid4())
    name = secure_filename(f.filename)
    path = cfg.UPLOAD_DIR / f"{report_id}.{ext}"
    f.save(path)

    try:
        text = extract_text(path, cfg)
    except Exception as e:
        logger.exception("Document processing failed")
        path.unlink(missing_ok=True)
        return jsonify({"error": "Failed to process document", "detail": str(e)}), 422

    if not text or len(text.strip()) < 20:
        path.unlink(missing_ok=True)
        return jsonify({"error": "Extracted text too short; try a clearer scan or different format"}), 422

    preview = text[:2000]
    record = ReportRecord(
        report_id=report_id,
        filename=name,
        text=text,
        meta={"path": str(path), "extension": ext},
    )
    save_report(record)

    return jsonify(
        {
            "report_id": report_id,
            "filename": name,
            "char_count": len(text),
            "preview": preview,
        }
    ), 201


@reports_bp.post("/analyze")
def analyze():
    bad = _optional_auth()
    if bad is not None:
        return bad
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")
    if not report_id:
        return jsonify({"error": "report_id required"}), 400
    rec = get_report(report_id)
    if not rec:
        return jsonify({"error": "Unknown report_id"}), 404
    ok, reason = Config.ai_pipeline_ready()
    if not ok:
        return jsonify({"error": "AI pipeline not configured", "detail": reason}), 503

    try:
        result = analyzer_svc.analyze_report(report_id, rec.text, Config)
    except Exception as e:
        logger.exception("Analyze failed")
        return jsonify({"error": "Analysis failed", "detail": str(e)}), 500

    return jsonify(result), 200


@reports_bp.post("/ask")
def ask():
    bad = _optional_auth()
    if bad is not None:
        return bad
    data = request.get_json(silent=True) or {}
    report_id = data.get("report_id")
    message = (data.get("message") or data.get("question") or "").strip()
    if not report_id:
        return jsonify({"error": "report_id required"}), 400
    if not message:
        return jsonify({"error": "message required"}), 400
    rec = get_report(report_id)
    if not rec:
        return jsonify({"error": "Unknown report_id"}), 404
    ok, reason = Config.ai_pipeline_ready()
    if not ok:
        return jsonify({"error": "AI pipeline not configured", "detail": reason}), 503

    try:
        out = analyzer_svc.answer_question(report_id, rec.text, message, Config)
    except Exception as e:
        logger.exception("Ask failed")
        return jsonify({"error": "Q&A failed", "detail": str(e)}), 500

    return jsonify({"report_id": report_id, **out}), 200
