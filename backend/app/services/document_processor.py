"""Extract and clean text from PDFs and images (OCR when needed)."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image

from app.config import Config

logger = logging.getLogger(__name__)


def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _ocr_image(path: Path) -> str:
    import pytesseract

    img = Image.open(path).convert("RGB")
    return pytesseract.image_to_string(img, lang="eng")


def _extract_pdf_native(pdf_path: Path) -> str:
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        logger.warning("PyMuPDF could not open PDF (may be corrupt or invalid): %s", e)
        return ""
    parts: list[str] = []
    try:
        for page in doc:
            parts.append(page.get_text("text") or "")
    finally:
        doc.close()
    return "\n\n".join(parts)


def _pdf_needs_ocr(text: str, min_chars_per_page_hint: int = 50) -> bool:
    stripped = text.strip()
    if len(stripped) < min_chars_per_page_hint:
        return True
    alpha_ratio = sum(c.isalpha() for c in stripped) / max(len(stripped), 1)
    return alpha_ratio < 0.15


def _ocr_pdf_pages(pdf_path: Path, max_pages: int = 30) -> str:
    from pdf2image import convert_from_path
    import pytesseract

    images = convert_from_path(
        str(pdf_path),
        first_page=1,
        last_page=max_pages,
        dpi=200,
    )
    chunks: list[str] = []
    for i, pil in enumerate(images):
        try:
            chunks.append(pytesseract.image_to_string(pil, lang="eng"))
        except Exception as e:
            logger.warning("OCR failed on page %s: %s", i + 1, e)
    return "\n\n".join(chunks)


def extract_text(file_path: Path, cfg: type[Config] = Config) -> str:
    """
    Load document and return cleaned plain text.
    Uses native PDF text when sufficient; otherwise OCR (configurable).
    """
    suffix = file_path.suffix.lower().lstrip(".")
    if suffix in {"png", "jpg", "jpeg", "tiff", "tif", "webp"}:
        raw = _ocr_image(file_path)
        return _clean_text(raw)

    if suffix == "pdf":
        native = _extract_pdf_native(file_path)
        if cfg.USE_OCR_FOR_SCANNED_PDF and _pdf_needs_ocr(native):
            logger.info("PDF appears scanned or low text; running OCR")
            ocr_text = _ocr_pdf_pages(file_path)
            if len(ocr_text.strip()) > len(native.strip()):
                return _clean_text(ocr_text)
        return _clean_text(native)

    raise ValueError(f"Unsupported file type: {suffix}")
