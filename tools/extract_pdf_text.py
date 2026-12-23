#!/usr/bin/env python3
"""Extract embedded text from local exam PDFs into ignored private-data.

Scanned PDFs are not OCR'd here. They are marked needs_ocr so a later page-level
OCR step can target selected pages instead of uploading hundreds of pages.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "private-data" / "extracted"
DEFAULT_MANIFEST = ROOT / "private-data" / "extraction-manifest.json"
DEFAULT_KEYWORDS = ("题库", "真题", "题目", "名词解释", "简答", "论述", "习题", "笔记")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_stem(name: str) -> str:
    stem = re.sub(r"\.pdf$", "", name, flags=re.I)
    stem = re.sub(r"[\\/:*?\"<>|\s]+", "_", stem).strip("_")
    return stem[:70] or "pdf"


def candidate_pdfs(scan_root: Path, keywords: tuple[str, ...]) -> list[Path]:
    return sorted(
        p for p in scan_root.rglob("*.pdf")
        if any(k in p.name for k in keywords)
    )


def stored_output_path(record: dict) -> Path | None:
    output = record.get("output")
    if not output:
        return None
    path = Path(output)
    return path if path.is_absolute() else ROOT / path


def extract_one(path: Path, out_dir: Path) -> dict:
    stat = path.stat()
    file_hash = sha256_file(path)
    doc_id = f"{file_hash[:10]}-{safe_stem(path.name)}"
    out_path = out_dir / f"{doc_id}.txt"

    pages_text: list[str] = []
    page_count = 0
    total_chars = 0
    encrypted = False
    error = None

    try:
        with pymupdf.open(path) as doc:
            encrypted = bool(doc.needs_pass)
            if encrypted:
                raise RuntimeError("PDF is password protected")
            page_count = doc.page_count
            for index, page in enumerate(doc, start=1):
                text = page.get_text("text", sort=True).strip()
                total_chars += len(text)
                pages_text.append(f"\n\n===== PAGE {index} =====\n{text}")
    except Exception as exc:  # keep manifest useful for batch jobs
        error = f"{type(exc).__name__}: {exc}"

    if error is None:
        out_path.write_text("".join(pages_text), encoding="utf-8")

    avg_chars = total_chars / page_count if page_count else 0
    if error:
        status = "error"
    elif avg_chars < 80:
        status = "needs_ocr"
    else:
        status = "text"

    return {
        "id": doc_id,
        "sourcePath": str(path),
        "sourceName": path.name,
        "sizeBytes": stat.st_size,
        "sha256": file_hash,
        "pages": page_count,
        "textChars": total_chars,
        "avgCharsPerPage": round(avg_chars, 1),
        "encrypted": encrypted,
        "status": status,
        "output": (
            str(out_path.relative_to(ROOT))
            if error is None and out_path.is_relative_to(ROOT)
            else str(out_path)
        ) if error is None else None,
        "error": error,
        "extractedAt": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", type=Path, help="PDF files to extract")
    parser.add_argument("--scan-root", type=Path, help="Recursively scan a directory")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()

    paths = list(args.paths)
    if args.scan_root:
        paths.extend(candidate_pdfs(args.scan_root, DEFAULT_KEYWORDS))

    if not paths:
        parser.error("provide PDF paths or --scan-root")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    unique_paths: dict[str, Path] = {}
    for path in paths:
        path = path.expanduser().resolve()
        if path.exists() and path.is_file():
            unique_paths[str(path)] = path

    records = []
    seen_hashes: dict[str, str] = {}
    for path in unique_paths.values():
        record = extract_one(path, args.out_dir)
        if record["sha256"] in seen_hashes:
            record["status"] = "duplicate"
            record["duplicateOf"] = seen_hashes[record["sha256"]]
            duplicate_output = stored_output_path(record)
            if duplicate_output:
                duplicate_output.unlink(missing_ok=True)
        else:
            seen_hashes[record["sha256"]] = record["id"]
        records.append(record)
        print(f"{record['status']:9s} {record['pages']:>4}p {record['sourceName']}")

    existing_documents: list[dict] = []
    if args.manifest.exists():
        try:
            existing_manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            existing_documents = existing_manifest.get("documents", [])
        except (json.JSONDecodeError, OSError) as exc:
            raise SystemExit(f"cannot merge existing manifest {args.manifest}: {exc}") from exc

    documents_by_sha: dict[str, dict] = {}
    for old_record in existing_documents:
        sha = old_record.get("sha256")
        if sha:
            documents_by_sha[sha] = old_record

    # Duplicate runs for the same content update the canonical record; in-run
    # duplicate files only remove their own newly generated text and do not
    # replace the first retained source record.
    for record in records:
        if record.get("status") != "duplicate":
            documents_by_sha[record["sha256"]] = record

    manifest = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "note": "Private extraction only. Do not commit source PDFs, extracted text, or commercial question-bank content.",
        "documents": list(documents_by_sha.values()),
    }
    args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nmanifest: {args.manifest}")
    print(f"unique={len(seen_hashes)} records={len(records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
