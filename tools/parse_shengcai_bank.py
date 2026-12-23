#!/usr/bin/env python3
"""Parse extracted Shengcai-style exam-bank text into private JSONL records.

The parser is intentionally conservative: it only emits numbered questions that
contain an answer marker. Output may still need manual proofreading, especially
for choice questions and OCR-like spacing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXTRACTED = ROOT / "private-data" / "extracted"
DEFAULT_MANIFEST = ROOT / "private-data" / "extraction-manifest.json"
DEFAULT_OUTPUTS = {
    "world": ROOT / "private-data" / "parsed-questions.jsonl",
    "china": ROOT / "private-data" / "parsed-china-questions.jsonl",
    "theory": ROOT / "private-data" / "parsed-theory-questions.jsonl",
}

PART_RE = re.compile(r"^第[0-9一二三四五六七八九十]+部分\s*(.*)$")
CHAPTER_RE = re.compile(r"^第\s*(\d+)\s*章\s*(.*)$")
SECTION_RE = re.compile(
    r"^(?:[一二三四五六七八九十]+[、.．]\s*)?"
    r"(填空题|选择题|单项选择题|多项选择题|判断题|名词解释|简答题|论述题|材料分析题)"
)
QUESTION_RE = re.compile(r"^(\d{1,3})(?:[.、．\s]+|(?=[\u4e00-\u9fff“\"A-Za-z]))\s*(.*)$")
OPTION_RE = re.compile(r"^([A-D])\s*[.、．]\s*(.+)$")
EXAM_REF_RE = re.compile(r"\[([^\]]*(?:大学|学院|研|联考)[^\]]*)\]")
PAGE_RE = re.compile(r"^===== PAGE \d+ =====$")

TYPE_MAP = {
    "填空题": "fill",
    "选择题": "choice",
    "单项选择题": "choice",
    "多项选择题": "choice",
    "判断题": "tf",
    "名词解释": "term",
    "简答题": "short",
    "论述题": "essay",
    "材料分析题": "material",
}


def clean_lines(text: str) -> list[tuple[int, str]]:
    lines = []
    page = 0
    for raw in text.splitlines():
        line = raw.strip()
        m = PAGE_RE.match(line)
        if m:
            page += 1
            continue
        if not line or re.fullmatch(r"\d{1,4}", line):
            continue
        # PDF extraction can glue question number to a year: "21860年" -> "2 1860年".
        line = re.sub(r"^(\d{1,2})((?:1[6-9]|20)\d{2}\s*年)", r"\1 \2", line)
        lines.append((page, line))
    return lines


def normalize_join(lines: list[str]) -> str:
    text = "\n".join(x.strip() for x in lines if x and x.strip())
    text = re.sub(r"(?<![。！？；：:）)】])\n(?!\s*[（(①-⑩\d])", "", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def split_exam_refs(question: str) -> tuple[str, list[str]]:
    refs = EXAM_REF_RE.findall(question)
    clean = EXAM_REF_RE.sub("", question)
    clean = re.sub(r"\s{2,}", " ", clean).strip()
    return clean, refs


def parse_file(path: Path, source_meta: dict | None, subject: str = "world") -> list[dict]:
    lines = clean_lines(path.read_text(encoding="utf-8", errors="replace"))

    part = ""
    chapter = ""
    section = ""
    q_type = ""
    expected_no = None
    chapter_title_pending = False
    current: dict | None = None
    mode = "question"  # question | answer | explanation
    records: list[dict] = []

    def finalize(block: dict | None):
        if not block:
            return
        question = normalize_join(block["questionLines"])
        answer = normalize_join(block["answerLines"])
        explanation = normalize_join(block["explanationLines"])
        if len(question) < 3 or (not answer and not explanation):
            return
        question, refs = split_exam_refs(question)
        options = []
        stem_lines = []
        for line in question.splitlines():
            om = OPTION_RE.match(line)
            if om:
                options.append({"key": om.group(1), "text": om.group(2)})
            else:
                stem_lines.append(line)
        stem = "\n".join(stem_lines).strip()
        inferred_type = q_type
        if not inferred_type and options and re.search(r"【答案】\s*[A-D]", answer):
            inferred_type = "choice"
        if not inferred_type:
            inferred_type = "unknown"

        answer_value = answer
        answer_match = re.match(r"^【答案】\s*(.*?)(?:\n【解析】|$)", answer, re.S)
        if answer_match:
            answer_value = answer_match.group(1).strip()
        elif answer_value.startswith("答："):
            answer_value = answer_value[2:].strip()
        elif answer_value.startswith("答:"):
            answer_value = answer_value[2:].strip()

        qid_seed = f"{path.name}:{block.get('number')}:{stem[:80]}"
        qid = "sq-" + hashlib.sha1(qid_seed.encode("utf-8")).hexdigest()[:16]
        records.append({
            "id": qid,
            "type": inferred_type,
            "subject": subject,
            "part": part,
            "chapter": chapter,
            "section": section,
            "number": block.get("number"),
            "pageStart": block.get("pageStart"),
            "question": stem,
            "options": options,
            "answerText": answer_value,
            "explanation": explanation,
            "examRefs": refs,
            "source": {
                "docId": path.name.split("-", 1)[0],
                "fileName": path.name,
                "sourcePath": (source_meta or {}).get("sourcePath"),
                "sha256": (source_meta or {}).get("sha256"),
            },
            "reviewStatus": "needs_proofread",
        })

    for page, line in lines:
        pm = PART_RE.match(line)
        cm = CHAPTER_RE.match(line)
        sm = SECTION_RE.match(line)

        if pm and len(line) < 40:
            finalize(current)
            current = None
            part = line
            chapter = ""
            section = ""
            q_type = ""
            expected_no = None
            chapter_title_pending = False
            continue

        if cm and len(line) < 80:
            finalize(current)
            current = None
            chapter = f"第{cm.group(1)}章 {cm.group(2).strip()}".strip()
            chapter_title_pending = not bool(cm.group(2).strip())
            section = ""
            q_type = ""
            expected_no = None
            continue

        if chapter_title_pending and current is None and not sm and len(line) <= 50:
            if not QUESTION_RE.match(line) and not line.startswith("【"):
                chapter = f"{chapter} {line}".strip()
                chapter_title_pending = False
                continue

        if sm and len(line) < 40:
            finalize(current)
            current = None
            chapter_title_pending = False
            section = sm.group(1)
            q_type = TYPE_MAP.get(section, "unknown")
            expected_no = 1
            mode = "question"
            continue

        qm = QUESTION_RE.match(line)
        starts_question = False
        if qm and q_type and expected_no is not None:
            try:
                number = int(qm.group(1))
            except ValueError:
                number = -1
            if number == expected_no or (expected_no == 1 and number == 1):
                starts_question = True

        if starts_question:
            finalize(current)
            chapter_title_pending = False
            expected_no = int(qm.group(1)) + 1
            current = {
                "number": int(qm.group(1)),
                "pageStart": page,
                "questionLines": [qm.group(2).strip()],
                "answerLines": [],
                "explanationLines": [],
            }
            mode = "question"
            continue

        if current is None:
            continue

        if line.startswith("【解析】"):
            mode = "explanation"
            current["explanationLines"].append(line.replace("【解析】", "", 1).strip())
        elif line.startswith("【答案】") or line.startswith("答：") or line.startswith("答:"):
            mode = "answer"
            cleaned = re.sub(r"^(【答案】|答：|答:)\s*", "", line)
            current["answerLines"].append(cleaned)
        elif mode == "question":
            current["questionLines"].append(line)
        elif mode == "explanation":
            current["explanationLines"].append(line)
        else:
            current["answerLines"].append(line)

    finalize(current)
    return records


def load_manifest(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    mapping = {}
    for doc in data.get("documents", []):
        if doc.get("output"):
            mapping[Path(doc["output"]).name] = doc
    return mapping


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="*", type=Path)
    parser.add_argument("--all-extracted", action="store_true")
    parser.add_argument("--subject", choices=["world", "china", "theory"], default="world")
    parser.add_argument("--out", type=Path, help="输出 JSONL；默认按 subject 区分，避免覆盖其他科目")
    args = parser.parse_args()
    output_path = args.out or DEFAULT_OUTPUTS[args.subject]

    inputs = list(args.inputs)
    if args.all_extracted:
        inputs.extend(sorted(DEFAULT_EXTRACTED.glob("*.txt")))
    if not inputs:
        parser.error("provide txt files or --all-extracted")

    manifest = load_manifest(DEFAULT_MANIFEST)
    all_records = []
    summary = {}
    for path in sorted(set(inputs)):
        meta = manifest.get(path.name)
        if meta is None:
            prefix = path.name.split("-", 1)[0]
            meta = next((x for x in manifest.values() if x.get("sha256", "").startswith(prefix)), None)
        records = parse_file(path, meta, subject=args.subject)
        all_records.extend(records)
        by_type: dict[str, int] = {}
        for r in records:
            by_type[r["type"]] = by_type.get(r["type"], 0) + 1
        summary[path.name] = {"total": len(records), "types": by_type}
        print(f"{len(records):4d}  {path.name}  {by_type}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for record in all_records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\nwrote {len(all_records)} records -> {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
