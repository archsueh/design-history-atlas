#!/usr/bin/env python3
"""Render local mind-map PDFs into cached images and a private manifest.

The manifest may contain absolute local source paths and therefore stays under
private-data/. The website build only receives page labels and image data URLs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_ROOT = Path.home() / "Downloads" / "26 云艺"
DEFAULT_IMAGE_DIR = ROOT / "private-data" / "mindmaps"
DEFAULT_EXTRA_DIR = ROOT / "private-data" / "mindmap-extras"
DEFAULT_MANIFEST = ROOT / "private-data" / "mindmaps-manifest.json"

CHINA_ID = "china-craft-chapter-maps"
WORLD_A3_ID = "world-design-a3-maps"
WORLD_DETAIL_ID = "world-design-detail-maps"

CHINA_ORDER = [
    "原始社会", "商", "周", "春秋战国", "秦汉", "六朝", "隋唐",
    "宋", "元", "明", "清", "近代", "新中国",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def chapter_label(stem: str) -> str:
    label = re.sub(r"(?:思维导图|导图)$", "", stem).strip(" -_　")
    return label or stem


def china_order_key(label: str) -> tuple[int, str]:
    for index, keyword in enumerate(CHINA_ORDER):
        if keyword in label:
            return index, label
    return len(CHINA_ORDER), label


def collection_for(path: Path) -> tuple[str, str] | None:
    text = str(path)
    if "中国工艺美术史导图" in text or ("中国工艺美术史" in text and "导图" in path.name):
        return CHINA_ID, "中国工艺美术史分章导图"
    if "知识点精讲精练" in path.name:
        return WORLD_DETAIL_ID, "世界现代设计史知识点精讲精练导图"
    if path.name.startswith("00-世界现代设计史思维导图"):
        return WORLD_A3_ID, "世界现代设计史思维导图（A3 打印版）"
    if "导图" in path.name or "思维导图" in path.name:
        stable = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:8]
        return f"other-{stable}", path.stem
    return None


def render_pdf(
    pdf_path: Path,
    collection_id: str,
    image_dir: Path,
    width: int,
    quality: int,
    source_sha: str,
) -> list[dict]:
    output_dir = image_dir / collection_id
    output_dir.mkdir(parents=True, exist_ok=True)
    pages: list[dict] = []

    with pymupdf.open(pdf_path) as document:
        for index, page in enumerate(document, start=1):
            zoom = width / max(page.rect.width, 1)
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            image_name = f"{source_sha[:10]}-p{index:03d}.jpg"
            image_path = output_dir / image_name
            pixmap.save(image_path, jpg_quality=quality)
            pages.append({
                "page": index,
                "label": f"PDF p.{index}",
                "image": str(image_path.relative_to(ROOT)),
                "mediaType": "image/jpeg",
                "width": pixmap.width,
                "height": pixmap.height,
            })
    return pages


def load_extras(extra_dir: Path) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = {}
    if not extra_dir.exists():
        return result

    allowed = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    for collection_dir in sorted(extra_dir.iterdir()):
        if not collection_dir.is_dir():
            continue
        pages = []
        for index, image_path in enumerate(sorted(collection_dir.iterdir()), start=1):
            media_type = allowed.get(image_path.suffix.lower())
            if not media_type:
                continue
            pages.append({
                "page": index,
                "label": chapter_label(image_path.stem),
                "image": str(image_path.relative_to(ROOT)),
                "mediaType": media_type,
                "width": None,
                "height": None,
            })
        if pages:
            result[collection_dir.name] = pages
    return result


def build_manifest(source_root: Path, image_dir: Path, width: int, quality: int) -> dict:
    pdf_paths = sorted(set(source_root.rglob("*导图*.pdf")))
    seen_sha: set[str] = set()
    collections: dict[str, dict] = {}

    for pdf_path in pdf_paths:
        if not pdf_path.is_file():
            continue
        classified = collection_for(pdf_path)
        if classified is None:
            continue

        source_sha = sha256_file(pdf_path)
        if source_sha in seen_sha:
            continue
        seen_sha.add(source_sha)

        collection_id, collection_title = classified
        print(f"render {collection_id}: {pdf_path.name}")
        rendered_pages = render_pdf(
            pdf_path, collection_id, image_dir, width, quality, source_sha
        )

        collection = collections.setdefault(collection_id, {
            "id": collection_id,
            "title": collection_title,
            "sources": [],
            "pages": [],
        })
        source_title = pdf_path.name
        collection["sources"].append({
            "title": source_title,
            "path": str(pdf_path),
            "sha256": source_sha,
            "pageCount": len(rendered_pages),
        })

        is_china_chapter = collection_id == CHINA_ID
        for page in rendered_pages:
            item = {
                **page,
                "sourceTitle": source_title,
                "sourcePath": str(pdf_path),
            }
            if is_china_chapter:
                item["label"] = chapter_label(pdf_path.stem)
                item["chapter"] = item["label"]
            collection["pages"].append(item)

    if CHINA_ID in collections:
        # Each chapter is a separate one-page PDF; ordering is a display order,
        # not a physical page number inside one combined PDF.
        collections[CHINA_ID]["pages"].sort(
            key=lambda p: china_order_key(p.get("chapter", p.get("label", "")))
        )

    for collection_id, extra_pages in load_extras(DEFAULT_EXTRA_DIR).items():
        collection = collections.setdefault(collection_id, {
            "id": collection_id,
            "title": "本地补充导图",
            "sources": [],
            "pages": [],
        })
        collection["pages"].extend(extra_pages)

    order = [
        "world-exam-framework-overview",
        CHINA_ID,
        WORLD_A3_ID,
        WORLD_DETAIL_ID,
    ]
    ordered_ids = order + sorted(cid for cid in collections if cid not in order)
    return {
        "version": 1,
        "imageWidth": width,
        "jpegQuality": quality,
        "collections": [collections[cid] for cid in ordered_ids if cid in collections],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCE_ROOT)
    parser.add_argument("--image-dir", type=Path, default=DEFAULT_IMAGE_DIR)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--width", type=int, default=1000)
    parser.add_argument("--quality", type=int, default=58)
    args = parser.parse_args()

    if not args.source_root.exists():
        raise SystemExit(f"source root not found: {args.source_root}")

    args.image_dir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest = build_manifest(args.source_root, args.image_dir, args.width, args.quality)
    args.manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    page_count = sum(len(x["pages"]) for x in manifest["collections"])
    print(f"collections={len(manifest['collections'])} pages={page_count}")
    print(f"manifest -> {args.manifest}")
    print(f"images -> {args.image_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
