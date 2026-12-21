#!/usr/bin/env python3
"""Validate JSON data and build a dependency-free dist/index.html."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SRC_DIR = ROOT / "src"
DIST_DIR = ROOT / "dist"


def load_json(name: str):
    path = DATA_DIR / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"missing data file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"invalid JSON in {path}: {exc}") from exc


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"data validation failed: {message}")


def validate(data: dict) -> None:
    meta = data["meta"]
    history = data["worldHistory"]
    framework = data["framework"]
    questions = data["questions"]
    sources = data["sources"]
    atlas = data["atlas"]

    require(meta.get("name"), "meta.name is required")
    require(atlas.get("provider", {}).get("demo"), "atlas.provider.demo is required")
    atlas_links = atlas.get("links", [])
    require(len(atlas_links) >= 6, "atlas should contain period deep links")
    atlas_ids = [x.get("id") for x in atlas_links]
    require(all(atlas_ids), "atlas links need ids")
    require(len(atlas_ids) == len(set(atlas_ids)), "atlas link ids must be unique")
    for link in atlas_links:
        target = link.get("target", {})
        require(isinstance(target, dict) and target, f"{link.get('id')} needs target params")
        require(
            any(k in target for k in ("year", "place", "event", "person")),
            f"{link.get('id')} target needs year/place/event/person"
        )
    require(len(history.get("periods", [])) == 6, "worldHistory should contain six periods")
    period_ids = {p.get("id") for p in history.get("periods", [])}
    for period in history["periods"]:
        for key in ("id", "title", "range", "summary", "lanes", "designContext", "events"):
            require(key in period, f"period {period.get('id')} missing {key}")
        require(period["lanes"], f"period {period['id']} needs lanes")
        require(period["designContext"], f"period {period['id']} needs designContext")

    world_provider = atlas.get("worldProvider", {})
    require(world_provider.get("demo"), "atlas.worldProvider.demo is required")
    world_links = atlas.get("worldLinks", [])
    require(len(world_links) == 6, "atlas.worldLinks should contain six world-history periods")
    world_ids = [x.get("id") for x in world_links]
    require(all(world_ids), "world atlas links need ids")
    require(len(world_ids) == len(set(world_ids)), "world atlas link ids must be unique")
    require(not set(atlas_ids) & set(world_ids), "china and world atlas link ids must not overlap")
    for link in world_links:
        target = link.get("target", {})
        year = target.get("year")
        require(isinstance(year, int) and not isinstance(year, bool), f"{link.get('id')} needs an integer year")
        require(target.get("view") in ("globe", "flat"), f"{link.get('id')} view must be globe or flat")
        require(link.get("periodId") in period_ids, f"{link.get('id')} periodId must match a world-history period")

    require(len(framework.get("subjects", [])) >= 3, "framework needs at least three subjects")
    require(len(framework.get("questionTypes", [])) >= 6, "framework needs question types")

    ids = [q.get("id") for q in questions]
    require(all(ids), "every question needs an id")
    require(len(ids) == len(set(ids)), "question ids must be unique")

    period_ids = {p["id"] for p in history["periods"]}
    valid_types = {t["id"] for t in framework["questionTypes"]}
    for q in questions:
        for key in ("id", "type", "question"):
            require(q.get(key), f"question {q.get('id')} missing {key}")
        require(q["type"] in valid_types, f"{q['id']} has unsupported type {q['type']}")
        if q.get("periodId"):
            require(q["periodId"] in period_ids, f"{q['id']} references unknown period")
        if q["type"] == "choice":
            options = q.get("options")
            answer = q.get("answerIndex")
            require(isinstance(options, list) and len(options) >= 2, f"{q['id']} needs options")
            require(isinstance(answer, int) and 0 <= answer < len(options), f"{q['id']} answerIndex invalid")
        elif q["type"] in {"term", "short", "essay", "material"}:
            answer = q.get("answer")
            require(isinstance(answer, dict), f"{q['id']} needs answer object")
            require(answer.get("summary") or answer.get("points"), f"{q['id']} needs summary or points")

    require(sources.get("local") is not None, "sources.local is required")
    require(sources.get("publicSyllabi") is not None, "sources.publicSyllabi is required")


def main() -> int:
    data = {
        "meta": load_json("meta.json"),
        "worldHistory": load_json("world-history.json"),
        "framework": load_json("design-framework.json"),
        "questions": load_json("questions.sample.json"),
        "sources": load_json("sources.json"),
        "atlas": load_json("atlas.json"),
    }
    validate(data)

    template = (SRC_DIR / "template.html").read_text(encoding="utf-8")
    styles = (SRC_DIR / "styles.css").read_text(encoding="utf-8")
    app = (SRC_DIR / "app.js").read_text(encoding="utf-8")
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    data_json = data_json.replace("</", "<\\/")

    html = (
        template
        .replace("__STYLES__", styles)
        .replace("__DATA__", data_json)
        .replace("__APP__", app)
    )

    DIST_DIR.mkdir(exist_ok=True)
    output = DIST_DIR / "index.html"
    output.write_text(html, encoding="utf-8")
    print(f"built {output} ({output.stat().st_size:,} bytes)")
    print(f"periods={len(data['worldHistory']['periods'])} "
          f"units={sum(len(s['units']) for s in data['framework']['subjects'])} "
          f"questions={len(data['questions'])} "
          f"atlasLinks={len(data['atlas']['links'])}+"
          f"{len(data['atlas'].get('worldLinks', []))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
