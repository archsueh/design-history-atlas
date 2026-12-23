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

from fill_block_repair import expand_structural_fill_records, has_embedded_fill_block
from fill_repair import repair_fill_answer_separators, repair_fill_question
from ocr_blank_repair import repair_ocr_blank_positions
from provenance import load_catalog, merge_source_refs, resolve_source
from source_block_repair import expand_structural_choice_records

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = [
    ROOT / "private-data" / "parsed-questions.jsonl",
    ROOT / "private-data" / "parsed-china-questions.jsonl",
]
DEFAULT_DIST = ROOT / "dist" / "index.html"
DEFAULT_OUT = ROOT / "private-data" / "设计史题库-私有解析版.html"
CORRECTIONS_PATH = ROOT / "tools" / "ocr_corrections.json"
SOURCE_CATALOG = load_catalog()
MINDMAP_TREE_DIR = ROOT / "private-data" / "mindmap-trees"
TIMELINE_PATH = ROOT / "private-data" / "design-timeline.json"
CORRECTABLE_FIELDS = ("question", "answerText", "explanation", "chapter", "section")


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
CHOICE_MARKER_RE = re.compile(r"(?<![A-Za-z])([A-D])\s*[．.、]\s*")
ANSWER_KEY_BLOB_RE = re.compile(r"^\s*(?:[A-D]{4,}\s*[．.。、]?\s*)+")


def load_ocr_corrections() -> list[dict]:
    data = json.loads(CORRECTIONS_PATH.read_text(encoding="utf-8"))
    rules = []
    for rule in data.get("rules", []):
        rules.append({**rule, "regex": re.compile(rule["pattern"])})
    return rules


OCR_CORRECTION_RULES = load_ocr_corrections()


def apply_ocr_corrections(q: dict) -> dict:
    count = 0

    def correct_text(text: str) -> str:
        nonlocal count
        for rule in OCR_CORRECTION_RULES:
            text, changed = rule["regex"].subn(rule["replacement"], text)
            count += changed
        return text

    for field in CORRECTABLE_FIELDS:
        text = q.get(field)
        if not isinstance(text, str) or not text:
            continue
        q[field] = correct_text(text)

    for option in q.get("options") or []:
        if isinstance(option, dict) and isinstance(option.get("text"), str):
            option["text"] = correct_text(option["text"])

    if count:
        q["correctionCount"] = q.get("correctionCount", 0) + count
    return q


def split_inline_choice_options(q: dict) -> dict:
    """Split OCR choice options that were captured as one A-D text blob."""
    if q.get("type") != "choice":
        return q
    options = q.get("options") or []
    if len(options) != 1:
        return q

    raw_option = options[0]
    raw = raw_option.get("text", "") if isinstance(raw_option, dict) else str(raw_option)
    if not isinstance(raw, str) or len(raw) < 8:
        return q

    markers = list(CHOICE_MARKER_RE.finditer(raw))
    letters = [m.group(1) for m in markers]
    segments: list[tuple[str, str]] = []

    if letters[:4] == ["A", "B", "C", "D"]:
        for i, marker in enumerate(markers[:4]):
            end = markers[i + 1].start() if i + 1 < 4 else len(raw)
            segments.append((marker.group(1), raw[marker.end():end].strip()))
    elif letters[:3] == ["B", "C", "D"]:
        first = markers[0]
        segments.append(("A", raw[:first.start()].strip()))
        for i, marker in enumerate(markers[:3]):
            end = markers[i + 1].start() if i + 1 < 3 else len(raw)
            segments.append((marker.group(1), raw[marker.end():end].strip()))

    segments = [(key, text) for key, text in segments if text]
    if len(segments) >= 3:
        q["options"] = [{"key": key, "text": text} for key, text in segments]
    return q


def strip_answer_key_blob(q: dict) -> dict:
    """Mark and remove answer-key runs accidentally joined to explanations."""
    if q.get("type") != "choice" or not isinstance(q.get("answerText"), str):
        return q
    answer = q["answerText"]
    match = ANSWER_KEY_BLOB_RE.match(answer)
    if not match:
        return q
    rest = answer[match.end():].strip()
    blob = answer[:match.end()].strip()
    q["answerKeyBlob"] = blob
    q["answerText"] = rest
    compact_blob = re.sub(r"[\W_]+", "", blob)
    embedded_questions = re.search(r"\n\s*\d+\s*[（(．.]", q.get("explanation", ""))
    if len(compact_blob) >= 6 or len(rest) < 20 or embedded_questions:
        q["reviewStatus"] = "needs_structural_split"
    return q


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
    q = split_inline_choice_options(q)
    q = strip_answer_key_blob(q)
    q = apply_ocr_corrections(q)
    if q.get("type") == "fill" and has_embedded_fill_block(q):
        q["reviewStatus"] = "needs_structural_split"
    return q


def dedupe_key(q: dict) -> str:
    text = q.get("question", "")
    text = re.sub(r"\[[^\]]*(?:大学|学院|研|联考)[^\]]*\]", "", text)
    text = re.sub(r"[\W_]+", "", text.lower(), flags=re.UNICODE)
    return f"{q.get('subject', 'world')}:{q.get('type', 'unknown')}:{text[:160]}"


def public_record(q: dict) -> dict:
    raw_source_refs = q.get("sourceRefs") or [resolve_source(q, SOURCE_CATALOG)]
    first_ref = raw_source_refs[0] if raw_source_refs else {}
    source_refs = [public_source_ref(ref) for ref in raw_source_refs]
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
        "correctionCount": q.get("correctionCount", 0),
        "fillBlankLoss": q.get("fillBlankLoss", False),
        "fillRepairCodes": q.get("fillRepairCodes", []),
        "answerRepairCodes": q.get("answerRepairCodes", []),
        "answerKeyBlob": q.get("answerKeyBlob", ""),
        "sourceRebuild": q.get("sourceRebuild", {}),
        "private": True,
        "sourceDocId": first_ref.get("docId", ""),
        "sourcePage": first_ref.get("page"),
        "sourceLocator": first_ref.get("locator", ""),
        "sourceRefs": source_refs,
        "duplicateCount": q.get("duplicateCount", 1),
    }


def load_and_dedupe(paths: list[Path]) -> list[dict]:
    groups: dict[str, dict] = {}
    raw_count = 0
    for path in paths:
      raw_records = []
      for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw_count += 1
        parsed_record = json.loads(line)
        expanded_records = expand_structural_choice_records([parsed_record])
        raw_records.extend(expand_structural_fill_records(expanded_records))
      for raw_record in raw_records:
        q = clean_question_record(raw_record)
        key = dedupe_key(q)
        source_ref = resolve_source(q, SOURCE_CATALOG)
        q["_key"] = key
        q["_score"] = len(q.get("answerText", "")) + len(q.get("explanation", ""))
        q["_sourceRefs"] = [source_ref]
        existing = groups.get(key)
        if existing is None:
            q["duplicateCount"] = 1
            groups[key] = q
            continue

        existing["duplicateCount"] += 1
        existing["_sourceRefs"] = merge_source_refs(
            existing.get("_sourceRefs"), [source_ref]
        )
        merged_refs = list(dict.fromkeys(
            (existing.get("examRefs") or []) + (q.get("examRefs") or [])
        ))
        existing["examRefs"] = merged_refs
        q["examRefs"] = merged_refs
        if not existing.get("chapter") and q.get("chapter"):
            existing["chapter"] = q["chapter"]
        if q.get("_score", 0) > existing.get("_score", 0):
            duplicate_count = existing.get("duplicateCount", 1)
            q["_sourceRefs"] = merge_source_refs(
                existing.get("_sourceRefs"), [source_ref]
            )
            q["duplicateCount"] = duplicate_count
            groups[key] = q

    records = []
    for raw_q in groups.values():
        q = repair_fill_question(raw_q)
        q = repair_fill_answer_separators(q)
        q = repair_ocr_blank_positions(q)
        q["sourceRefs"] = q.pop("_sourceRefs", [])
        for field in ("_key", "_score"):
            q.pop(field, None)
        records.append(public_record(q))

    records.sort(key=lambda x: (x.get("subject", ""), x.get("chapter", ""), x.get("type", ""), x.get("question", "")))
    return records, raw_count


def public_source_ref(ref: dict) -> dict:
    if ref.get("docId") in SOURCE_CATALOG["by_prefix"]:
        return {"docId": ref.get("docId", ""), "page": ref.get("page")}
    keys = (
        "docId", "title", "shortTitle", "originalWork", "medium",
        "mediumLabel", "page", "locator"
    )
    return {key: ref.get(key, "") for key in keys}


def load_private_mindmap_trees() -> dict:
    """Load hand/tool-structured mind-map JSON; never embed PDF page bitmaps."""
    trees = []
    if MINDMAP_TREE_DIR.exists():
        for path in sorted(MINDMAP_TREE_DIR.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            trees.extend(data.get("trees", []))
    return {"trees": trees}


def load_private_timeline() -> dict:
    if not TIMELINE_PATH.exists():
        return {"movements": []}
    return json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))


def inject(
    html: str,
    questions: list[dict],
    catalog: dict,
    mindmap_trees: dict,
    timeline: dict,
) -> str:
    question_payload = json.dumps(questions, ensure_ascii=False).replace("</", "<\\/")
    catalog_payload = json.dumps(catalog, ensure_ascii=False).replace("</", "<\\/")
    mindmap_payload = json.dumps(mindmap_trees, ensure_ascii=False).replace("</", "<\\/")
    timeline_payload = json.dumps(timeline, ensure_ascii=False).replace("</", "<\\/")
    tags = (
        f'<script id="private-source-catalog">window.PRIVATE_SOURCE_CATALOG={catalog_payload};</script>\n'
        f'<script id="private-mindmap-tree-data">window.PRIVATE_MINDMAP_TREES={mindmap_payload};</script>\n'
        f'<script id="private-design-timeline-data">window.PRIVATE_DESIGN_TIMELINE={timeline_payload};</script>\n'
        f'<script id="private-question-data">window.PRIVATE_QUESTIONS={question_payload};</script>'
    )
    if "</head>" in html:
        return html.replace("</head>", f"{tags}\n</head>", 1)
    return tags + html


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
    if not inputs:
        raise SystemExit("no question JSONL inputs found; pass --input or add private-data/parsed-*.jsonl")
    if not args.dist.exists():
        raise SystemExit(f"missing built html: {args.dist}; run tools/build.py first")

    dist_dir = (ROOT / "dist").resolve()
    out_resolved = args.out.resolve()
    try:
        out_resolved.relative_to(dist_dir)
        raise SystemExit(f"private preview must not be written into dist/: {args.out}")
    except ValueError:
        pass

    questions, raw_count = load_and_dedupe(inputs)
    if not questions:
        raise SystemExit("question loading produced 0 records; refusing to generate an empty private preview")
    mindmap_trees = load_private_mindmap_trees()
    timeline = load_private_timeline()
    html = inject(
        args.dist.read_text(encoding="utf-8"),
        questions,
        SOURCE_CATALOG["raw"],
        mindmap_trees,
        timeline,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")

    counts = Counter(q["type"] for q in questions)
    subjects = Counter(q["subject"] for q in questions)
    fill_codes = Counter(code for q in questions for code in q.get("fillRepairCodes", []))
    answer_repair_codes = Counter(
        code for q in questions for code in q.get("answerRepairCodes", [])
    )
    rebuilt_fill = sum(
        1 for q in questions
        if (q.get("sourceRebuild") or {}).get("from") in {
            "extracted-pdf-fill-block",
            "ocr-pdf-fill-block",
        }
    )
    pending_fill_split = sum(
        1 for q in questions
        if q.get("type") == "fill" and q.get("reviewStatus") == "needs_structural_split"
    )
    print(f"raw input: {raw_count} records from {len(inputs)} files")
    print(f"deduped: {len(questions)} questions -> {args.out}")
    print("subjects:", dict(subjects))
    print("types:", dict(counts))
    print("fill repair codes:", dict(fill_codes))
    print("fill answer repair codes:", dict(answer_repair_codes))
    print("fill block rebuilt questions:", rebuilt_fill)
    print("fill blocks pending source split:", pending_fill_split)
    print("mindmap trees:", len(mindmap_trees.get("trees", [])))
    print("timeline movements:", len(timeline.get("movements", [])))
    print("size:", args.out.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
