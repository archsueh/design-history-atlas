#!/usr/bin/env python3
"""Normalize OCR list-marker typography in question-bank answer fields.

Scope (stems, fill blanks, options and answerIndex are NEVER modified):
  answerText, explanation, answer.summary, answer.points[].

Mechanical, auditable rules (CJK characters are never added, deleted or reordered
except explicitly verified immediate duplicate-label collapses):
  1. Outer list markers (`（N）` / `(N）` mixed brackets, and sequential `N）` or bare `N`
     matching the next expected outer index) -> canonical `（N）`.
  2. Sequential inline `（N+1）` glued after `。` on the same line -> split onto a new line.
  3. Inner sub-item runs (starting with `①` or a non-outer `N` / `N）`) that form a verified
     contiguous sequence 1..K (K >= 2) -> consistent circled `①②③`, preserving hierarchy.
     Non-qualifying inner candidate runs are restored verbatim.
  4. Orphan marker-only line `（5）` + following content line -> one item line.
  5. Immediate exact duplicate label after item marker (`装饰艺术运动装饰艺术运动…` -> one),
     verified by CJK multiset delta + subsequence-order assertions per field.
  6. Label-body colon separation after dedup, restricted to labels containing `窑`
     (`汝窑青瓷`, `龙泉窑青瓷` …, never `宋代青瓷`) and the closed textbook four `注意…美`
     phrases (`注意意匠美/材料美/结构美/工艺美`).

CLI:
  python3 tools/normalize_question_typography.py --dry-run [--report /tmp/report.txt]
  python3 tools/normalize_question_typography.py --write [--report private-data/...txt]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK_PATH = ROOT / "data" / "question-bank.json"

CIRCLED_TO_INT = {chr(ord("①") + i): i + 1 for i in range(20)}
INT_TO_CIRCLED = {v: k for k, v in CIRCLED_TO_INT.items()}
PORCELAIN_KILN_RE = re.compile(
    r"^([\u4e00-\u9fff]{1,4}窑[\u4e00-\u9fff]{0,2}(?:青瓷|白瓷|黑瓷|彩瓷))(?=[\u4e00-\u9fff])(.+)$"
)
BEAUTY_LABELS = ("注意意匠美", "注意材料美", "注意结构美", "注意工艺美")


def parse_marker(line: str):
    """Return (kind, num, body) or None for a line-start list marker."""
    s = line.lstrip()
    if not s:
        return None
    m = re.match(r"^([①-⑳])[、.．]?\s*", s)
    if m and m.group(1) in CIRCLED_TO_INT:
        return ("circ", CIRCLED_TO_INT[m.group(1)], s[m.end():])
    m = re.match(r"^[(（]\s*(\d{1,2})\s*[)）]\s*", s)
    if m:
        n = int(m.group(1))
        rest = s[m.end():]
        if 1 <= n <= 30 and not rest.startswith(("%", "％", ".", "．")):
            return ("paren", n, rest.lstrip())
        return None
    m = re.match(r"^(\d{1,2})[)）]\s*", s)
    if m:
        n = int(m.group(1))
        rest = s[m.end():]
        if 1 <= n <= 30 and not rest.startswith(("%", "％", ".", "．")):
            return ("np", n, rest.lstrip())
        return None
    m = re.match(r"^(\d{1,2})[、]\s*", s)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 30:
            return ("bare_dun", n, s[m.end():].lstrip())
        return None
    m = re.match(r"^(\d{1,2})(?=[\u4e00-\u9fff])", s)
    if m and 1 <= int(m.group(1)) <= 20:
        return ("bare", int(m.group(1)), s[m.end():])
    return None


def cjk_only(s: str) -> str:
    return "".join(c for c in s if "\u4e00" <= c <= "\u9fff")


def normalize_text(text: str, changes: list, label: str) -> str:
    if not isinstance(text, str) or not text.strip():
        return text
    orig_cjk = cjk_only(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t　]+$", "", ln) for ln in text.split("\n")]

    # collapse 3+ consecutive blank lines
    compact_lines: list[str] = []
    blank_run = 0
    for ln in lines:
        if ln.strip() == "":
            blank_run += 1
            if blank_run > 2:
                continue
        else:
            blank_run = 0
        compact_lines.append(ln)
    lines = compact_lines

    # Inline sequential `（N+1）` after `。` on an outer-marked line -> new line
    presplit: list[str] = []
    for ln in lines:
        first = re.match(r"^\s*[（(]\s*(\d{1,2})\s*[)）]", ln)
        if first:
            expected = int(first.group(1)) + 1
            cuts = []
            for m in re.finditer(r"[（(]\s*(\d{1,2})\s*[)）]", ln):
                if m.start() == 0:
                    continue
                n = int(m.group(1))
                before = ln[:m.start()].rstrip()
                if n == expected and before.endswith("。"):
                    cuts.append(m.start())
                    expected += 1
            if cuts:
                segs = []
                cur = 0
                for c in cuts:
                    segs.append(ln[cur:c].strip())
                    cur = c
                segs.append(ln[cur:].strip())
                changes.append(("inline_split", label, ln[:100], " ⏎ ".join(segs)[:100]))
                presplit.extend(segs)
                continue
        presplit.append(ln)
    lines = presplit

    # Single-pass hierarchical state machine
    out: list[str] = []
    next_outer = 1
    inner_items: list[dict] = []  # {idx, orig, num, body, provisional}
    inner_expected = 0

    def flush_inner():
        nonlocal inner_items, inner_expected
        if not inner_items:
            return
        nums = [it["num"] for it in inner_items]
        valid = len(inner_items) >= 2 and nums == list(range(1, len(nums) + 1))
        for it in inner_items:
            if valid:
                target = f"{INT_TO_CIRCLED[it['num']]}{it['body']}"
                if it["orig"] != target:
                    changes.append(("inner_marker", label, it["orig"][:80], target[:80]))
                out[it["idx"]] = target
            else:
                out[it["idx"]] = it["orig"]  # restore verbatim on non-qualifying run
        inner_items = []
        inner_expected = 0

    def push_inner(raw_ln, num, body):
        inner_items.append({"idx": len(out), "orig": raw_ln, "num": num, "body": body})
        # provisional string, always finalized in flush_inner
        out.append(f"{INT_TO_CIRCLED.get(num, '①')}{body}")

    for raw_ln in lines:
        stripped = raw_ln.lstrip()
        if not stripped:
            flush_inner()
            out.append(raw_ln)
            continue
        pm = parse_marker(raw_ln)
        if pm is None:
            flush_inner()
            out.append(raw_ln)
            continue

        kind, num, body = pm
        if kind == "paren":
            flush_inner()
            target = f"（{num}）{body}"
            out.append(target)
            if target != raw_ln:
                changes.append(("outer_marker", label, raw_ln[:80], target[:80]))
            if num >= next_outer:
                next_outer = num + 1
            continue

        if kind == "circ":
            if inner_items and num != inner_expected:
                flush_inner()
            push_inner(raw_ln, num, body)
            inner_expected = num + 1
            continue

        # np (`N）`) or bare / bare_dun
        if inner_items and num == inner_expected:
            push_inner(raw_ln, num, body)
            inner_expected = num + 1
            continue
        if not inner_items and num == next_outer:
            target = f"（{num}）{body}"
            out.append(target)
            if target != raw_ln:
                changes.append(("outer_marker", label, raw_ln[:80], target[:80]))
            next_outer = num + 1
            continue
        if inner_items:
            flush_inner()
        push_inner(raw_ln, num, body)
        inner_expected = num + 1

    flush_inner()
    lines = out

    # Orphan marker-only line merge: `（5）` + next plain content line
    merged_lines: list[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^（\d+）$", ln) and i + 1 < len(lines):
            nxt = lines[i + 1].strip()
            if nxt and parse_marker(nxt) is None:
                merged = ln + nxt
                changes.append(("orphan_merge", label, ln + " | " + nxt[:40], merged[:80]))
                merged_lines.append(merged)
                i += 2
                continue
        merged_lines.append(ln)
        i += 1
    lines = merged_lines

    # Exact adjacent duplicate label right after item marker (BEFORE colon insertion)
    removed_units: list[str] = []
    for i, ln in enumerate(lines):
        m = re.match(r"^((?:（\d+）|[①-⑳]))([\u4e00-\u9fff]{2,10})\2(.*)$", ln)
        if m:
            unit = m.group(2)
            if len(set(unit)) >= 2:
                new_ln = f"{m.group(1)}{unit}{m.group(3)}"
                removed_units.append(unit)
                changes.append(("exact_dup_label", label, ln[:80], new_ln[:80]))
                lines[i] = new_ln

    # Label-body colon separation (restricted to kiln labels and closed four beauty labels)
    for i, ln in enumerate(lines):
        m = re.match(r"^(（\d+）)(.+)$", ln)
        if not m:
            continue
        head, body = m.group(1), m.group(2)
        pm = PORCELAIN_KILN_RE.match(body)
        if pm:
            new_ln = f"{head}{pm.group(1)}：{pm.group(2)}"
        else:
            b = next((lab for lab in BEAUTY_LABELS if body.startswith(lab) and len(body) > len(lab)), None)
            if b and body[len(b)] not in ("：", "，", "、", "；"):
                new_ln = f"{head}{b}：{body[len(b):]}"
            else:
                continue
        changes.append(("label_colon", label, ln[:80], new_ln[:80]))
        lines[i] = new_ln

    out_text = "\n".join(lines)
    if text.startswith("\n"):
        out_text = "\n" + out_text.lstrip("\n")
    if text.endswith("\n"):
        out_text = out_text.rstrip("\n") + "\n"
    out_text = re.sub(r"\n{3,}", "\n\n", out_text)

    # HARD INVARIANTS: no new CJK chars, CJK multiset delta equals exact removed duplicate units,
    # and out_cjk is an ordered subsequence of orig_cjk (with equal remaining length -> exact positions).
    out_cjk = cjk_only(out_text)
    diff_removed = Counter(orig_cjk) - Counter(out_cjk)
    assert not (Counter(out_cjk) - Counter(orig_cjk)), f"new CJK chars introduced on {label}"
    assert diff_removed == Counter("".join(removed_units)), (
        f"unexpected CJK removal on {label}: diff={diff_removed}, expected_dedup={removed_units}"
    )
    it = iter(orig_cjk)
    assert all(ch in it for ch in out_cjk), f"CJK order changed on {label}"
    return out_text


def normalize_question(q: dict, changes: list | None = None):
    """Return a shallow-copied question with normalized answer fields (pure function)."""
    changes = changes if changes is not None else []
    out = dict(q)
    qid = str(q.get("id", ""))
    for field in ("answerText", "explanation"):
        if isinstance(out.get(field), str) and out.get(field):
            out[field] = normalize_text(out[field], changes, f"{qid}.{field}")
    ans = q.get("answer")
    if isinstance(ans, dict):
        new_ans = dict(ans)
        if isinstance(new_ans.get("summary"), str) and new_ans["summary"]:
            new_ans["summary"] = normalize_text(new_ans["summary"], changes, f"{qid}.answer.summary")
        if isinstance(new_ans.get("points"), list):
            new_ans["points"] = [
                normalize_text(p, changes, f"{qid}.answer.points[{idx}]") if isinstance(p, str) and p else p
                for idx, p in enumerate(new_ans["points"])
            ]
        out["answer"] = new_ans
    return out


def normalize_questions(questions: list[dict]) -> list[dict]:
    """Idempotent batch wrapper used by build.py / export_bank_data.py."""
    return [normalize_question(q) for q in questions]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--write", action="store_true")
    parser.add_argument("--report", type=str, default="")
    args = parser.parse_args()

    raw = BANK_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    orig_questions = data["questions"]
    changes: list = []
    new_questions = []
    touched_qids = set()
    for q in orig_questions:
        nq = normalize_question(q, changes)
        if nq != q:
            touched_qids.add(q["id"])
        assert normalize_question(nq) == nq, f"non-idempotent normalization on {q['id']}"
        new_questions.append(nq)

    for oq, nq in zip(orig_questions, new_questions):
        for k in set(oq) | set(nq):
            if k in ("answerText", "explanation", "answer"):
                continue
            assert oq.get(k) == nq.get(k), f"non-target field {k} changed on {oq['id']}"

    by_kind = Counter(c[0] for c in changes)
    summary = {
        "total_questions": len(orig_questions),
        "questions_changed": len(touched_qids),
        "total_field_changes": len(changes),
        "by_rule": dict(sorted(by_kind.items())),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    report_lines = [json.dumps(summary, ensure_ascii=False, indent=2), ""]
    for kind, label, old, new in changes:
        report_lines.append(f"[{kind}] {label}\n  - {old}\n  + {new}\n")
    target = next((q for q in new_questions if q["id"] == "sq-f102dca713d8ac06"), None)
    if target is not None:
        report_lines += ["=== TARGET sq-f102dca713d8ac06 AFTER ===", target.get("answerText", "")]

    if args.report:
        Path(args.report).write_text("\n".join(report_lines) + "\n", encoding="utf-8")
        print("report written:", args.report)

    if args.write:
        ts = time.strftime("%Y%m%d-%H%M%S")
        bdir = ROOT / "private-data" / "backups"
        bdir.mkdir(parents=True, exist_ok=True)
        bpath = bdir / f"question-bank-pre-typography-{ts}.json"
        shutil.copy2(BANK_PATH, bpath)
        new_data = dict(data)
        new_data["questions"] = new_questions
        out_text = json.dumps(new_data, ensure_ascii=False, indent=1) + "\n"
        BANK_PATH.write_text(out_text, encoding="utf-8")
        print(f"backup -> {bpath.relative_to(ROOT)}")
        print(f"wrote {BANK_PATH.relative_to(ROOT)} ({len(out_text):,} chars, {len(touched_qids)} questions normalized)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
