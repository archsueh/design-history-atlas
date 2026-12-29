#!/usr/bin/env python3
"""Build a six-page Signal-Proof timeline board from world-history.json.

The axis is explicitly ordinal: source periods span very different durations,
so equal visual spacing is narrative ordering, not proportional time.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "world-history.json"
DEFAULT_OUT = ROOT / "dist" / "world-timeline.html"


def esc(value: object) -> str:
    return html.escape(str("" if value is None else value), quote=True)


def render_event(event: dict, index: int) -> str:
    position = "above" if index % 2 == 0 else "below"
    return f"""
    <li class="node {position}">
      <div class="event-card">
        <div class="event-year">{esc(event.get('year'))}</div>
        <div class="event-label">{esc(event.get('label'))}</div>
      </div>
      <div class="rail" aria-hidden="true"><span class="dot"></span></div>
    </li>"""


def render_lane(lane: dict) -> str:
    items = "".join(f"<li>{esc(x)}</li>" for x in lane.get("items", []))
    return f"""
    <article class="lane">
      <h3>{esc(lane.get('name'))}</h3>
      <ul>{items}</ul>
    </article>"""


def render_period(period: dict, index: int, total: int, source_title: str) -> str:
    events = period.get("events", [])
    lanes = period.get("lanes", [])
    design_items = "".join(f"<li>{esc(x)}</li>" for x in period.get("designContext", []))
    lens_items = "".join(
        f'<div class="lens-note"><span class="lens-badge">宏观解释视角 · 非年表结论</span>'
        f'<strong>{esc(item.get("title", ""))}</strong>'
        f'<p>{esc(item.get("text", ""))}</p>'
        f'<small>{esc(item.get("sourceNote", ""))}</small></div>'
        for item in period.get("lensNotes", [])
    )
    lane_html = "".join(render_lane(x) for x in lanes)
    event_html = "".join(render_event(x, i) for i, x in enumerate(events))
    lane_names = "、".join(esc(x.get("name", "")) for x in lanes)
    description = (
        f"{esc(period.get('title'))}，{esc(period.get('range'))}。"
        f"主线事件 {len(events)} 项；语境分栏：{lane_names}；"
        "并列出与设计史的连接。"
    )

    has_lens = bool(lens_items)
    lens_strip = (
        f'<section class="lens-strip" aria-label="宏观解释视角（解释层 · 非年表结论）">{lens_items}</section>'
        if lens_items else ""
    )
    page_class = "page has-lens" if has_lens else "page"
    return f"""
  <section class="{page_class}" id="period-{esc(period.get('id'))}" aria-labelledby="title-{esc(period.get('id'))}">
    <p class="sr-only">{description}</p>
    <header class="page-head">
      <div class="title-block">
        <div class="eyebrow">WORLD HISTORY × DESIGN CONTEXT · {index + 1:02d}/{total:02d}</div>
        <div class="title-row">
          <h1 id="title-{esc(period.get('id'))}">{esc(period.get('title'))}</h1>
          <span class="range">{esc(period.get('range'))}</span>
        </div>
      </div>
      <p class="summary">{esc(period.get('summary'))}</p>
    </header>

    <div class="timeline-block">
      <div class="block-head">
        <h2>主线节点</h2>
        <span>上下交错仅用于避让；节点按历史叙事顺序排列，不代表等比例时间长度</span>
      </div>
      <ol class="timeline" style="--nodes:{max(len(events), 1)}" aria-label="{esc(period.get('title'))}主线事件">
        <span class="axis" aria-hidden="true"></span>
        {event_html}
      </ol>
    </div>

    <div class="context-grid">
      {lane_html}
      <article class="lane design-lane">
        <h3>设计史连接</h3>
        <ul>{design_items}</ul>
      </article>
    </div>
    {lens_strip}

    <footer class="page-foot">
      <span>资料结构：{source_title}；年代保留“约”“世纪”等原始口径。</span>
      <span>{index + 1} / {total}</span>
    </footer>
  </section>"""


def build(data: dict) -> str:
    periods = data.get("periods", [])
    source_title = esc(data.get("source", {}).get("title", "世界史时间轴"))
    pages = "".join(render_period(p, i, len(periods), source_title) for i, p in enumerate(periods))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{source_title}｜系统重绘版</title>
  <style>
    :root {{
      --paper: #F5F5F4;
      --surface: #FFFFFF;
      --ink: #0A0A0A;
      --body: #303846;
      --muted: #5B6472;
      --line: #D6D3D1;
      --rail: #9AA4B2;
      --blue: #0039A6;
      --blue-soft: #EAF0FA;
      --blue-line: #B9C9E6;
    }}
    * {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    html {{ background: #DDDDD9; }}
    body {{
      margin: 0;
      color: var(--ink);
      font-family: "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      -webkit-font-smoothing: antialiased;
    }}
    .sr-only {{
      position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
      overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0;
    }}
    .toolbar {{
      position: sticky; top: 0; z-index: 10;
      display: flex; justify-content: space-between; align-items: center;
      padding: 10px 20px; background: rgba(10,10,10,.92); color: #F5F5F4;
      font-size: 13px;
    }}
    .toolbar button {{
      border: 1px solid #777; background: var(--blue); color: white;
      padding: 7px 14px; border-radius: 0; cursor: pointer; font: inherit;
    }}
    .page {{
      position: relative;
      width: 1600px;
      height: 900px;
      margin: 24px auto;
      padding: 32px 44px 30px;
      overflow: hidden;
      background: var(--paper);
      box-shadow: 0 14px 40px rgba(0,0,0,.18);
    }}
    .page-head {{
      display: grid; grid-template-columns: 560px minmax(0,1fr);
      gap: 36px; align-items: end;
      padding-bottom: 14px;
      border-bottom: 2px solid var(--ink);
    }}
    .eyebrow {{
      margin-bottom: 8px;
      color: var(--blue);
      font: 600 11px/1.2 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      letter-spacing: .12em;
    }}
    .title-row {{ display: flex; align-items: baseline; gap: 16px; min-width: 0; }}
    h1 {{ margin: 0; font-size: 34px; line-height: 1.08; font-weight: 500; letter-spacing: -.02em; }}
    .range {{
      flex: none; color: var(--blue); font-size: 15px; font-weight: 600;
      border: 1px solid var(--blue-line); background: var(--blue-soft); padding: 5px 9px;
    }}
    .summary {{ margin: 0 0 2px; color: var(--body); font-size: 14px; line-height: 1.65; }}
    .timeline-block {{ margin-top: 14px; }}
    .block-head {{ display: flex; align-items: baseline; justify-content: space-between; gap: 24px; margin-bottom: 2px; }}
    .block-head h2 {{
      margin: 0; font-size: 15px; font-weight: 700;
      padding-left: 9px; border-left: 4px solid var(--blue);
    }}
    .block-head span {{ color: var(--muted); font-size: 11.5px; }}
    .timeline {{
      --axis-y: 146px;
      position: relative;
      display: grid;
      grid-template-columns: repeat(var(--nodes), minmax(0, 1fr));
      height: 292px;
      margin: 0; padding: 0 8px; list-style: none;
    }}
    .axis {{
      position: absolute;
      left: calc(8px + (100% - 16px) / var(--nodes) / 2);
      right: calc(8px + (100% - 16px) / var(--nodes) / 2);
      top: var(--axis-y);
      height: 2px; background: var(--rail);
    }}
    .node {{
      position: relative; z-index: 1;
      display: grid; grid-template-rows: minmax(0,1fr) 24px minmax(0,1fr);
      min-width: 0; height: 292px;
    }}
    .event-card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-top: 2px solid var(--blue);
      padding: 10px 11px;
      overflow: hidden;
    }}
    .node.above .event-card {{
      grid-row: 1; align-self: end; margin-bottom: 10px;
    }}
    .node.below .event-card {{
      grid-row: 3; align-self: start; margin-top: 10px;
    }}
    .event-year {{
      margin-bottom: 5px; color: var(--blue);
      font: 700 12px/1.25 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }}
    .event-label {{ color: var(--ink); font-size: 12.8px; line-height: 1.5; }}
    .rail {{ grid-row: 2; display: flex; justify-content: center; align-items: center; }}
    .dot {{
      width: 12px; height: 12px; border-radius: 50%;
      background: var(--blue); border: 2px solid var(--paper);
      box-shadow: 0 0 0 1px var(--blue);
    }}
    .context-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0,1fr)) 1.16fr;
      gap: 12px;
      margin-top: 14px;
      height: 350px;
    }}
    .lane {{
      display: flex; flex-direction: column;
      min-width: 0; overflow: hidden;
      background: var(--surface); border: 1px solid var(--line);
      padding: 14px 15px;
    }}
    .lane h3 {{
      flex: none; margin: 0 0 12px; padding-left: 9px;
      border-left: 3px solid var(--blue);
      font-size: 15px; line-height: 1.2; font-weight: 700;
    }}
    .lane ul {{
      flex: 1; display: flex; flex-direction: column; gap: 10px;
      margin: 0; padding: 0; list-style: none;
    }}
    .lane li {{
      position: relative; flex: 1;
      display: flex; align-items: center;
      padding: 10px 12px 10px 28px;
      color: var(--body); background: #F7F7F5;
      border: 1px solid #E7E5E4;
      font-size: 13px; line-height: 1.5;
    }}
    .lane li::before {{
      content: ""; position: absolute; left: 12px; top: 50%;
      width: 5px; height: 5px; margin-top: -2.5px; background: var(--blue);
    }}
    .design-lane {{ background: var(--blue-soft); border-color: var(--blue-line); }}
    .design-lane h3 {{ border-left-color: var(--ink); }}
    .design-lane li {{
      background: #F8FBFF; border-color: #D4DEF0;
    }}
    .design-lane li::before {{ background: var(--ink); }}
    .lens-strip {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; }}
    .page.has-lens .timeline, .page.has-lens .node {{ height: 232px; }}
    .page.has-lens .timeline {{ --axis-y: 116px; }}
    .lens-strip .lens-note strong {{ display: inline; margin: 0 0 0 8px; font-size: 12.5px; }}
    .lens-strip .lens-note p {{ margin: 4px 0 3px; }}
    .lens-note {{
      flex: 1 1 520px; min-width: 0;
      margin-top: 0; padding: 9px 13px;
      background: #FFF8EC; border: 1px solid #EAD9B5;
      border-radius: 4px; font-size: 12px; line-height: 1.45; color: #2B2B28;
    }}
    .lens-note strong {{ display: block; margin: 5px 0 3px; font-size: 12.5px; }}
    .lens-note p {{ margin: 0 0 4px; }}
    .lens-note small {{ color: #6B5B3E; font-size: 10.5px; }}
    .lens-badge {{
      display: inline-block; padding: 1px 7px; border-radius: 999px;
      background: #8A5A00; color: #fff; font-size: 10px; font-weight: 600;
    }}
    .page-foot {{
      position: absolute; left: 44px; right: 44px; bottom: 12px;
      display: flex; justify-content: space-between; gap: 24px;
      color: var(--muted); font-size: 10.5px; line-height: 1.35;
    }}
    @media screen {{
      html, body {{ overflow-x: hidden; }}
      .page {{
        margin-right: 0;
        margin-left: 0;
        transform: translateX(var(--board-x, 0px)) scale(var(--board-scale, 1));
        transform-origin: top left;
        margin-bottom: calc(24px - 900px * (1 - var(--board-scale, 1)));
      }}
    }}
    @media print {{
      html, body {{ background: #fff; }}
      .toolbar {{ display: none; }}
      .page {{
        width: 1600px; height: 900px; margin: 0; box-shadow: none;
        page-break-after: always; break-after: page;
      }}
      .page:last-child {{ page-break-after: auto; break-after: auto; }}
      @page {{ size: 1600px 900px; margin: 0; }}
    }}
  </style>
</head>
<body>
  <div class="toolbar">
    <span>{source_title} · 实证蓝系统重绘版</span>
    <button id="print-board" type="button">导出 PDF / 打印</button>
  </div>
  <main>{pages}
  </main>
  <script>
    (function () {{
      const root = document.documentElement;
      function fitPages() {{
        if (window.matchMedia('print').matches) {{
          root.style.removeProperty('--board-scale');
          root.style.removeProperty('--board-x');
          return;
        }}
        const viewportWidth = root.clientWidth;
        const scale = Math.min(1, (viewportWidth - 48) / 1600);
        const x = Math.max(24, (viewportWidth - 1600 * scale) / 2);
        root.style.setProperty('--board-scale', String(scale));
        root.style.setProperty('--board-x', `${{x}}px`);
      }}
      document.getElementById('print-board').addEventListener('click', () => window.print());
      window.addEventListener('resize', fitPages, {{ passive: true }});
      window.addEventListener('beforeprint', () => {{
        root.style.removeProperty('--board-scale');
        root.style.removeProperty('--board-x');
      }});
      window.addEventListener('afterprint', fitPages);
      fitPages();
    }}());
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    data = json.loads(args.data.read_text(encoding="utf-8"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build(data), encoding="utf-8")
    print(f"built {args.out} ({args.out.stat().st_size} bytes), periods={len(data.get('periods', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
