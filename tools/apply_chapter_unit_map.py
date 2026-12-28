#!/usr/bin/env python3
"""Apply the human-audited chapter -> framework-unit mapping to unitIds.

Design rules (per P1 review Q4):
- Never overwrite or modify the original `chapter` field.
- Write an independent `unitIds` list (empty list allowed; multiple unit ids allowed).
- Match by exact full chapter title within sourceDocId (never bare chapter number:
  the same docId can mix 1st/2nd edition chapter titles such as "第5章 现代主义设计的萌起"
  vs "第5章 现代主义设计运动的萌起").
- Every non-empty chapter in the bank must either have an explicit mapping or an
  explicit entry in `unmappedReasons` explaining why it is intentionally unmapped.
- Pure and idempotent so tools/export_bank_data.py can call it before writing data/.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "tools" / "chapter_unit_map.json"
BANK_PATH = ROOT / "data" / "question-bank.json"
FRAMEWORK_PATH = ROOT / "data" / "design-framework.json"


def load_unit_index() -> dict:
    framework = json.loads(FRAMEWORK_PATH.read_text(encoding="utf-8"))
    index = {}
    for subject in framework["subjects"]:
        for idx, unit in enumerate(subject["units"]):
            uid = unit.get("id")
            if not uid:
                raise ValueError(f"unit missing id: {subject['id']}#{idx}")
            if uid in index:
                raise ValueError(f"duplicate unit id: {uid}")
            index[uid] = {
                "subject": subject["id"],
                "index": idx,
                "title": unit.get("title", ""),
                "shortTitle": unit.get("shortTitle", ""),
            }
    return index


def load_mapping() -> dict:
    return json.loads(MAP_PATH.read_text(encoding="utf-8"))


def unit_ids_for(doc_id: str, chapter: str, mapping: dict, unit_index: dict) -> list:
    chapter = (chapter or "").strip()
    if not chapter:
        return []
    doc_map = mapping.get("docs", {}).get(doc_id, {})
    chapters = doc_map.get("chapters", {})
    reasons = doc_map.get("unmappedReasons", {})
    if chapter not in chapters and chapter not in reasons:
        raise ValueError(f"chapter not reviewed in map: doc={doc_id} chapter={chapter!r}")
    raw_ids = chapters.get(chapter, []) or []
    clean_ids = list(dict.fromkeys(raw_ids))
    for uid in clean_ids:
        if uid not in unit_index:
            raise ValueError(f"unknown unitIds {uid!r} for chapter {chapter!r}")
    return clean_ids


def apply_unit_ids(questions: list, mapping: dict | None = None, unit_index: dict | None = None) -> list:
    mapping = mapping or load_mapping()
    unit_index = unit_index or load_unit_index()
    result = []
    for q in questions:
        out = dict(q)
        uid_list = unit_ids_for(str(out.get("sourceDocId") or ""), str(out.get("chapter") or ""), mapping, unit_index)
        for uid in uid_list:
            u_sub = unit_index[uid]["subject"]
            q_sub = out.get("subject")
            if q_sub in ("china", "world") and u_sub != q_sub:
                raise ValueError(f"cross-subject unitIds on {out.get('id')}: q={q_sub} unit={uid} ({u_sub})")
        out["unitIds"] = uid_list
        result.append(out)
    return result


def write_audit(questions: list, mapping: dict) -> None:
    audit_path = ROOT / "private-data" / "chapter-unit-audit.csv"
    if audit_path.parent.exists():
        with audit_path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["question_id", "docId", "chapter", "unitIds", "sample_stem"])
            for q in questions:
                writer.writerow([q.get("id"), q.get("sourceDocId"), q.get("chapter") or "", "|".join(q.get("unitIds", [])), str(q.get("question", "")).replace("\n", " ")[:80]])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate mapping coverage without writing")
    args = parser.parse_args()

    mapping = load_mapping()
    unit_index = load_unit_index()
    data = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    original = data["questions"]
    before_fields = [dict(q) for q in original]

    updated = apply_unit_ids(original, mapping, unit_index)
    # Idempotency and non-target field preservation checks
    assert apply_unit_ids(updated, mapping, unit_index) == updated
    for oq, nq in zip(before_fields, updated):
        for k, v in oq.items():
            assert nq[k] == v, f"field {k} changed on {oq['id']}"
        assert oq["chapter"] == nq["chapter"]

    if args.check:
        print("check passed: mapping coverage complete, idempotent, chapter untouched")
        return 0

    data["questions"] = updated
    BANK_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_audit(updated, mapping)

    mapped_q = sum(1 for q in updated if q["unitIds"])
    multi_q = sum(1 for q in updated if len(q["unitIds"]) > 1)
    empty_ch_q = sum(1 for q in updated if not str(q.get("chapter") or "").strip())
    print(f"wrote {BANK_PATH.relative_to(ROOT)}: total={len(updated)} mapped={mapped_q} unmapped={len(updated)-mapped_q} multiUnit={multi_q} emptyChapter={empty_ch_q}")

    by_doc = defaultdict(lambda: {"total": 0, "mapped": 0})
    for q in updated:
        d = q.get("sourceDocId")
        by_doc[d]["total"] += 1
        if q["unitIds"]:
            by_doc[d]["mapped"] += 1
    for d, st in sorted(by_doc.items()):
        label = mapping.get("docs", {}).get(d, {}).get("label", d)
        print(f"  doc {d} ({label}): mapped {st['mapped']}/{st['total']}")

    unit_counts = Counter(u for q in updated for u in q["unitIds"])
    for uid, info in unit_index.items():
        print(f"  unit {uid:34s} ({info['shortTitle']}): {unit_counts[uid]} 题")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
