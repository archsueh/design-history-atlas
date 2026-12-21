#!/usr/bin/env python3
"""Resolve private question records to bibliographic source labels.

The raw JSONL may contain local absolute paths and parser file names. Those are
useful for local extraction but should not be rendered as the scholarly source.
This module maps records to a committed, path-free source catalog and keeps
physical PDF/OCR page locators.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "tools" / "source_catalog.json"

MEDIA_LABELS = {
    "scanned-ocr": "扫描影印/OCR",
    "text-pdf": "文本 PDF",
    "unknown": "底本类型待核",
}


def load_catalog(path: Path | None = None) -> dict[str, dict[str, Any]]:
    data = json.loads((path or CATALOG_PATH).read_text(encoding="utf-8"))
    by_prefix = {doc["shaPrefix"]: doc for doc in data.get("documents", []) if doc.get("shaPrefix")}
    by_legacy_id: dict[tuple[str, str], dict[str, Any]] = {}
    for doc in data.get("documents", []):
        for legacy_id in doc.get("legacyDocIds", []):
            for subject in doc.get("subjects", []):
                by_legacy_id[(subject, legacy_id)] = doc
    return {"by_prefix": by_prefix, "by_legacy_id": by_legacy_id, "raw": data}


def clean_file_title(file_name: str) -> str:
    stem = Path(file_name or "").stem
    return re.sub(r"^[0-9a-f]{8,12}-", "", stem).strip()


def page_number(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, str):
        match = re.search(r"\d+", value)
        if match:
            number = int(match.group(0))
            return number if number > 0 else None
    return None


def resolve_source(q: dict[str, Any], catalog: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a path-free citation locator for one parsed question."""
    catalog = catalog or load_catalog()
    source = q.get("source") or {}
    sha = str(source.get("sha256") or "")
    doc_id = str(source.get("docId") or "")
    subject = str(q.get("subject") or "")
    page = page_number(q.get("pageStart"))

    entry = None
    if sha:
        entry = catalog["by_prefix"].get(sha[:10])
    if entry is None and re.fullmatch(r"[0-9a-f]{8,12}", doc_id):
        entry = catalog["by_prefix"].get(doc_id[:10])
    if entry is None:
        entry = catalog["by_legacy_id"].get((subject, doc_id))

    if entry:
        title = entry["title"]
        short_title = entry.get("shortTitle") or title
        medium = entry.get("medium", "unknown")
        original_work = entry.get("originalWork", "")
        compiler_note = entry.get("bibliographicNote", "")
    else:
        title = clean_file_title(str(source.get("fileName") or doc_id)) or "未登记底本"
        short_title = title
        medium = "scanned-ocr" if doc_id == "ocr.txt" else "unknown"
        original_work = ""
        compiler_note = "该底本尚未登记到 source_catalog.json；书名、版次和出版项需回原 PDF 版权页核对。"

    locator_parts = []
    if page is not None:
        locator_parts.append(f"PDF p.{page}")
        if medium == "scanned-ocr":
            locator_parts.append(f"OCR p{page:04d}")
    locator = "；".join(locator_parts)

    return {
        "docId": entry.get("shaPrefix") if entry else doc_id,
        "title": title,
        "shortTitle": short_title,
        "originalWork": original_work,
        "medium": medium,
        "mediumLabel": MEDIA_LABELS.get(medium, MEDIA_LABELS["unknown"]),
        "page": page,
        "locator": locator,
        "bibliographicNote": compiler_note,
    }


def merge_source_refs(existing: list[dict[str, Any]] | None, incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    for ref in [*(existing or []), *incoming]:
        key = (ref.get("docId"), ref.get("page"), ref.get("title"))
        if key in seen:
            continue
        seen.add(key)
        merged.append(ref)
    return merged


def format_source_refs(refs: list[dict[str, Any]] | None, *, short: bool = True) -> str:
    parts = []
    for ref in refs or []:
        title = ref.get("shortTitle") if short else ref.get("title")
        locator = ref.get("locator") or ""
        parts.append(" · ".join(x for x in (title, locator) if x))
    return "；".join(dict.fromkeys(parts))
