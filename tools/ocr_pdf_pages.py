#!/usr/bin/env python3
"""OCR selected scanned-PDF pages with MediaKit image-ocr.

Private outputs stay under private-data/ocr/. Existing page JSON is skipped,
so an interrupted batch can be resumed by rerunning the same command.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "private-data" / "extraction-manifest.json"
OUT_ROOT = ROOT / "private-data" / "ocr"


def find_doc(prefix: str) -> dict:
    docs = json.loads(MANIFEST.read_text(encoding="utf-8"))["documents"]
    matches = [x for x in docs if x.get("sha256", "").startswith(prefix)]
    if len(matches) != 1:
        raise SystemExit(f"expected one manifest match for {prefix}, got {len(matches)}")
    return matches[0]


def extract_json(stdout: str) -> dict:
    start = stdout.find("{")
    if start < 0:
        raise ValueError("OCR CLI returned no JSON")
    return json.loads(stdout[start:])


def ocr_page(page, out_json: Path, zoom_cap: float = 2.0) -> int:
    rect = page.rect
    zoom = min(3840 / rect.height, 2160 / rect.width, zoom_cap)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=True) as tmp:
        pix.save(tmp.name, jpg_quality=88)
        proc = subprocess.run(
            ["mediakit-cli", "image", "image-ocr", "--image-url", tmp.name],
            capture_output=True,
            text=True,
            timeout=180,
        )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
    data = extract_json(proc.stdout)
    if not data.get("success", False):
        raise RuntimeError(str(data.get("error") or data)[:500])
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    blocks = data.get("ocr_result") or []
    return len(blocks)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sha_prefix")
    parser.add_argument("--start", type=int, default=1, help="1-based first page")
    parser.add_argument("--end", type=int, default=0, help="1-based last page; 0 means all")
    parser.add_argument("--sleep", type=float, default=0.25)
    args = parser.parse_args()

    meta = find_doc(args.sha_prefix)
    pdf_path = Path(meta["sourcePath"])
    doc = pymupdf.open(pdf_path)
    end = args.end or len(doc)
    start0 = max(0, args.start - 1)
    end0 = min(len(doc), end)

    safe_name = re.sub(r"[^\w一-鿿.-]+", "_", pdf_path.stem)[:80]
    out_dir = OUT_ROOT / f"{args.sha_prefix}-{safe_name}"
    json_dir = out_dir / "pages"
    json_dir.mkdir(parents=True, exist_ok=True)
    combined = out_dir / "ocr.txt"

    print(f"{pdf_path.name}: pages {start0 + 1}-{end0} -> {out_dir}")
    text_parts = []
    for idx in range(start0, end0):
        page_no = idx + 1
        out_json = json_dir / f"p{page_no:04d}.json"
        try:
            if out_json.exists():
                data = json.loads(out_json.read_text(encoding="utf-8"))
                status = "cached"
            else:
                count = ocr_page(doc[idx], out_json)
                data = json.loads(out_json.read_text(encoding="utf-8"))
                status = f"{count} blocks"
                time.sleep(args.sleep)
            lines = [b.get("content", "") for b in data.get("ocr_result", []) if b.get("content")]
            text_parts.append(f"\n===== PAGE {page_no} =====\n" + "\n".join(lines))
            print(f"p{page_no:04d} {status}", flush=True)
        except Exception as exc:  # keep batch resumable; record failure and continue
            text_parts.append(f"\n===== PAGE {page_no} OCR_ERROR =====\n{exc}\n")
            print(f"p{page_no:04d} ERROR {exc}", flush=True)

    # Rebuild combined text from all cached page JSON so reruns do not duplicate.
    all_parts = []
    for jf in sorted(json_dir.glob("p*.json")):
        page_no = int(jf.stem[1:])
        data = json.loads(jf.read_text(encoding="utf-8"))
        lines = [b.get("content", "") for b in data.get("ocr_result", []) if b.get("content")]
        all_parts.append(f"===== PAGE {page_no} =====\n" + "\n".join(lines))
    combined.write_text("\n\n".join(all_parts), encoding="utf-8")
    print(f"combined: {combined} ({combined.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
