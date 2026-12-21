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
DEFAULT_INPUT = ROOT / "private-data" / "parsed-questions.jsonl"
DEFAULT_DIST = ROOT / "dist" / "index.html"
DEFAULT_OUT = ROOT / "private-data" / "设计史题库-私有解析版.html"


def dedupe_key(q: dict) -> str:
    text = q.get("question", "")
    text = re.sub(r"\[[^\]]*(?:大学|学院|研|联考)[^\]]*\]", "", text)
    text = re.sub(r"[\W_]+", "", text.lower(), flags=re.UNICODE)
    return f"{q.get('type', 'unknown')}:{text[:160]}"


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


def load_and_dedupe(path: Path) -> list[dict]:
    groups: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        q = json.loads(line)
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

    records.sort(key=lambda x: (x.get("chapter", ""), x.get("type", ""), x.get("question", "")))
    return records


def inject(html: str, questions: list[dict]) -> str:
    payload = json.dumps(questions, ensure_ascii=False).replace("</", "<\\/")
    tag = f'<script id="private-question-data">window.PRIVATE_QUESTIONS={payload};</script>'
    if "</head>" in html:
        return html.replace("</head>", f"{tag}\n</head>", 1)
    return tag + html


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--dist", type=Path, default=DEFAULT_DIST)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if not args.input.exists():
        raise SystemExit(f"missing parsed questions: {args.input}")
    if not args.dist.exists():
        raise SystemExit(f"missing built html: {args.dist}; run tools/build.py first")

    questions = load_and_dedupe(args.input)
    html = inject(args.dist.read_text(encoding="utf-8"), questions)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")

    counts = Counter(q["type"] for q in questions)
    print(f"raw input: {sum(1 for _ in args.input.open(encoding='utf-8'))} records")
    print(f"deduped: {len(questions)} questions -> {args.out}")
    print("types:", dict(counts))
    print("size:", args.out.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
