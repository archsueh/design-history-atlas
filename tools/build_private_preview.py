#!/usr/bin/env python3
"""Build a local-only HTML preview with parsed private question-bank records.

This script never writes to data/ or dist source JSON. The output belongs in
private-data/ and must not be committed or published.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = [
    ROOT / "private-data" / "parsed-questions.jsonl",
    ROOT / "private-data" / "parsed-china-questions.jsonl",
]
DEFAULT_DIST = ROOT / "dist" / "index.html"
DEFAULT_OUT = ROOT / "private-data" / "设计史题库-私有解析版.html"


SOURCE_YEAR_RE = re.compile(r"(?:\d{4}|考研|研考|真题|联考|年研)")
SCHOOL_RE = re.compile(r"(?:大学|学院|联考)")
DELIMITER_REF_RE = re.compile(
    r"\s*[「【\[|｜]\s*"
    r"([^「」【】\[\]|｜]+?)"
    r"\s*[」】\]]?\s*[、；;]?\s*$"
)
PUNCTUATION_REF_RE = re.compile(
    r"(?<=[。！？；;])\s*"
    r"([^。！？；;]*(?:大学|学院)[^。！？；;]*"
    r"(?:\d{4}|考研|研考|真题|联考|年研)[^。！？；;]*)$"
)


def is_source_ref(text: str) -> bool:
    return bool(text and SCHOOL_RE.search(text) and SOURCE_YEAR_RE.search(text))


def split_exam_refs(text: str) -> list[str]:
    text = text.strip().strip("」】]").strip()
    parts = re.split(r"[；;]\s*", text)
    refs = []
    for part in parts:
        ref = part.strip(" 、，,「【[|｜」】]")
        if ref and is_source_ref(ref):
            refs.append(ref)
    return refs


def extract_trailing_exam_refs(question: str, exam_refs: list | None = None) -> tuple[str, list[str]]:
    """Move OCR-attached source labels out of question titles into examRefs.

    OCR often loses closing brackets, e.g. ``题干。「XX大学2013年研``. Only
    trailing fragments that look like school/exam attribution are removed;
    ordinary quoted terms and answer brackets are left untouched.
    """
    text = (question or "").strip()
    refs = list(exam_refs or [])

    for pattern in (DELIMITER_REF_RE, PUNCTUATION_REF_RE):
        match = pattern.search(text)
        if not match:
            continue
        tail = match.group(1).strip()
        if not is_source_ref(tail):
            continue
        extracted = split_exam_refs(tail)
        if not extracted:
            continue
        refs.extend(extracted)
        text = text[:match.start()].strip().rstrip("「【[|｜、；;").strip()
        break

    deduped_refs = list(dict.fromkeys(refs))
    return text, deduped_refs


def clean_question_record(q: dict) -> dict:
    q["question"], q["examRefs"] = extract_trailing_exam_refs(
        q.get("question", ""), q.get("examRefs", [])
    )
    return q


def dedupe_key(q: dict) -> str:
    text = q.get("question", "")
    text = re.sub(r"\[[^\]]*(?:大学|学院|研|联考)[^\]]*\]", "", text)
    text = re.sub(r"[\W_]+", "", text.lower(), flags=re.UNICODE)
    return f"{q.get('subject', 'world')}:{q.get('type', 'unknown')}:{text[:160]}"


def public_record(q: dict) -> dict:
    source = q.get("source") or {}
    return {
        "id": q["id"],
        "type": q.get("type", "unknown"),
        "subject": q.get("subject", "world"),
        "question": q.get("question", ""),
        "options": q.get("options", []),
        "answerText": q.get("answerText", ""),
        "explanation": q.get("explanation", ""),
        "chapter": q.get("chapter", ""),
        "section": q.get("section", ""),
        "examRefs": q.get("examRefs", []),
        "reviewStatus": q.get("reviewStatus", "needs_proofread"),
        "private": True,
        "sourceDoc": source.get("fileName") or source.get("docId") or "",
        "duplicateCount": q.get("duplicateCount", 1),
    }


def load_and_dedupe(paths: list[Path]) -> list[dict]:
    groups: dict[str, dict] = {}
    raw_count = 0
    for path in paths:
      for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw_count += 1
        q = clean_question_record(json.loads(line))
        key = dedupe_key(q)
        q["_key"] = key
        q["_score"] = len(q.get("answerText", "")) + len(q.get("explanation", ""))
        q["_sourceName"] = (q.get("source") or {}).get("fileName", "")
        existing = groups.get(key)
        if existing is None:
            q["_sources"] = {q["_sourceName"]}
            q["duplicateCount"] = 1
            groups[key] = q
            continue

        existing["duplicateCount"] += 1
        existing.setdefault("_sources", set()).add(q["_sourceName"])
        merged_refs = list(dict.fromkeys(
            (existing.get("examRefs") or []) + (q.get("examRefs") or [])
        ))
        existing["examRefs"] = merged_refs
        q["examRefs"] = merged_refs
        if not existing.get("chapter") and q.get("chapter"):
            existing["chapter"] = q["chapter"]
        if q.get("_score", 0) > existing.get("_score", 0):
            sources = existing.get("_sources", set())
            duplicate_count = existing.get("duplicateCount", 1)
            q["_sources"] = sources | {q["_sourceName"]}
            q["duplicateCount"] = duplicate_count
            groups[key] = q

    records = []
    for q in groups.values():
        q["sourceDocs"] = sorted(x for x in q.pop("_sources", set()) if x)
        for field in ("_key", "_score", "_sourceName"):
            q.pop(field, None)
        records.append(public_record(q))

    records.sort(key=lambda x: (x.get("subject", ""), x.get("chapter", ""), x.get("type", ""), x.get("question", "")))
    return records, raw_count


def inject(html: str, questions: list[dict]) -> str:
    payload = json.dumps(questions, ensure_ascii=False).replace("</", "<\\/")
    tag = f'<script id="private-question-data">window.PRIVATE_QUESTIONS={payload};</script>'
    if "</head>" in html:
        return html.replace("</head>", f"{tag}\n</head>", 1)
    return tag + html


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, action="append", help="JSONL input; repeat for multiple banks")
    parser.add_argument("--dist", type=Path, default=DEFAULT_DIST)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    inputs = args.input or [p for p in DEFAULT_INPUTS if p.exists()]
    missing = [str(p) for p in inputs if not p.exists()]
    if missing:
        raise SystemExit(f"missing parsed questions: {missing}")
    if not args.dist.exists():
        raise SystemExit(f"missing built html: {args.dist}; run tools/build.py first")

    questions, raw_count = load_and_dedupe(inputs)
    html = inject(args.dist.read_text(encoding="utf-8"), questions)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")

    counts = Counter(q["type"] for q in questions)
    subjects = Counter(q["subject"] for q in questions)
    print(f"raw input: {raw_count} records from {len(inputs)} files")
    print(f"deduped: {len(questions)} questions -> {args.out}")
    print("subjects:", dict(subjects))
    print("types:", dict(counts))
    print("size:", args.out.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
