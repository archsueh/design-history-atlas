#!/usr/bin/env python3
"""Audit OCR JSON blocks and parsed question JSONL for likely text errors.

The report is advisory: OCR mistakes are context-dependent, so this tool never
rewrites source OCR or parsed JSONL. It emits a CSV for manual proofreading.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from provenance import load_catalog, resolve_source

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OCR_DIR = ROOT / "private-data" / "ocr"
DEFAULT_QUESTIONS = [
    ROOT / "private-data" / "parsed-questions.jsonl",
    ROOT / "private-data" / "parsed-china-questions.jsonl",
]
DEFAULT_OUT = ROOT / "private-data" / "ocr-quality-audit.csv"
SOURCE_CATALOG = load_catalog()
DATASET_LABELS = {
    "parsed-questions.jsonl": "世界现代设计史题库解析记录",
    "parsed-china-questions.jsonl": "中国工艺美术史 OCR 解析记录",
}

# Multi-character domain errors only. Avoid common words that can be valid in
# another context (for example “概况” is correct in “发展概况”).
KNOWN_TYPOS = [
    (r"治炼", "冶炼", "冶金术语"),
    (r"器血", "器皿", "器物名词"),
    (r"升辟|开劈", "开辟", "常见 OCR 形近错误"),
    (r"临兆(?=[县洮])", "临洮", "甘肃地名"),
    (r"跳河(?=、大夏河|流域)", "洮河", "甘肃河流名，需结合上下文"),
    (r"追潮(?=源|于)?", "追溯", "形近错误"),
    (r"半官司方", "半官方", "常见词语"),
    (r"(?<!珐)琅彩", "珐琅彩", "陶瓷术语，缺字"),
    (r"珐郎", "珐琅", "陶瓷术语"),
    (r"锦底开光", "锦地开光", "装饰纹样术语"),
    (r"雕朔", "雕塑", "形近错误"),
    (r"陶磁", "陶瓷", "形近错误"),
    (r"青华(?=瓷)", "青花", "陶瓷术语"),
    (r"斗采", "斗彩", "陶瓷术语"),
    (r"粉采", "粉彩", "陶瓷术语"),
    (r"景太蓝", "景泰蓝", "工艺名词"),
    (r"掐丝琅(?!彩)", "掐丝珐琅", "工艺名词，可能缺字"),
    (r"塘瓷", "搪瓷", "形近错误"),
    (r"螺铂", "螺钿", "漆器/镶嵌工艺名词"),
    (r"马踏凶奴", "马踏匈奴", "霍去病墓石刻名称"),
    (r"[馨餐]{1,2}餐纹", "饕餮纹", "青铜器纹样，需核对原图"),
    (r"县[耀曜]五[宸宏]", "昙曜五窟", "云冈石窟名词"),
    (r"石[宸篇]|右篇|洞篇", "石窟", "石窟相关上下文常见误识"),
    (r"开菌(?=的)", "开凿", "形近错误"),
    (r"夹[频维]", "夹纻", "漆器工艺名，需核对原图"),
    (r"绞绩", "绞缬", "染缬工艺名"),
    (r"(大璋、中璋、小)境", r"\1璋", "玉器上下文，需核对原图"),
    (r"部份", "部分", "异形词/OCR 错误"),
    (r"图象", "图像", "推荐词形"),
    (r"象徵", "象征", "推荐词形"),
]

STRUCTURAL_RULES = [
    ("replacement-char", r"[�□▯]", "high", "存在替换符或缺字框"),
    ("duplicate-punctuation", r"[，。；：、]{2,}", "medium", "重复标点，可能是断行/OCR 噪声"),
    ("choice-key-blob", r"\b[A-D]{6,}\b", "high", "疑似选择题答案键粘连到正文"),
    ("ocr-number-paren", r"[（(]\d+0(?=[^）)]{0,40})", "medium", "疑似右括号被识别为 0，或编号缺右括号"),
    ("unclosed-source-bracket", r"[「【\[]\s*[^」】\]]*(?:大学|学院)[^」】\]]*$", "low", "题干尾部来源括号未闭合；构建版可能已清洗"),
]


def context(text: str, start: int, end: int, radius: int = 32) -> str:
    a = max(0, start - radius)
    b = min(len(text), end + radius)
    return re.sub(r"\s+", " ", text[a:b]).strip()


def add(
    rows, severity, category, source_title, pdf_page, record_locator,
    exam_refs, matched, suggestion, ctx
):
    rows.append({
        "severity": severity,
        "category": category,
        "sourceTitle": source_title,
        "pdfPage": pdf_page or "",
        "recordLocator": record_locator,
        "examRefs": exam_refs,
        "matched": matched,
        "suggestion": suggestion,
        "context": ctx,
    })


def audit_ocr_dir(ocr_dir: Path, threshold: float, rows: list[dict]) -> None:
    if not ocr_dir.exists():
        return
    for page_file in sorted(ocr_dir.glob("*/pages/*.json")):
        try:
            data = json.loads(page_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        doc_dir = page_file.parents[1].name
        prefix = doc_dir.split("-", 1)[0]
        catalog_doc = SOURCE_CATALOG["by_prefix"].get(prefix, {})
        source_title = catalog_doc.get("title") or doc_dir
        try:
            pdf_page = int(page_file.stem[1:])
        except ValueError:
            pdf_page = ""
        for block in data.get("ocr_result", []):
            conf = block.get("confidence")
            text = (block.get("content") or "").strip()
            if not text or not isinstance(conf, (int, float)):
                continue
            if conf >= threshold:
                continue
            severity = "high" if conf < 0.8 else "medium" if conf < 0.9 else "low"
            locator = f"OCR {page_file.name}"
            coords = block.get("top_left_x"), block.get("top_left_y")
            if all(v is not None for v in coords):
                locator += f" @({coords[0]},{coords[1]})"
            add(
                rows, severity, "low-confidence-ocr", source_title, pdf_page, locator,
                "", f"confidence={conf:.4f}", "对照原页图复核缺字/错字", text
            )


def audit_questions(paths: list[Path], rows: list[dict]) -> None:
    for path in paths:
        if not path.exists():
            continue
        dataset_label = DATASET_LABELS.get(path.name, path.stem)
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                q = json.loads(line)
            except json.JSONDecodeError:
                add(
                    rows, "high", "invalid-json", dataset_label, "",
                    f"L{line_no}", "", "", "修复解析记录", line[:160]
                )
                continue
            qid = q.get("id", "")
            source_ref = resolve_source(q, SOURCE_CATALOG)
            exam_refs = "；".join(q.get("examRefs") or [])
            for field in ("question", "answerText", "explanation", "chapter", "section"):
                text = str(q.get(field, ""))
                if not text:
                    continue
                locator = f"L{line_no} {qid} {field}"
                for pattern, suggestion, note in KNOWN_TYPOS:
                    for m in re.finditer(pattern, text):
                        add(
                            rows, "medium", "known-ocr-typo",
                            source_ref["title"], source_ref.get("page"), locator,
                            exam_refs, m.group(0), f"{suggestion}（{note}）",
                            context(text, m.start(), m.end())
                        )
                for category, pattern, severity, note in STRUCTURAL_RULES:
                    for m in re.finditer(pattern, text):
                        add(
                            rows, severity, category,
                            source_ref["title"], source_ref.get("page"), locator,
                            exam_refs, m.group(0), note,
                            context(text, m.start(), m.end())
                        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ocr-dir", type=Path, default=DEFAULT_OCR_DIR)
    parser.add_argument("--questions", type=Path, nargs="*", default=DEFAULT_QUESTIONS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--threshold", type=float, default=0.90,
                        help="只报告低于该置信度的 OCR 文本块，默认 0.90")
    args = parser.parse_args()

    rows: list[dict] = []
    audit_ocr_dir(args.ocr_dir, args.threshold, rows)
    audit_questions(args.questions, rows)

    severity_order = {"high": 0, "medium": 1, "low": 2}
    rows.sort(key=lambda r: (
        severity_order.get(r["severity"], 9),
        r["sourceTitle"],
        r.get("pdfPage") or 0,
        r["recordLocator"],
    ))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "severity", "category", "sourceTitle", "pdfPage", "recordLocator",
            "examRefs", "matched", "suggestion", "context"
        ])
        writer.writeheader()
        writer.writerows(rows)

    summary: dict[str, int] = {}
    for row in rows:
        summary[f'{row["severity"]}:{row["category"]}'] = summary.get(f'{row["severity"]}:{row["category"]}', 0) + 1
    print(f"wrote {len(rows)} findings -> {args.out}")
    for key in sorted(summary):
        print(f"{key}: {summary[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
