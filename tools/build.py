#!/usr/bin/env python3
"""Validate JSON data and build a dependency-free dist/index.html."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from normalize_question_typography import normalize_questions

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


def validate_theory(module: dict, expected_id: str, label: str, min_groups: int, min_nodes: int):
    require(module.get("id") == expected_id, f"{label}.id must be {expected_id}")
    require(module.get("name"), f"{label}.name is required")
    groups = module.get("groups", [])
    require(len(groups) >= min_groups, f"{label} should contain at least {min_groups} groups")
    group_ids = []
    source_ids = set()
    node_count = 0
    for group in groups:
        require(group.get("id") and group.get("title"), f"{label} group id/title required")
        group_ids.append(group["id"])
        group_source_ids = group.get("sourceIds", [])
        require(isinstance(group_source_ids, list), f"{label} group {group['id']} sourceIds must be a list")
        source_ids.update(group_source_ids)
        nodes = group.get("nodes", [])
        require(nodes, f"{label} group {group.get('id')} needs nodes")
        node_count += len(nodes)
        for node in nodes:
            require(node.get("title"), f"{label} node in {group.get('id')} missing title")
    require(len(group_ids) == len(set(group_ids)), f"{label} group ids must be unique")
    require(node_count >= min_nodes, f"{label} should contain at least {min_nodes} core nodes")
    return node_count, source_ids


def validate(data: dict) -> None:
    # Guard against template-interpolated helper calls whose definition was removed
    app_js = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
    for fname in sorted(set(re.findall(r"\$\{\s*([a-zA-Z_]\w*)\s*\(", app_js))):
        has_def = (
            re.search(rf"\bfunction\s+{re.escape(fname)}\b", app_js)
            or re.search(rf"\b(?:const|let|var)\s+{re.escape(fname)}\b", app_js)
            or fname in {"String", "Number", "Math", "Object", "Array"}
        )
        require(bool(has_def), f"src/app.js template calls undefined helper: {fname}()")
    meta = data["meta"]
    history = data["worldHistory"]
    art = data["artHistory"]
    art_timeline = data["artTimeline"]
    framework = data["framework"]
    design_theory = data["designTheory"]
    art_theory = data["artTheory"]
    questions = data["bankQuestions"]
    sources = data["sources"]
    atlas = data["atlas"]
    mindmaps = data["mindmaps"]
    academic = data["academicSources"]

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

    art_periods = art.get("periods", [])
    require(len(art_periods) == 6, "artHistory should contain six aligned periods")
    art_ids = [p.get("id") for p in art_periods]
    require(all(art_ids), "art periods need ids")
    require(len(art_ids) == len(set(art_ids)), "art period ids must be unique")
    for period in art_periods:
        require(period.get("worldPeriodId") in period_ids, f"art period {period.get('id')} must align to worldHistory")
        tracks = period.get("tracks", [])
        require(len(tracks) == 2, f"art period {period.get('id')} needs china and world tracks")
        track_ids = [t.get("id") for t in tracks]
        require(set(track_ids) == {"china", "world"}, f"art period {period.get('id')} tracks must be china/world")
        for track in tracks:
            for key in ("name", "media", "movements", "works", "designLinks"):
                require(track.get(key), f"art {period.get('id')}/{track.get('id')} missing {key}")

    require(art_timeline.get("title"), "artTimeline.title is required")
    domain = art_timeline.get("domain", {})
    require(isinstance(domain.get("startYear"), int), "artTimeline.domain.startYear must be an integer")
    require(isinstance(domain.get("endYear"), int), "artTimeline.domain.endYear must be an integer")
    require(domain["startYear"] < domain["endYear"], "artTimeline domain must have start < end")
    timeline_periods = {x.get("id") for x in art_timeline.get("periods", [])}
    require("all" in timeline_periods, "artTimeline periods must include all")
    require({x for x in timeline_periods if x != "all"} == set(art_ids), "artTimeline periods must align to artHistory")
    phases = {x.get("id") for x in art_timeline.get("phases", [])}
    require(len(phases) == 6, "artTimeline should define six phases")
    art_movements = art_timeline.get("movements", [])
    require(len(art_movements) >= 24, "artTimeline should contain at least 24 curated entries")
    movement_ids = [x.get("id") for x in art_movements]
    require(all(movement_ids), "artTimeline movement ids are required")
    require(len(movement_ids) == len(set(movement_ids)), "artTimeline movement ids must be unique")
    for item in art_movements:
        for key in ("name", "fullTitle", "startYear", "endYear", "yearLabel", "region", "periodId", "phaseId"):
            require(key in item and item.get(key) not in (None, ""), f"artTimeline {item.get('id')} missing {key}")
        require(isinstance(item["startYear"], int), f"{item['id']} startYear must be integer")
        require(isinstance(item["endYear"], int), f"{item['id']} endYear must be integer")
        require(item["startYear"] <= item["endYear"], f"{item['id']} startYear must be <= endYear")
        require(
            item["startYear"] >= domain["startYear"] and item["endYear"] <= domain["endYear"],
            f"{item['id']} year range must stay within artTimeline.domain"
        )
        require(item["periodId"] in art_ids, f"{item['id']} periodId must match artHistory")
        require(item["phaseId"] in phases, f"{item['id']} phaseId must match timeline phases")
        require(item["region"] in {"china", "world"}, f"{item['id']} region must be china/world")
        for key in ("people", "works", "evaluation"):
            require(isinstance(item.get(key), list) and item[key], f"{item['id']} needs {key} list")

    compare_provider = atlas.get("compareProvider", {})
    require(compare_provider.get("chinaDemo"), "atlas.compareProvider.chinaDemo is required")
    require(compare_provider.get("worldDemo"), "atlas.compareProvider.worldDemo is required")
    compare_years = atlas.get("compareYears", [])
    require(len(compare_years) == 6, "atlas.compareYears should contain six aligned periods")
    for item in compare_years:
        year = item.get("year")
        require(isinstance(year, int) and not isinstance(year, bool), "compare year must be an integer")
        require(-3400 <= year <= 2024, "compare year must be within upstream world-map coverage")
        require(item.get("periodId") in period_ids, f"compare year {year} periodId must match a world period")
        require(item.get("chinaHint") and item.get("worldHint"), f"compare year {year} needs hints")

    require(len(framework.get("subjects", [])) >= 2, "framework needs China and world history subjects")
    for subject in framework.get("subjects", []):
        for u_idx, unit in enumerate(subject.get("units", [])):
            require(isinstance(unit, dict), f"framework subject {subject.get('id')} unit {u_idx} must be a complete object, not bare string")
            require(unit.get("title") and unit.get("period") and unit.get("detail"), f"unit {subject.get('id')}[{u_idx}] needs title/period/detail")
            children = unit.get("children") or []
            require(isinstance(children, list) and len(children) >= 4, f"unit {subject.get('id')}[{u_idx}] needs at least 4 bullet points")
    require(len(framework.get("questionTypes", [])) >= 6, "framework needs question types")
    style_axis = framework.get("styleAxis", {})
    style_items = style_axis.get("items", [])
    require(len(style_items) == 16, "framework.styleAxis needs exactly 16 style nodes")
    driver_note = style_axis.get("driverNote") or {}
    require(driver_note.get("title") and driver_note.get("text"), "styleAxis.driverNote needs title/text")
    require(len(driver_note.get("points") or []) >= 2, "styleAxis.driverNote needs at least 2 points")
    require(driver_note.get("caveat"), "styleAxis.driverNote needs caveat (non-exam perspective note)")
    require(driver_note.get("lens") == "macro-interpretation" and driver_note.get("sourceNote"), "styleAxis.driverNote needs structured lens and sourceNote")
    style_ids = [x.get("id") for x in style_items]
    require(len(set(style_ids)) == len(style_ids), "styleAxis item ids must be unique")
    world_units_len = next((len(s.get("units", [])) for s in framework["subjects"] if s.get("id") == "world"), 0)
    prev_start = None
    for item in style_items:
        for key in ("shortName", "name", "yearLabel", "range", "region", "color"):
            require(item.get(key), f"styleAxis {item.get('id')} missing {key}")
        require(len(item.get("palette", [])) >= 3, f"styleAxis {item['id']} needs at least 3 palette colors")
        require(item.get("visual") and item.get("people") and item.get("works") and item.get("notes"), f"styleAxis {item['id']} needs visual/people/works/notes")
        start_y = item.get("startYear")
        require(isinstance(start_y, int), f"styleAxis {item['id']} startYear must be int")
        if prev_start is not None:
            require(start_y > prev_start, f"styleAxis {item['id']} startYear must strictly increase left-to-right")
        prev_start = start_y
        u_idx = item.get("unitIndex")
        require(isinstance(u_idx, int) and 0 <= u_idx < world_units_len, f"styleAxis {item['id']} unitIndex out of range")
    panorama = framework.get("panorama", {})
    for subject in framework["subjects"]:
        subject_id = subject.get("id")
        panorama_config = panorama.get(subject_id)
        require(panorama_config, f"framework.panorama.{subject_id} is required")
        phases = panorama_config.get("phases", panorama_config.get("columns", []))
        require(len(phases) >= 3, f"framework.panorama.{subject_id} needs at least 3 phases")
        all_indexes = []
        for phase in phases:
            require(phase.get("title"), f"framework.panorama.{subject_id} phase title required")
            indexes = phase.get("unitIndexes", [])
            require(isinstance(indexes, list) and indexes, f"framework.panorama.{subject_id} phase needs unitIndexes")
            require(
                all(isinstance(i, int) and 0 <= i < len(subject.get("units", [])) for i in indexes),
                f"framework.panorama.{subject_id} has invalid unit index"
            )
            all_indexes.extend(indexes)
        require(
            sorted(all_indexes) == list(range(len(subject.get("units", [])))),
            f"framework.panorama.{subject_id} must cover every unit exactly once"
        )

    design_theory_count, design_theory_sources = validate_theory(
        design_theory, "design-theory", "designTheory", 4, 12
    )
    art_theory_count, art_theory_sources = validate_theory(
        art_theory, "art-theory", "artTheory", 5, 14
    )
    theory_source_ids = design_theory_sources | art_theory_sources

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
        require(q["type"] in {"choice", "fill", "tf", "term", "short", "essay", "material"}, f"{q['id']} bad type {q['type']}")
        if q["type"] == "choice":
            options = q.get("options")
            answer = q.get("answerIndex")
            require(isinstance(options, list) and len(options) >= 2, f"{q['id']} needs options")
            require((isinstance(answer, int) and 0 <= answer < len(options)) or bool(str(q.get("answerText") or "").strip()), f"{q['id']} needs answerIndex or answerText")
        else:
            has_text = bool(str(q.get("answerText") or "").strip())
            answer = q.get("answer")
            has_obj = isinstance(answer, dict) and bool(answer.get("summary") or answer.get("points"))
            require(has_text or has_obj, f"{q['id']} needs answerText or answer object")
    require(len(questions) >= 800, f"bankQuestions expected full bank (>=800), got {len(questions)}")
    for extra_key in ("sourceCatalog", "mindmapTrees", "movementTimeline"):
        require(isinstance(data.get(extra_key), (dict, list)), f"{extra_key} is required")
    movement_items = data["movementTimeline"].get("movements", [])
    require(len(movement_items) >= 30, "movementTimeline needs curated movements")

    require(sources.get("local") is not None, "sources.local is required")
    require(sources.get("publicSyllabi") is not None, "sources.publicSyllabi is required")

    map_collections = mindmaps.get("collections", [])
    require(len(map_collections) >= 3, "mindmaps should register the known map collections")
    map_ids = [x.get("id") for x in map_collections]
    require(all(map_ids), "mindmap collections need ids")
    require(len(map_ids) == len(set(map_ids)), "mindmap collection ids must be unique")
    for collection in map_collections:
        require(collection.get("title"), f"mindmap {collection.get('id')} needs title")
        require(collection.get("sourceTitle"), f"mindmap {collection.get('id')} needs sourceTitle")
        require(isinstance(collection.get("expectedPages"), int), f"mindmap {collection.get('id')} expectedPages must be an integer")

    require(academic.get("principle"), "academicSources.principle is required")
    require(len(academic.get("tiers", [])) >= 3, "academicSources should explain source priority tiers")
    academic_works = academic.get("works", [])
    require(len(academic_works) >= 6, "academicSources should contain verified translated works")
    academic_ids = [x.get("id") for x in academic_works]
    require(all(academic_ids), "academic work ids are required")
    require(len(academic_ids) == len(set(academic_ids)), "academic work ids must be unique")
    for work in academic_works:
        for key in ("title", "author", "publication", "note"):
            require(work.get(key), f"academic work {work.get('id')} missing {key}")
    unknown_theory_sources = theory_source_ids - set(academic_ids)
    require(not unknown_theory_sources, f"theory sourceIds not found: {sorted(unknown_theory_sources)}")

    validate_p1_extensions(data)


def validate_p1_extensions(data: dict) -> None:
    """P1 gates: fact/interpretation separation, unitIds sync, slug & exchangeLinks rules."""
    framework = data["framework"]
    unit_map = {}
    for subject in framework["subjects"]:
        for unit in subject["units"]:
            uid = unit.get("id")
            require(isinstance(uid, str) and uid and unit.get("shortTitle"), "every framework unit needs id and shortTitle")
            require(uid not in unit_map, f"duplicate framework unit id {uid}")
            unit_map[uid] = unit

    def check_lens_items(items, where):
        require(isinstance(items, list), f"{where} lensNotes must be a list")
        for it in items:
            require(isinstance(it, dict) and it.get("lens") and it.get("title") and it.get("text") and it.get("sourceNote"), f"{where} invalid lens item")

    for p in data["worldHistory"]["periods"]:
        for s in p.get("designContext", []):
            require("赫拉利" not in s and "〔宏观解释" not in s, f"interpretation string mixed into period {p['id']} designContext: {s[:40]}")
        if p.get("lensNotes") is not None:
            check_lens_items(p["lensNotes"], f"period {p['id']}")

    def walk_theory_nodes(nodes, group_id):
        for node in nodes:
            children = node.get("children") or []
            for child in children:
                if isinstance(child, str):
                    require("〔宏观解释视角" not in child, f"handwritten lens prefix still in {group_id}/{node.get('title')}")
                elif isinstance(child, dict):
                    walk_theory_nodes([child], group_id)
            if "lensNotes" in node:
                check_lens_items(node["lensNotes"], f"{group_id}/{node.get('title')}")

    for group in data["artTheory"]["groups"]:
        walk_theory_nodes(group.get("nodes", []), group.get("id", "group"))

    # unitIds must match audited mapping table exactly, and never overwrite chapter
    from apply_chapter_unit_map import apply_unit_ids, load_mapping, load_unit_index
    mapping = load_mapping()
    unit_index = load_unit_index()
    expected_bank = apply_unit_ids(data["bankQuestions"], mapping, unit_index)
    for q, eq in zip(data["bankQuestions"], expected_bank):
        require(isinstance(q.get("unitIds"), list), f"question {q.get('id')} missing unitIds list")
        require(len(q["unitIds"]) == len(set(q["unitIds"])) and all(u in unit_map for u in q["unitIds"]), f"question {q.get('id')} invalid unitIds")
        require(q["unitIds"] == eq["unitIds"], f"question {q.get('id')} unitIds out of sync with chapter_unit_map.json")

    # Exact-slug cross-link verification (12 exact slug overlaps; movement primary keys unchanged)
    style_items = framework["styleAxis"]["items"]
    style_ids = {s["id"] for s in style_items}
    movement_ids = {m["id"] for m in data["movementTimeline"]["movements"]}
    overlap = style_ids & movement_ids
    require(len(overlap) == 12, f"expected 12 exact slug overlaps between styleAxis and movements, got {len(overlap)}")

    # Q3 exchangeLinks four gates (including verifiable anchor quotes)
    allowed_channels = {"贸易往来", "技术传播", "人物往来与迁徙", "使节与外交", "展览与出版传播", "战争与接触"}
    exchanges = data["atlas"].get("exchangeLinks", [])
    require(len(exchanges) >= 5, "atlas.exchangeLinks pilot needs at least 5 curated cards")
    ex_ids = [c.get("id") for c in exchanges]
    require(len(ex_ids) == len(set(ex_ids)), "exchangeLinks ids must be unique")
    wh_by_id = {p["id"]: p for p in data["worldHistory"]["periods"]}
    ah_by_id = {p["id"]: p for p in data["artHistory"]["periods"]}
    for card in exchanges:
        cid = card.get("id")
        require(isinstance(card.get("startYear"), int) and isinstance(card.get("endYear"), int) and card["startYear"] < card["endYear"], f"{cid} invalid period range")
        require(card.get("channels") and set(card["channels"]) <= allowed_channels, f"{cid} channels must be traceable exchange channels, not parallel coexistence")
        require(card.get("facts") and isinstance(card["facts"], list), f"{cid} needs facts list")
        require(card.get("chinaAnchors") and card.get("worldAnchors"), f"{cid} needs anchors on BOTH sides")
        check_lens_items(card.get("interpretation", []), f"{cid} interpretation")
        require(card.get("sides", {}).get("china") and card.get("sides", {}).get("world"), f"{cid} needs both side labels")
        for side_key in ("chinaAnchors", "worldAnchors"):
            for ref in card[side_key]:
                rt, rid = ref.get("refType"), ref.get("refId")
                target = unit_map.get(rid) if rt == "unit" else (wh_by_id.get(rid) if rt == "worldPeriod" else (ah_by_id.get(rid) if rt == "artPeriod" else None))
                require(target is not None, f"{cid} anchor target missing: {rt}:{rid}")
                require(isinstance(ref.get("quote"), str) and ref["quote"] and ref["quote"] in json.dumps(target, ensure_ascii=False), f"{cid} anchor quote not found verbatim in {rt}:{rid}: {ref.get('quote')!r}")


def main() -> int:
    data = {
        "meta": load_json("meta.json"),
        "worldHistory": load_json("world-history.json"),
        "artHistory": load_json("art-history.json"),
        "artTimeline": load_json("art-timeline.json"),
        "framework": load_json("design-framework.json"),
        "designTheory": load_json("design-theory.json"),
        "artTheory": load_json("art-theory.json"),
        "bankQuestions": normalize_questions(load_json("question-bank.json")["questions"]),
        "mindmapTrees": load_json("mindmap-trees.json"),
        "movementTimeline": load_json("design-movements.json"),
        "sourceCatalog": json.loads((ROOT / "tools" / "source_catalog.json").read_text(encoding="utf-8")),
        "sources": load_json("sources.json"),
        "atlas": load_json("atlas.json"),
        "mindmaps": load_json("mindmaps.json"),
        "academicSources": load_json("academic-sources.json"),
    }
    validate(data)

    template = (SRC_DIR / "template.html").read_text(encoding="utf-8")
    styles = (SRC_DIR / "styles.css").read_text(encoding="utf-8")
    app = (SRC_DIR / "app.js").read_text(encoding="utf-8")
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    data_json = data_json.replace("</", "<\\/")
    require("/Users/" not in data_json, "built BANK_DATA contains local absolute /Users/ path")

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
          f"artPeriods={len(data['artHistory']['periods'])} "
          f"units={sum(len(s['units']) for s in data['framework']['subjects'])} "
          f"designTheoryNodes={sum(len(g.get('nodes', [])) for g in data['designTheory']['groups'])} "
          f"artTheoryNodes={sum(len(g.get('nodes', [])) for g in data['artTheory']['groups'])} "
          f"questions={len(data['bankQuestions'])} "
          f"atlasLinks={len(data['atlas']['links'])}+"
          f"{len(data['atlas'].get('worldLinks', []))} "
          f"compareYears={len(data['atlas'].get('compareYears', []))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
