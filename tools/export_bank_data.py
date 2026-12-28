#!/usr/bin/env python3
"""Export cleaned full question bank, external mind-map trees and movement timeline into data/.

Run this only when raw parsed JSONL, mind-map trees or design-timeline.json change;
the exported JSON files are committed so `tools/build.py` stays self-contained on
any machine without private-data/ raw inputs. Raw PDFs/OCR caches stay local.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_private_preview as priv  # noqa: E402
from normalize_question_typography import normalize_questions  # noqa: E402
from apply_chapter_unit_map import apply_unit_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ABS_PATH_RE = re.compile(r"/(?:Users|home|private/var)/")


def write_checked(filename: str, payload: dict) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=1) + "\n"
    hits = ABS_PATH_RE.findall(text)
    if hits:
        raise SystemExit(f"{filename} contains local absolute paths: {hits[:5]}")
    out = DATA_DIR / filename
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(text):,} chars)")


def main() -> int:
    inputs = [p for p in priv.DEFAULT_INPUTS if p.exists()]
    questions, raw_count = priv.load_and_dedupe(inputs)
    if len(questions) < 800:
        raise SystemExit(f"expected full bank (>=800 questions), got {len(questions)}")

    clean_questions = []
    for q in questions:
        item = {k: v for k, v in q.items() if k != "private"}
        clean_questions.append(item)
    clean_questions = normalize_questions(clean_questions)
    clean_questions = apply_unit_ids(clean_questions)
    write_checked("question-bank.json", {
        "version": 1,
        "rawRecordCount": raw_count,
        "description": "去重合并后的完整题库（含 OCR 校正、填空补示与底本页码溯源）；整理自公开流传复习资料，版权归原作者所有。",
        "questions": clean_questions,
    })

    write_checked("mindmap-trees.json", priv.load_private_mindmap_trees())

    timeline = priv.load_private_timeline()
    for movement in timeline.get("movements", []):
        movement.pop("editorNote", None)
    timeline["title"] = "世界现代设计运动年表"
    timeline["summary"] = (
        "32 条主干运动已按中英对照人名与具体代表作清洗校对，并按起始年份升序排列；"
        "顶部章节号对应参考教材底本章节，供对照复习。"
    )
    write_checked("design-movements.json", timeline)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
