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
# Broad matcher for continuation / title checks.
QUESTION_RE = re.compile(r"^(\d{1,3})(?:[.、．\s]+|(?=[\u4e00-\u9fff“\"A-Za-z]))\s*(.*)$")
# Strict matcher for opening a NEW question block: requires an explicit number
# separator (dot/dunhao/OCR comma) or a separate space; bare "2动" list items do not
# pass this on their own (see is_new_question for the narrow bare-number fallback).
NUMBERED_LINE_RE = re.compile(r"^(\d{1,3})(?:\s*[.、．，]\s*|\s+)(.+)$")
NEW_QUESTION_RE = NUMBERED_LINE_RE
BARE_NUM_LINE_RE = re.compile(r"^(\d{1,3})(?=[\u4e00-\u9fff])(.+)$")
OPTION_RE = re.compile(r"^([A-D])\s*[.、．]\s*(.+)$")
EXAM_REF_RE = re.compile(r"\[([^\]]*(?:大学|学院|研|联考)[^\]]*)\]")
PAGE_RE = re.compile(r"^===== PAGE \d+ =====$")

# OCR sometimes drops the opening bracket of 【答案】/【解析】 -> "答案】…".
ANSWER_LINE_RE = re.compile(r"^(?:【答案】|答案】|答\s*[:：])")
ANSWER_PREFIX_RE = re.compile(r"^(?:【答案】|答案】|答\s*[:：])\s*")
EXPLANATION_LINE_RE = re.compile(r"^(?:【解析】|解析】)")
EXPLANATION_PREFIX_RE = re.compile(r"^(?:【解析】|解析】)\s*")

# Running book headers at top of scanned pages (e.g. Tian Zibing workbook).
RUNNING_HEADER_RE = re.compile(
    r"^(?:田自秉|《?中国工艺美术史》?|《中国工艺美术史》|"
    r"配套(?:模拟)?(?:试题|题库).{0,14}|"
    r".{0,8}配套模拟试题及详解[（(]?[一二三四五六七八九十\d]*[)）]?)$"
)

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

QUESTION_VERB_RE = re.compile(r"^(?:简述|试述|简析|论述|论|分析|谈谈)")


def is_running_header_line(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 26 or "。" in s or "：" in s or ":" in s:
        return False
    return bool(RUNNING_HEADER_RE.match(s))


def clean_lines(text: str) -> list[tuple[int, str]]:
    lines = []
    page = 0
    page_head_count = 0
    for raw in text.splitlines():
        line = raw.strip()
        m = PAGE_RE.match(line)
        if m:
            page += 1
            page_head_count = 0
            continue
        if not line or re.fullmatch(r"\d{1,4}", line):
            continue
        page_head_count += 1
        if page_head_count <= 6 and is_running_header_line(line):
            continue
        # PDF extraction can glue question number to a year: "21860年" -> "2 1860年".
        line = re.sub(r"^(\d{1,2})((?:1[6-9]|20)\d{2}\s*年)", r"\1 \2", line)
        lines.append((page, line))
    return lines


def is_section_boundary(line: str) -> bool:
    return (
        (PART_RE.match(line) and len(line) < 40)
        or (CHAPTER_RE.match(line) and len(line) < 80)
        or (SECTION_RE.match(line) and len(line) < 40)
    )


def has_answer_ahead(lines: list[tuple[int, str]], idx: int, max_lines: int = 5) -> bool:
    """Look ahead up to max_lines non-empty lines for an answer marker, stopping at
    section headers or at another explicit dot-numbered candidate line."""
    for j in range(idx + 1, min(len(lines), idx + 1 + max_lines)):
        s = lines[j][1]
        if ANSWER_LINE_RE.match(s):
            return True
        if is_section_boundary(s):
            return False
        if NEW_QUESTION_RE.match(s):
            return False
    return False


def is_new_question(lines: list[tuple[int, str]], idx: int, expected_no: int | None) -> tuple[bool, re.Match | None]:
    """Decide whether lines[idx] starts a real new question, returning match with
    group(1)=number and group(2)=stem body."""
    if expected_no is None:
        return False, None
    line = lines[idx][1]

    m = NEW_QUESTION_RE.match(line)
    if not m and re.fullmatch(r"\d{1,3}\s*[.、．，]", line):
        # OCR split the dot-number and its stem onto the next line ("5.\n是唐代…").
        body_only = line.strip()[:-1].strip()
        m = re.match(r"^(\d{1,3})(\s*)$", body_only + " ")
    if m:
        number = int(m.group(1))
        body = m.group(2).strip()
        seq_ok = (number == expected_no) or (number == 1 and expected_no == 1)
        # Allow a small forward jump only when a strong answer marker is within 3 lines
        # (covers one question number dropped by OCR without letting inner items jump).
        if not seq_ok and expected_no < number <= expected_no + 2:
            seq_ok = has_answer_ahead(lines, idx, max_lines=3)
        if seq_ok:
            if has_answer_ahead(lines, idx, max_lines=5):
                return True, m
            # Rare source omission of "答：" (verified on p.27): short "简述…" stem
            # directly followed by a (1)/① body line.
            if body and QUESTION_VERB_RE.match(body) and len(body) <= 45 and idx + 1 < len(lines):
                nxt = lines[idx + 1][1]
                if re.match(r"^(?:[（(]\s*1\s*[)）]|[①])", nxt):
                    return True, m
        return False, None

    # Narrow bare-number fallback: only a short title-like line (no period, <= 28 chars)
    # matching expected_no with an answer marker immediately within next 3 lines before
    # any other numbered line. Rejects inner answer items such as "2构图…" / "7表号纹".
    bm = BARE_NUM_LINE_RE.match(line)
    if bm:
        number = int(bm.group(1))
        body = bm.group(2).strip()
        if number == expected_no and len(body) <= 28 and "。" not in body and body:
            for j in range(idx + 1, min(len(lines), idx + 4)):
                s = lines[j][1]
                if ANSWER_LINE_RE.match(s):
                    synth = re.match(r"^(\d{1,3})(.+)$", line)
                    return True, synth
                if is_section_boundary(s) or NUMBERED_LINE_RE.match(s) or BARE_NUM_LINE_RE.match(s):
                    break
    return False, None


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
    section_header_pending = False
    section_first_lines = 0
    current: dict | None = None
    mode = "question"  # question | answer | explanation
    records: list[dict] = []

    def finalize(block: dict | None):
        if not block:
            return
        question = normalize_join(block["questionLines"])
        answer = normalize_join(block["answerLines"])
        explanation = normalize_join(block["explanationLines"])
        if not question or (not answer and not explanation):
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
        elif answer_value.startswith("答：") or answer_value.startswith("答:"):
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

    for idx in range(len(lines)):
        page, line = lines[idx]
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
            section_header_pending = False
            continue

        if cm and len(line) < 80:
            finalize(current)
            current = None
            chapter = f"第{cm.group(1)}章 {cm.group(2).strip()}".strip()
            chapter_title_pending = not bool(cm.group(2).strip())
            section = ""
            q_type = ""
            expected_no = None
            section_header_pending = False
            continue

        if chapter_title_pending and current is None and not sm and len(line) <= 50:
            if not NEW_QUESTION_RE.match(line) and not line.startswith("【"):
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
            section_header_pending = True
            section_first_lines = 0
            continue

        starts_question = False
        qm = None
        num_val = None
        isq, qm = is_new_question(lines, idx, expected_no)
        if isq and qm:
            starts_question = True
            num_val = int(qm.group(1))
            body_text = qm.group(2).strip()
        elif (
            section_header_pending
            and current is None
            and expected_no == 1
            and section_first_lines < 3
            and len(line) <= 50
            and not line.startswith(("【", "（", "("))
            and (QUESTION_VERB_RE.match(line) or "。" in line or "？" in line)
            and has_answer_ahead(lines, idx, max_lines=4)
        ):
            # Source omitted the leading "1." after a section header (verified on p.27 / p.42).
            starts_question = True
            num_val = 1
            body_text = line
        section_header_pending = False
        section_first_lines += 1

        if starts_question:
            finalize(current)
            chapter_title_pending = False
            expected_no = int(num_val) + 1
            current = {
                "number": int(num_val),
                "pageStart": page,
                "questionLines": [body_text] if body_text else [],
                "answerLines": [],
                "explanationLines": [],
            }
            mode = (
                "answer"
                if (isq and not has_answer_ahead(lines, idx, max_lines=5))
                else "question"
            )
            continue

        if current is None:
            continue

        if EXPLANATION_LINE_RE.match(line):
            mode = "explanation"
            current["explanationLines"].append(EXPLANATION_PREFIX_RE.sub("", line, count=1).strip())
        elif ANSWER_LINE_RE.match(line):
            mode = "answer"
            cleaned = ANSWER_PREFIX_RE.sub("", line, count=1)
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
