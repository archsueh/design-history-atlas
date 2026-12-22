#!/usr/bin/env python3
"""Conservative display-layer repairs for OCR fill-in-the-blank stems.

Scanned answer books often lose blank lines.  The parser then concatenates
fragments such as "还有" + "和" into "还有和".  We do not rewrite the raw JSONL;
this module only adds visible placeholders and review flags during the private
build.  Position inference is deliberately limited to high-confidence syntax.
"""

from __future__ import annotations

import re
from typing import Any

BLANK_RE = re.compile(r"_{2,}|＿{2,}|（\s*）|\(\s*\)|□+")
CONJUNCTIONS = "和与及"
CONJUNCTION_GAP_RE = re.compile(
    rf"(还有|主要有|其中主要有|包括|可分为|分为|有|是|为)([{CONJUNCTIONS}])"
)
TERMINAL_CONJUNCTION_RE = re.compile(rf"[{CONJUNCTIONS}]$")
TERMINAL_CUE_RE = re.compile(
    r"(?:还有|主要有|其中主要有|包括|可分为|分为|有|是|为|称为|称作|叫做|叫作|"
    r"形成|写成|誉为|称为“[^”]{0,12}”)$"
)
PLACEHOLDER = "______"


def has_blank_marker(question: str) -> bool:
    return bool(BLANK_RE.search(question or ""))


def repair_fill_question(q: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with inferred blank markers for malformed fill stems."""
    if q.get("type") != "fill":
        return q

    stem = str(q.get("question", "")).strip()
    if not stem or has_blank_marker(stem):
        return q

    codes: list[str] = []

    if CONJUNCTION_GAP_RE.search(stem):
        stem = CONJUNCTION_GAP_RE.sub(
            lambda m: f"{m.group(1)}{PLACEHOLDER}{m.group(2)}{PLACEHOLDER}",
            stem,
            count=1,
        )
        codes.append("conjunction-slots")
    elif TERMINAL_CONJUNCTION_RE.search(stem):
        stem = f"{stem}{PLACEHOLDER}"
        codes.append("terminal-conjunction-slot")
    elif TERMINAL_CUE_RE.search(stem):
        stem = f"{stem}{PLACEHOLDER}"
        codes.append("terminal-slot")
    else:
        codes.append("blank-position-unknown")

    repaired = dict(q)
    repaired["question"] = stem
    repaired["fillBlankLoss"] = True
    repaired["fillRepairCodes"] = codes
    return repaired
