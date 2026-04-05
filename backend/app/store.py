"""In-memory report registry (per-process). Use Redis in multi-worker production."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any


@dataclass
class ReportRecord:
    report_id: str
    filename: str
    text: str
    meta: dict[str, Any]


_lock = threading.Lock()
_reports: dict[str, ReportRecord] = {}


def save_report(record: ReportRecord) -> None:
    with _lock:
        _reports[record.report_id] = record


def get_report(report_id: str) -> ReportRecord | None:
    with _lock:
        return _reports.get(report_id)


def delete_report(report_id: str) -> None:
    with _lock:
        _reports.pop(report_id, None)
