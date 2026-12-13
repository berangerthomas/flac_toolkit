"""Helpers for distinguishing stored FLAC MD5 values from calculated ones."""

import math
from collections.abc import Iterable, Mapping
from typing import Any


def md5_is_set(value: Any) -> bool:
    """Return whether a value contains a non-zero MD5 signature."""
    if value is None:
        return False
    if isinstance(value, int):
        return value != 0
    if isinstance(value, (bytes, bytearray)):
        return any(value)
    try:
        if math.isnan(value):
            return False
    except (TypeError, ValueError):
        pass
    text = str(value).strip().lower()
    if text in {"", "nan", "<na>"}:
        return False
    if text.startswith("0x"):
        text = text[2:]
    return bool(text) and any(char != "0" for char in text)


def summarize_audio_md5(records: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Summarize stored and recalculated audio MD5 coverage.

    Accepts raw validation results (with nested ``metrics``) or flattened
    report rows (where MD5 fields are at the top level).
    """
    total = stored = stored_missing = stored_unknown = 0
    calculated = calculation_unavailable = mismatches = 0

    for record in records:
        total += 1
        metrics = record.get("metrics", record)
        if not isinstance(metrics, Mapping):
            metrics = {}

        header = metrics.get("md5_header")
        audio_md5 = metrics.get("md5_calculated")
        if "md5_header" not in metrics:
            stored_unknown += 1
        elif md5_is_set(header):
            stored += 1
        else:
            stored_missing += 1

        if md5_is_set(audio_md5):
            calculated += 1
            if md5_is_set(header) and str(header).lower() != str(audio_md5).lower():
                mismatches += 1
        else:
            calculation_unavailable += 1

    return {
        "total": total,
        "stored": stored,
        "stored_missing": stored_missing,
        "stored_unknown": stored_unknown,
        "calculated": calculated,
        "calculation_unavailable": calculation_unavailable,
        "mismatches": mismatches,
    }
