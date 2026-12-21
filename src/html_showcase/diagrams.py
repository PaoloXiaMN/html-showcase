"""10 Client-Understanding & Live-Interaction Consulting Diagrams (pure inline SVG & semantic CSS, zero external CDN).

Types:
1. before-after  — Pain points vs transformation gains (dual-card or row-bridge)
2. flow          — Phased process / delivery roadmap with animated directional connectors
3. swimlane      — Human-AI handoff / cross-department workflow swimlanes
4. architecture  — Layered technical/business blueprint + vertical security guardrail
5. flywheel      — Closed-loop data/business compounding cycle (pure SVG, multi-line smart wrap)
6. quadrant      — 2x2 prioritization matrix with quick-win zone & pulse halos (pure SVG)
7. gantt         — Project schedule & milestone Gantt chart (pure SVG)
8. timeline      — Strategic evolution / milestone timeline
9. checklist     — Live interactive 1-9 readiness self-assessment
10. review-slip  — Human-in-the-loop exception review UI mockup
"""

import html
import math
from typing import Any, Dict, List


from .utils import _esc
from .projection import clauses, phase_icon, units


def _wrap_svg_lines(raw: str, max_chars: int = 13, max_lines: int = 2) -> List[str]:
    """Split CJK/mixed text into balanced SVG lines without abrupt mid-clause amputation."""
    s = str(raw or "").strip()
    if not s:
        return []
    if len(s) <= max_chars:
        return [s]
    lines: List[str] = []
    rem = s
    while rem and len(lines) < max_lines:
        if len(rem) <= max_chars:
            lines.append(rem)
            rem = ""
            break
        if len(lines) == max_lines - 1:
            lines.append(rem[: max_chars - 1].rstrip() + "…")
            rem = ""
            break
        # Prefer breaking right after nearby punctuation/separators
        window = rem[max(4, max_chars - 5) : max_chars + 2]
        split_at = max_chars
        for sep in ("·", "、", "，", "：", "/", " ", "|", "—"):
            pos = window.rfind(sep)
            if pos != -1:
                cand = max(4, max_chars - 5) + pos + 1
                if 4 <= cand <= max_chars + 1:
                    split_at = cand
                    break
        lines.append(rem[:split_at].strip())
        rem = rem[split_at:].strip()
    return [ln for ln in lines if ln]


def render_flow_diagram(spec: Dict[str, Any]) -> str:
    steps = spec.get("steps") or spec.get("phases") or spec.get("items") or []
    if not steps:
        return '<div class="card-body">暂无流程节点</div>'

    cards = []
    n = len(steps)
    projected = spec.get("_projection")
    roomy = spec.get("_standalone") and 2 <= n <= 5 and all(
        units(step.get("desc") or step.get("body") or "") <= 40 for step in steps)
    size = ("guided" if spec.get("_guided") else "roomy") if roomy else "regular"
    for idx, st in enumerate(steps):
        phase = _esc(st.get("phase") or f"STEP {idx + 1:02d}")
        title = _esc(st.get("title") or st.get("label") or "")
        duration = _esc(st.get("duration") or st.get("time") or "")
        raw = st.get("desc") or st.get("body") or ""
        width = {3: 21, 4: 15, 5: 12}.get(n, max(8, 60 // n))
        desc = clauses(raw, width, st.get("wrap", spec.get("wrap"))) if projected else _esc(raw)
        icon = phase_icon(st, idx, spec.get("icons"))
        state = "current" if st.get("current") else "forecast" if st.get("forecast") else ""
        if state:
            state = f' data-phase="{state}"'
        deliverable = _esc(st.get("deliverable") or st.get("output") or "")
        is_hl = bool(st.get("highlight")) or idx == 0
        border_top = "var(--accent)" if is_hl else "var(--secondary)"

        dur_html = (
            f'<span class="badge badge-neutral" style="font-size:12.5px;padding:1px 6px;">{duration}</span>'
            if duration
            else ""
        )
        deliv_html = (
            f'<div style="margin-top:10px;padding-top:7px;border-top:1px dashed var(--border);font-size:12.5px;color:var(--accent-ink);font-weight:600;">'
            f"交付物：{deliverable}</div>"
            if deliverable
            else ""
        )
        arrow_html = (
            '<div style="display:flex;align-items:center;justify-content:center;color:var(--accent);flex-shrink:0;">'
            '<svg width="20" height="18" viewBox="0 0 20 18" fill="none">'
            '<path d="M2 9H16" stroke="currentColor" stroke-width="1.6" stroke-dasharray="3,2" class="anim-flow-edge"/>'
            '<path d="M12 5L16.5 9L12 13" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            "</svg></div>"
            if idx < n - 1
            else ""
        )

        cards.append(
            f'<div class="spot-item"{state} data-spotlight="1" style="flex:1;min-width:152px;background:var(--surface);border:1px solid var(--border);border-top:3px solid {border_top};border-radius:5px;padding:12px 13px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;">'
            f"<div>"
            f'<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:6px;">'
            f'<span style="font-size:12.5px;font-weight:700;letter-spacing:0.06em;color:var(--accent-ink);font-family:var(--font-mono);">{phase}</span>'
            f"{dur_html}</div>"
            f'{icon}<div class="phase-title" style="font-size:14px;font-weight:700;color:var(--ink);margin-bottom:5px;line-height:1.35;">{title}</div>'
            + (f'<div class="phase-copy" style="font-size:13.5px;color:var(--ink-soft);line-height:1.5;">{desc}</div>' if desc else "")
            + f"</div>{deliv_html}</div>"
            + arrow_html
        )

    return f'<div class="phase-list" data-size="{size}" data-count="{n}" style="display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;">{"".join(cards)}</div>'


def render_before_after_diagram(spec: Dict[str, Any]) -> str:
    rows = spec.get("rows") or spec.get("comparisons")
    badge = _esc(spec.get("badge") or spec.get("gain") or "价值跃迁")

    if rows and isinstance(rows, list):
        hdrs = spec.get("headers") or ["对比维度", "改造前（现状痛点）", "提升幅度", "改造后（落地收益）"]
        while len(hdrs) < 4:
            hdrs.append("")
        grid_tpl = "132px 1.55fr 142px 1.65fr"
        row_els = []
        for r in rows:
            dim = _esc(r.get("dimension") or r.get("label") or "")
            bef = _esc(r.get("before") or "")
            aft = _esc(r.get("after") or "")
            gain = _esc(r.get("gain") or r.get("delta") or "")
            gain_pill = f'<span class="badge badge-accent">{gain}</span>' if gain else "→"
            row_els.append(
                f'<div class="spot-item" data-spotlight="1" style="display:grid;grid-template-columns:{grid_tpl};align-items:center;gap:10px;padding:9px 14px;border-bottom:1px solid var(--border);font-size:14px;cursor:pointer;">'
                f'<div style="font-weight:700;color:var(--ink);">{dim}</div>'
                f'<div style="color:var(--muted);background:var(--surface-alt);padding:6px 10px;border-radius:4px;line-height:1.45;">{bef}</div>'
                f'<div style="text-align:center;">{gain_pill}</div>'
                f'<div style="color:var(--ink);font-weight:600;background:var(--accent-soft);border-left:2.5px solid var(--accent);padding:6px 10px;border-radius:4px;line-height:1.45;">{aft}</div>'
                f"</div>"
            )
        header = (
            f'<div style="display:grid;grid-template-columns:{grid_tpl};gap:10px;padding:8px 14px;background:var(--surface-alt);border-bottom:1.5px solid var(--border-strong);font-size:13px;font-weight:700;color:var(--ink);">'
            f"<div>{_esc(hdrs[0])}</div><div>{_esc(hdrs[1])}</div><div style='text-align:center;'>{_esc(hdrs[2])}</div><div style='color:var(--accent-ink);'>{_esc(hdrs[3])}</div></div>"
        )
        return f'<div style="border:1px solid var(--border);border-radius:5px;overflow:hidden;">{header}{"".join(row_els)}</div>'

    before = spec.get("before") or {}
    after = spec.get("after") or {}

    def _side_panel(side: Dict[str, Any], is_after: bool) -> str:
        stitle = _esc(side.get("title") or ("方案落地后（目标收益）" if is_after else "传统模式（现状痛点）"))
        top_color = "var(--accent)" if is_after else "var(--danger)"
        bg = "var(--surface)" if is_after else "var(--surface-alt)"
        tag_cls = "badge-accent" if is_after else "badge-danger"
        tag_txt = "AFTER · 落地收益" if is_after else "BEFORE · 现状卡点"

        metrics = side.get("metrics") or []
        m_html = ""
        if metrics:
            m_cols = "".join(
                f'<div style="flex:1;min-width:90px;padding:8px 10px;background:{"var(--accent-soft)" if is_after else "var(--surface)"};border-radius:4px;">'
                f'<div style="font-size:12.5px;color:var(--muted);">{_esc(m.get("label", ""))}</div>'
                f'<div class="kpi-value" style="font-size:18px;font-weight:700;font-family:var(--font-num);color:{"var(--accent-ink)" if is_after else "var(--ink)"};">{_esc(m.get("value", ""))}</div>'
                f"</div>"
                for m in metrics
            )
            m_html = f'<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px;">{m_cols}</div>'

        pts = side.get("points") or side.get("bullets") or []
        bullet_color = "var(--accent)" if is_after else "var(--danger)"
        pts_html = "".join(
            f'<li style="position:relative;padding-left:14px;font-size:14px;color:var(--ink-soft);line-height:1.55;">'
            f'<span style="position:absolute;left:0;top:8px;width:5px;height:5px;border-radius:1px;background:{bullet_color};"></span>'
            f"{_esc(p)}</li>"
            for p in pts
        )
        return (
            f'<div class="spot-item" data-spotlight="1" style="flex:1;min-width:240px;background:{bg};border:1px solid var(--border);border-top:3px solid {top_color};border-radius:5px;padding:14px 16px;cursor:pointer;">'
            f'<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">'
            f'<span style="font-size:14px;font-weight:700;color:var(--ink);">{stitle}</span>'
            f'<span class="badge {tag_cls}">{tag_txt}</span></div>'
            f"{m_html}"
            f'<ul style="list-style:none;display:flex;flex-direction:column;gap:6px;">{pts_html}</ul>'
            f"</div>"
        )

    center_bridge = (
        '<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;padding:4px 2px;flex-shrink:0;">'
        f'<span class="badge badge-accent" style="padding:4px 10px;font-size:13px;">{badge}</span>'
        '<svg width="32" height="16" viewBox="0 0 32 16" fill="none" style="color:var(--accent);">'
        '<path d="M2 8H28" stroke="currentColor" stroke-width="2" stroke-dasharray="4,2" class="anim-flow-edge"/>'
        '<path d="M22 2L28.5 8L22 14" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg></div>"
    )

    return (
        '<div style="display:flex;flex-wrap:wrap;align-items:stretch;gap:10px;">'
        + _side_panel(before, False)
        + center_bridge
        + _side_panel(after, True)
        + "</div>"
    )


def render_swimlane_diagram(spec: Dict[str, Any]) -> str:
    """Human-AI Handoff / Cross-Role Swimlane Diagram: shows exact responsibility boundaries."""
    lanes = spec.get("lanes") or []
    stages = spec.get("stages") or []

    # Also support step-oriented input: steps: [{lane: "AI 数字员工", stage: "初审", title: "...", gate: true}]
    if not lanes and spec.get("steps"):
        seen_lanes: List[str] = []
        seen_stages: List[str] = []
        cell_map: Dict[tuple, List[Dict[str, Any]]] = {}
        for st in spec["steps"]:
            ln = st.get("lane") or st.get("role") or "执行角色"
            sg = st.get("stage") or st.get("phase") or f"环节 {len(seen_stages) + 1}"
            if ln not in seen_lanes:
                seen_lanes.append(ln)
            if sg not in seen_stages:
                seen_stages.append(sg)
            cell_map.setdefault((ln, sg), []).append(st)
        stages = seen_stages
        lanes = [
            {
                "role": ln,
                "cells": [cell_map.get((ln, sg), []) for sg in stages],
            }
            for ln in seen_lanes
        ]

    if not lanes:
        return '<div class="card-body">暂无泳道数据</div>'

    col_count = max(len(stages), max((len(l.get("cells") or l.get("items") or []) for l in lanes), default=1))
    if not stages:
        stages = [f"阶段 {i + 1:02d}" for i in range(col_count)]

    grid_tpl = f"132px repeat({col_count}, minmax(120px, 1fr))"
    head_cells = ['<div style="font-size:12.5px;font-weight:700;color:var(--muted);">协同角色 \\ 流程环节</div>']
    for idx, sg in enumerate(stages):
        clean_sg = str(sg).strip()
        if clean_sg[:2].isdigit():
            head_cells.append(f'<div style="font-size:13px;font-weight:700;color:var(--ink);">{_esc(clean_sg)}</div>')
        else:
            head_cells.append(
                f'<div style="font-size:13px;font-weight:700;color:var(--ink);display:flex;align-items:center;gap:5px;">'
                f'<span style="font-family:var(--font-mono);color:var(--accent-ink);">{idx + 1:02d}</span>{_esc(clean_sg)}</div>'
            )

    rows_html = [
        f'<div style="display:grid;grid-template-columns:{grid_tpl};gap:8px;padding:8px 10px;background:var(--surface-alt);border-bottom:1.5px solid var(--border-strong);">{"".join(head_cells)}</div>'
    ]

    for l_idx, lane in enumerate(lanes):
        role = _esc(lane.get("role") or lane.get("name") or f"角色 {l_idx + 1}")
        sub = _esc(lane.get("sub") or "")
        is_ai = bool(lane.get("is_ai")) or ("AI" in role.upper() or "数字员工" in role or "智能" in role)
        role_bg = "var(--accent-soft)" if is_ai else "var(--surface-alt)"
        role_border = "var(--accent)" if is_ai else "var(--border-strong)"
        cells = lane.get("cells") or lane.get("items") or []

        row_cells = [
            f'<div style="background:{role_bg};border-left:3px solid {role_border};border-radius:4px;padding:8px 10px;display:flex;flex-direction:column;justify-content:center;">'
            f'<div style="font-size:13.5px;font-weight:700;color:var(--ink);">{role}</div>'
            + (f'<div style="font-size:11.5px;color:var(--muted);margin-top:2px;">{sub}</div>' if sub else "")
            + "</div>"
        ]

        for c_idx in range(col_count):
            raw_cell = cells[c_idx] if c_idx < len(cells) else None
            if not raw_cell:
                row_cells.append(
                    '<div style="border:1px dashed var(--border);border-radius:4px;background:rgba(128,128,128,0.02);min-height:54px;"></div>'
                )
                continue
            entries = raw_cell if isinstance(raw_cell, list) else [raw_cell]
            cards = []
            for ent in entries:
                if isinstance(ent, str):
                    ent = {"title": ent}
                etitle = _esc(ent.get("title") or ent.get("action") or "")
                edesc = _esc(ent.get("desc") or "")
                is_gate = bool(ent.get("gate") or ent.get("checkpoint"))
                b_col = "var(--warn)" if is_gate else ("var(--accent)" if is_ai else "var(--secondary)")
                gate_badge = (
                    '<span class="badge badge-warn" style="font-size:11.5px;padding:0 5px;margin-left:4px;">人工拍板</span>'
                    if is_gate
                    else ""
                )
                cards.append(
                    f'<div class="spot-item" data-spotlight="1" style="background:var(--surface);border:1px solid var(--border);border-top:2.5px solid {b_col};border-radius:4px;padding:7px 9px;height:100%;cursor:pointer;">'
                    f'<div style="font-size:13.5px;font-weight:700;color:var(--ink);line-height:1.35;">{etitle}{gate_badge}</div>'
                    + (f'<div style="font-size:12.5px;color:var(--ink-soft);margin-top:3px;line-height:1.4;">{edesc}</div>' if edesc else "")
                    + "</div>"
                )
            row_cells.append(f'<div style="display:flex;flex-direction:column;gap:6px;">{"".join(cards)}</div>')

        rows_html.append(
            f'<div style="display:grid;grid-template-columns:{grid_tpl};gap:8px;padding:8px 10px;border-bottom:1px solid var(--border);align-items:stretch;">{"".join(row_cells)}</div>'
        )

    return f'<div style="border:1px solid var(--border);border-radius:5px;overflow-x:auto;">{"".join(rows_html)}</div>'


def render_architecture_diagram(spec: Dict[str, Any]) -> str:
    layers = spec.get("layers") or []
    if not layers:
        return '<div class="card-body">暂无架构分层</div>'

    guardrail = spec.get("guardrail")
    layer_rows = []
    for idx, ly in enumerate(layers):
        lname = _esc(ly.get("name") or f"层级 {idx + 1}")
        lsub = _esc(ly.get("sub") or ly.get("desc") or "")
        is_hl = bool(ly.get("highlight")) or idx == 0
        left_bg = "var(--hero-bg)" if is_hl else "var(--surface-alt)"
        left_ink = "var(--hero-ink)" if is_hl else "var(--ink)"
        left_sub = "var(--hero-muted)" if is_hl else "var(--muted)"

        raw_items = ly.get("items") or ly.get("modules") or []
        chips = []
        for it in raw_items:
            if isinstance(it, dict):
                it_title = _esc(it.get("name") or it.get("title") or "")
                it_desc = _esc(it.get("desc") or "")
                chips.append(
                    f'<div style="flex:1;min-width:130px;background:var(--surface);border:1px solid {"var(--accent)" if is_hl else "var(--border)"};border-radius:4px;padding:8px 10px;">'
                    f'<div style="font-size:13.5px;font-weight:700;color:var(--ink);">{it_title}</div>'
                    + (f'<div style="font-size:12.5px;color:var(--muted);margin-top:2px;">{it_desc}</div>' if it_desc else "")
                    + "</div>"
                )
            else:
                chips.append(
                    f'<div style="flex:1;min-width:120px;background:var(--surface);border:1px solid {"var(--accent)" if is_hl else "var(--border)"};border-radius:4px;padding:8px 10px;text-align:center;font-size:13.5px;font-weight:600;color:var(--ink);">'
                    f"{_esc(it)}</div>"
                )

        layer_rows.append(
            f'<div class="spot-item" data-spotlight="1" style="display:flex;align-items:stretch;gap:10px;cursor:pointer;">'
            f'<div style="width:148px;flex-shrink:0;background:{left_bg};color:{left_ink};border-radius:4px;padding:10px 12px;display:flex;flex-direction:column;justify-content:center;">'
            f'<div style="font-size:14px;font-weight:700;">{lname}</div>'
            + (f'<div style="font-size:12.5px;color:{left_sub};margin-top:2px;">{lsub}</div>' if lsub else "")
            + f"</div>"
            f'<div style="flex:1;display:flex;flex-wrap:wrap;gap:8px;background:var(--surface-alt);border:1px solid var(--border);border-radius:4px;padding:8px;">'
            f'{"".join(chips)}</div></div>'
        )

    stack_html = f'<div style="flex:1;display:flex;flex-direction:column;gap:8px;">{"".join(layer_rows)}</div>'
    if not guardrail:
        return stack_html

    pillar_html = (
        f'<div class="spot-item" data-spotlight="1" style="width:44px;flex-shrink:0;background:var(--accent-soft);border:1px solid var(--accent);border-radius:4px;padding:10px 6px;display:flex;align-items:center;justify-content:center;writing-mode:vertical-rl;text-orientation:mixed;font-size:13px;font-weight:700;letter-spacing:0.12em;color:var(--accent-ink);cursor:pointer;">'
        f"{_esc(guardrail)}</div>"
    )
    return f'<div style="display:flex;align-items:stretch;gap:10px;">{stack_html}{pillar_html}</div>'


def render_flywheel_diagram(spec: Dict[str, Any], palette: List[str]) -> str:
    """Closed-loop compounding flywheel (3-6 nodes around a central core value hub in pure SVG)."""
    nodes = spec.get("nodes") or spec.get("steps") or spec.get("items") or []
    if not nodes:
        return '<div class="card-body">暂无飞轮节点</div>'

    center_title = _esc(spec.get("center_title") or spec.get("core") or "复利飞轮")
    raw_center_sub = str(spec.get("center_sub") or "越用越准 · 边际成本递减")
    sub_lines = _wrap_svg_lines(raw_center_sub, max_chars=11, max_lines=2)

    w, h = 700, 304
    cx, cy = w / 2, h / 2
    rx, ry = 190, 102
    n = len(nodes)

    title_y = cy - (10 if len(sub_lines) >= 2 else 4)
    sub_tspans = "".join(
        f'<tspan x="{cx}" dy="{14 if i == 0 else 13}">{_esc(ln)}</tspan>'
        for i, ln in enumerate(sub_lines)
    )

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        # Outer ambient ring around central core
        f'<circle cx="{cx}" cy="{cy}" r="66" fill="none" stroke="var(--accent)" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="3,3"/>',
        # Orbit dashed ellipse with flowing dash animation
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="var(--accent)" stroke-opacity="0.48" stroke-width="2" stroke-dasharray="6,4" class="anim-flow-edge"/>',
        # Inner core hub
        f'<circle cx="{cx}" cy="{cy}" r="58" fill="var(--hero-bg)" stroke="var(--accent)" stroke-width="2"/>',
        f'<text x="{cx}" y="{title_y}" text-anchor="middle" font-size="13" font-weight="700" fill="var(--hero-ink)">{center_title}</text>',
        f'<text x="{cx}" y="{title_y}" text-anchor="middle" font-size="10.5" fill="var(--hero-muted)">{sub_tspans}</text>',
    ]

    box_w, box_h = 180, 62
    for idx, nd in enumerate(nodes):
        angle = -math.pi / 2 + (2 * math.pi * idx / n)
        nx = cx + rx * math.cos(angle)
        ny = cy + ry * math.sin(angle)
        bx = nx - box_w / 2
        by = ny - box_h / 2

        title = _esc(nd.get("title") or nd.get("label") or f"环节 {idx + 1}")
        raw_desc = str(nd.get("desc") or nd.get("sub") or "")
        desc_lines = _wrap_svg_lines(raw_desc, max_chars=15, max_lines=2)
        is_hl = bool(nd.get("highlight")) or idx == 0
        stroke = "var(--accent)" if is_hl else "var(--border-strong)"

        # Direction arrow on orbit halfway to next node
        mid_ang = angle + math.pi / n
        ax = cx + rx * math.cos(mid_ang)
        ay = cy + ry * math.sin(mid_ang)
        tan_deg = math.degrees(math.atan2(ry * math.cos(mid_ang), -rx * math.sin(mid_ang)))
        parts.append(
            f'<g transform="translate({ax:.1f},{ay:.1f}) rotate({tan_deg:.1f})">'
            f'<polygon points="-5,-4 6,0 -5,4" fill="var(--accent)"/></g>'
        )

        parts.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{box_w}" height="{box_h}" rx="6" '
            f'fill="var(--surface)" stroke="{stroke}" stroke-width="{"1.8" if is_hl else "1.2"}"/>'
        )
        t_y = ny - (10 if len(desc_lines) >= 2 else (4 if desc_lines else -4))
        parts.append(
            f'<text x="{nx:.1f}" y="{t_y:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--ink)">'
            f'<tspan fill="var(--accent-ink)" font-family="var(--font-mono)">0{idx + 1} </tspan>{title}</text>'
        )
        if desc_lines:
            d_tspans = "".join(
                f'<tspan x="{nx:.1f}" dy="{15 if i == 0 else 13}">{_esc(ln)}</tspan>'
                for i, ln in enumerate(desc_lines)
            )
            parts.append(
                f'<text x="{nx:.1f}" y="{t_y:.1f}" text-anchor="middle" font-size="10.5" fill="var(--muted)">{d_tspans}</text>'
            )

    parts.append("</svg>")
    return "".join(parts)


def render_quadrant_chart(spec: Dict[str, Any]) -> str:
    points = spec.get("points") or spec.get("items") or []
    x_label = _esc(spec.get("x_label") or "落地可行性 / 数据就绪度 →")
    y_label = _esc(spec.get("y_label") or "业务价值 / 利润贡献 ↑")
    q_names = spec.get("quadrants") or [
        "战略储备区（高价值 · 高复杂度）",
        "速赢首选区（高价值 · 易落地）",
        "暂缓评估区（低价值 · 高复杂度）",
        "顺手优化区（低价值 · 易落地）",
    ]
    while len(q_names) < 4:
        q_names.append("")

    w, h = 640, 290
    pad_l, pad_r, pad_t, pad_b = 42, 20, 16, 34
    cw = w - pad_l - pad_r
    ch = h - pad_t - pad_b
    mx = pad_l + cw / 2
    my = pad_t + ch / 2

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{cw}" height="{ch}" rx="4" fill="var(--surface)" stroke="var(--border-strong)" stroke-width="1"/>',
        f'<rect x="{mx:.1f}" y="{pad_t}" width="{cw / 2:.1f}" height="{ch / 2:.1f}" fill="var(--accent)" fill-opacity="0.08"/>',
        f'<line x1="{mx:.1f}" y1="{pad_t}" x2="{mx:.1f}" y2="{pad_t + ch}" stroke="var(--border-strong)" stroke-dasharray="4,3" stroke-width="1.2"/>',
        f'<line x1="{pad_l}" y1="{my:.1f}" x2="{pad_l + cw}" y2="{my:.1f}" stroke="var(--border-strong)" stroke-dasharray="4,3" stroke-width="1.2"/>',
        f'<text x="{pad_l + 10}" y="{pad_t + 18}" font-size="11" font-weight="600" fill="var(--muted)">{_esc(q_names[0])}</text>',
        f'<text x="{pad_l + cw - 10}" y="{pad_t + 18}" text-anchor="end" font-size="11" font-weight="700" fill="var(--accent-ink)">{_esc(q_names[1])}</text>',
        f'<text x="{pad_l + 10}" y="{pad_t + ch - 10}" font-size="11" fill="var(--muted)">{_esc(q_names[2])}</text>',
        f'<text x="{pad_l + cw - 10}" y="{pad_t + ch - 10}" text-anchor="end" font-size="11" fill="var(--muted)">{_esc(q_names[3])}</text>',
        f'<text x="{pad_l + cw / 2:.1f}" y="{h - 8}" text-anchor="middle" font-size="11.5" font-weight="600" fill="var(--ink-soft)">{x_label}</text>',
        f'<text x="15" y="{pad_t + ch / 2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="var(--ink-soft)" transform="rotate(-90 15 {pad_t + ch / 2:.1f})">{y_label}</text>',
    ]

    for pt in points:
        xv = max(5.0, min(95.0, float(pt.get("x", 50))))
        yv = max(8.0, min(92.0, float(pt.get("y", 50))))
        px = pad_l + (xv / 100.0) * cw
        py = pad_t + ch - (yv / 100.0) * ch
        is_hl = bool(pt.get("highlight")) or (xv >= 50 and yv >= 50)
        dot_color = "var(--accent)" if is_hl else "var(--secondary)"
        label = _esc(pt.get("label") or "")
        note = _esc(pt.get("note") or "")
        full_lbl = f"{label} ({note})" if note else label

        anchor = "end" if xv > 72 else ("start" if xv < 28 else "middle")
        dx = -11 if anchor == "end" else (11 if anchor == "start" else 0)
        dy = -12 if anchor == "middle" else 4

        if is_hl:
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="11" fill="{dot_color}" fill-opacity="0.22" class="anim-pulse"/>'
            )
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{dot_color}" stroke="var(--surface)" stroke-width="1.8"/>'
        )
        parts.append(
            f'<text x="{px + dx:.1f}" y="{py + dy:.1f}" text-anchor="{anchor}" '
            f'font-size="11.5" font-weight="{"700" if is_hl else "500"}" fill="var(--ink)">{full_lbl}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_gantt_chart(spec: Dict[str, Any]) -> str:
    """Consulting Project Schedule & Milestone Gantt Chart in pure inline SVG."""
    tasks = spec.get("tasks") or spec.get("items") or []
    if not tasks:
        return '<div class="card-body">暂无排期数据</div>'

    periods = spec.get("periods") or []
    max_end = max((float(t.get("end", idx + 1)) for idx, t in enumerate(tasks)), default=6.0)
    total_cols = max(len(periods), int(math.ceil(max_end)), 4)
    if not periods:
        unit_prefix = spec.get("period_prefix") or "W"
        periods = [f"{unit_prefix}{i + 1}" for i in range(total_cols)]

    max_lbl = max((len(str(t.get("label") or t.get("task") or "")) for t in tasks), default=8)
    label_w = max(170, min(245, max_lbl * 13 + 26))
    has_end_ms = any(t.get("milestone") and float(t.get("end", 0)) >= total_cols - 0.3 for t in tasks)
    pad_r = 92 if has_end_ms else 24
    w = 940
    head_h = 32
    row_h = 38
    grid_w = w - label_w - pad_r
    col_w = grid_w / total_cols
    h = head_h + len(tasks) * row_h + 10

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        f'<rect x="{label_w}" y="0" width="{grid_w}" height="{head_h}" rx="3" fill="var(--surface-alt)"/>',
    ]

    for c_idx, p_lbl in enumerate(periods):
        cx = label_w + c_idx * col_w
        parts.append(
            f'<line x1="{cx:.1f}" y1="{head_h}" x2="{cx:.1f}" y2="{h - 6}" stroke="var(--border)" stroke-dasharray="2,3" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{cx + col_w / 2:.1f}" y="19" text-anchor="middle" font-size="11" font-weight="700" font-family="var(--font-num)" fill="var(--ink-soft)">{_esc(p_lbl)}</text>'
        )

    for idx, t in enumerate(tasks):
        y = head_h + idx * row_h
        lbl = _esc(t.get("label") or t.get("task") or "")
        owner = _esc(t.get("owner") or "")
        start = max(1.0, float(t.get("start", 1))) - 1.0
        end = max(start + 0.4, float(t.get("end", start + 1)))
        bx = label_w + (start / total_cols) * grid_w
        bw = max(((end - start) / total_cols) * grid_w, 12.0)

        is_hl = bool(t.get("highlight") or t.get("critical"))
        tone = (t.get("tone") or "").lower()
        fill = "var(--warn)" if tone == "warn" else ("var(--accent)" if is_hl else "var(--secondary)")

        parts.append(
            f'<line x1="0" y1="{y + row_h}" x2="{w - pad_r}" y2="{y + row_h}" stroke="var(--border)" stroke-width="0.7"/>'
        )
        parts.append(
            f'<text x="{label_w - 12}" y="{y + 22}" text-anchor="end" font-size="12" font-weight="{"700" if is_hl else "500"}" fill="var(--ink)">{lbl}</text>'
        )
        parts.append(
            f'<rect x="{bx:.1f}" y="{y + 9}" width="{bw:.1f}" height="17" rx="3" fill="{fill}" fill-opacity="{"0.95" if is_hl else "0.78"}" class="anim-bar-x"/>'
        )
        if owner:
            parts.append(
                f'<text x="{bx + 7:.1f}" y="{y + 21}" font-size="10.5" font-weight="600" fill="#FFFFFF">{owner}</text>'
            )

        milestone = t.get("milestone")
        if milestone:
            mx = bx + bw
            my = y + 17.5
            parts.append(
                f'<polygon points="{mx:.1f},{my - 6:.1f} {mx + 6:.1f},{my:.1f} {mx:.1f},{my + 6:.1f} {mx - 6:.1f},{my:.1f}" fill="var(--warn)" stroke="var(--surface)" stroke-width="1.2"/>'
            )
            parts.append(
                f'<text x="{mx + 9:.1f}" y="{y + 21}" text-anchor="start" font-size="10.5" font-weight="700" fill="var(--warn)">{_esc(milestone)}</text>'
            )

    parts.append("</svg>")
    return "".join(parts)


def render_timeline_diagram(spec: Dict[str, Any]) -> str:
    """Clean horizontal/vertical milestone evolution timeline with dates, titles, badges & value outcomes."""
    events = spec.get("events") or spec.get("milestones") or spec.get("items") or []
    if not events:
        return '<div class="card-body">暂无时间轴节点</div>'

    nodes = []
    for idx, ev in enumerate(events):
        time_lbl = _esc(ev.get("time") or ev.get("date") or f"阶段 {idx + 1}")
        title = _esc(ev.get("title") or ev.get("label") or "")
        desc = _esc(ev.get("desc") or ev.get("body") or "")
        status = _esc(ev.get("status") or ev.get("badge") or "")
        is_hl = bool(ev.get("highlight"))
        dot_bg = "var(--accent)" if is_hl else "var(--secondary)"

        badge_html = f'<span class="badge {"badge-accent" if is_hl else "badge-neutral"}">{status}</span>' if status else ""
        nodes.append(
            f'<div class="spot-item" data-spotlight="1" style="position:relative;padding-left:24px;padding-bottom:{0 if idx == len(events) - 1 else 14}px;cursor:pointer;">'
            + (
                '<span style="position:absolute;left:6px;top:14px;bottom:0;width:1.5px;background:var(--border-strong);"></span>'
                if idx < len(events) - 1
                else ""
            )
            + f'<span style="position:absolute;left:1px;top:4px;width:12px;height:12px;border-radius:50%;background:{dot_bg};border:2.5px solid var(--surface);box-shadow:0 0 0 1.5px {dot_bg};"></span>'
            f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:3px;">'
            f'<span style="font-size:13px;font-weight:700;font-family:var(--font-mono);color:var(--accent-ink);">{time_lbl}</span>'
            f'<span style="font-size:14px;font-weight:700;color:var(--ink);">{title}</span>'
            f"{badge_html}</div>"
            + (f'<div style="font-size:14px;color:var(--ink-soft);line-height:1.55;">{desc}</div>' if desc else "")
            + "</div>"
        )

    return f'<div style="padding:4px 2px;">{"".join(nodes)}</div>'


def render_checklist_diagram(spec: Dict[str, Any]) -> str:
    """Interactive Live Self-Assessment Checklist (supports mouse click & keys 1..9 / 0 reset)."""
    import json as _json

    items = spec.get("items") or []
    if not items:
        return '<div class="card-body">暂无自测项</div>'

    tiers = spec.get("tiers") or [
        {
            "max": 1,
            "tone": "warn",
            "title": "工具散点 / 观望准备期",
            "desc": "场景边界、规则底座与验收账本尚未对齐，此时切忌直接改组织架构或铺大摊子。",
            "next": "先挑 1 个数据集中、责任清晰的小场景，用 4 周跑通“AI 初判 + 人签发”。",
        },
        {
            "max": 3,
            "tone": "accent",
            "title": "局部试跑 / 机制待补齐",
            "desc": "已有局部团队跑在前面，但权限红绿灯、权威规则库或激励账本尚未制度化。",
            "next": "把局部跑顺的经验写成《任务契约》与权限清单，尽快对齐人机分利机制。",
        },
        {
            "max": 99,
            "tone": "success",
            "title": "具备“人机协同”规模化基础",
            "desc": "场景、事实源、权责与激励已打通，“人类骨干 + 数字员工”成为标准作战单元。",
            "next": "将专家批注持续回流为企业规则资产，有序复制到更多核心业务环节。",
        },
    ]

    total = len(items)
    rows = []
    for idx, it in enumerate(items):
        t = _esc(it.get("title") or f"自测项 {idx + 1}")
        d = _esc(it.get("desc") or it.get("body") or "")
        checked = " is-checked" if it.get("checked") else ""
        rows.append(
            f'<div class="exec-chk-row{checked}" onclick="execToggleCheck(this)" data-idx="{idx}">'
            f'<span class="exec-chk-box" aria-hidden="true"></span>'
            f'<div style="flex:1;font-size:14.5px;line-height:1.5;color:var(--ink-soft);">'
            f'<strong style="color:var(--ink);">{t}</strong>'
            + (f"：{d}" if d else "")
            + "</div>"
            f'<span class="exec-keycap">{idx + 1}</span></div>'
        )

    init_tier = tiers[0]
    tiers_attr = html.escape(_json.dumps(tiers, ensure_ascii=False), quote=True)

    return (
        f'<div class="exec-checklist" data-tiers="{tiers_attr}" data-total="{total}" '
        f'style="display:grid;grid-template-columns:1.22fr 0.88fr;gap:20px;align-items:stretch;">'
        f'<div style="border-top:1px solid var(--border);">{"".join(rows)}</div>'
        f'<div style="background:var(--surface-alt);border:1px solid var(--border);border-top:3px solid var(--accent);border-radius:5px;padding:18px 20px;display:flex;flex-direction:column;justify-content:space-between;">'
        f"<div>"
        f'<div style="font-size:12.5px;font-weight:700;color:var(--muted);letter-spacing:0.05em;">现场就绪度评分（点击左侧或按数字键 1-{total}，0 键重置）</div>'
        f'<div class="exec-chk-score" style="font-family:var(--font-num);font-size:44px;font-weight:700;color:var(--warn);line-height:1.1;margin:8px 0 10px;">0 / {total}</div>'
        f'<div class="exec-chk-title" style="font-size:17px;font-weight:700;color:var(--ink);margin-bottom:6px;">{_esc(init_tier.get("title", ""))}</div>'
        f'<div class="exec-chk-desc" style="font-size:14px;line-height:1.58;color:var(--ink-soft);">{_esc(init_tier.get("desc", ""))}</div>'
        f"</div>"
        f'<div style="margin-top:12px;padding-top:10px;border-top:1px solid var(--border);font-size:13.5px;line-height:1.5;">'
        f'<strong style="color:var(--accent-ink);">建议下一步：</strong>'
        f'<span class="exec-chk-next" style="color:var(--ink);">{_esc(init_tier.get("next", ""))}</span></div>'
        f"</div></div>"
    )


def render_review_slip_diagram(spec: Dict[str, Any]) -> str:
    """Realistic Human-in-the-Loop Exception Review Slip UI Mockup (PASS / REJECT / ESCALATE + Rule Backprop)."""
    header = _esc(spec.get("header") or "变更审阅单")
    batch_stat = _esc(spec.get("batch_stat"))
    counts = spec.get("counts") or []
    item_title = _esc(spec.get("item_title") or "审阅事项")
    risk_tag = _esc(spec.get("risk_tag"))
    old_lbl = _esc(spec.get("before_label") or "原系统核算值")
    old_val = _esc(spec.get("before_value", "—"))
    new_lbl = _esc(spec.get("after_label") or "建议值")
    new_val = _esc(spec.get("after_value", "—"))
    evidence = _esc(spec.get("evidence"))
    rule_back = _esc(spec.get("rule_backprop"))

    strip_cols = []
    for idx, c in enumerate(counts):
        is_hl = (c.get("tone") == "accent") or idx == len(counts) - 1
        bg = "var(--accent-soft)" if is_hl else "var(--surface-alt)"
        col = "var(--accent-ink)" if is_hl else "var(--ink-soft)"
        br = "border-right:1px solid var(--border);" if idx < len(counts) - 1 else ""
        strip_cols.append(
            f'<div style="padding:7px 8px;background:{bg};color:{col};font-weight:700;font-size:13px;text-align:center;{br}">'
            f'{_esc(c.get("label", ""))}：{_esc(c.get("value", ""))}</div>'
        )

    return (
        f'<div style="border:1.5px solid var(--secondary);border-radius:5px;overflow:hidden;background:var(--surface);">'
        f'<div style="background:var(--hero-bg);color:var(--hero-ink);padding:9px 14px;display:flex;justify-content:space-between;align-items:center;font-size:13.5px;">'
        f"<strong>{header}</strong>"
        f'<span style="color:var(--accent);font-family:var(--font-mono);font-weight:600;">{batch_stat}</span></div>'
        f'<div style="display:grid;grid-template-columns:repeat({max(1, len(counts))},1fr);border-bottom:1px solid var(--border);">{"".join(strip_cols)}</div>'
        f'<div style="padding:12px 14px;display:flex;flex-direction:column;gap:8px;font-size:13.5px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">'
        f'<strong style="color:var(--ink);font-size:14px;">{item_title}</strong>'
        f'<span class="badge badge-warn">{risk_tag}</span></div>'
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;background:var(--surface-alt);padding:8px 12px;border-radius:4px;border:1px solid var(--border);">'
        f'<div><div style="font-size:12.5px;color:var(--muted);">{old_lbl}</div>'
        f'<div style="font-size:15px;font-weight:700;font-family:var(--font-num);color:var(--ink-soft);">{old_val}</div></div>'
        f'<div style="border-left:1px solid var(--border-strong);padding-left:12px;">'
        f'<div style="font-size:12.5px;color:var(--accent-ink);">{new_lbl}</div>'
        f'<div style="font-size:15px;font-weight:700;font-family:var(--font-num);color:var(--accent-ink);">{new_val}</div></div></div>'
        + (f'<div style="color:var(--ink-soft);line-height:1.5;"><strong>依据出处：</strong>{evidence}</div>' if evidence else "")
        + f'<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding-top:7px;border-top:1px dashed var(--border-strong);">'
        f'<span style="font-size:13px;font-weight:600;color:var(--accent-ink);">↳ {rule_back}</span>'
        f'<span style="display:inline-flex;gap:6px;flex-shrink:0;">'
        f'<span style="background:var(--hero-bg);color:var(--hero-ink);padding:3px 9px;border-radius:3px;font-size:12.5px;font-weight:700;">签发通过</span>'
        f'<span style="border:1px solid var(--border-strong);color:var(--ink-soft);padding:3px 9px;border-radius:3px;font-size:12.5px;">退回重算</span>'
        f"</span></div></div></div>"
    )


def render_span_compare_diagram(spec: Dict[str, Any]) -> str:
    """Traditional vs AI-Era Hybrid Span-of-Control Org Tree Comparison (e.g. 1->8 VS 1->5+30 AI)."""
    left = spec.get("left") or {}
    right = spec.get("right") or {}

    def count(group, key):
        value = group.get(key)
        if isinstance(value, str) and value.isdecimal():
            value = int(value)
        if type(value) is not int or value < 0:
            raise ValueError(f"span-compare 需要非负整数 {key}")
        return value

    left_count = count(left, "count")
    left_title = _esc(left.get("title") or f"传统管理跨度：1 位主管 → {left_count} 位人类下属")

    humans = count(right, "humans")
    ai_per_human = count(right, "ai_per_human")
    total_ai = humans * ai_per_human
    right_title = _esc(right.get("title") or f"AI 时代混合跨度：1 位主管 → {humans} 位骨干 + {total_ai} 个 AI 助手")
    vs_label = _esc(spec.get("vs_label") or "VS")

    # Switch to exact totals when individual nodes would overlap.
    if left_count > 12 or humans > 8 or ai_per_human > 8 or humans * ai_per_human > 40:
        return (
            '<div class="grid grid-2">'
            f'<div class="kpi-card"><div>{left_title}</div><strong>{left_count} 人</strong></div>'
            f'<div class="kpi-card"><div>{right_title}</div><strong>{humans} 人 × '
            f'{ai_per_human} AI / 人 = {total_ai} AI</strong></div></div>'
        )

    w, h = 1120, 148
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        # Left traditional box
        '<rect x="2" y="4" width="492" height="138" rx="6" fill="var(--surface-alt)" stroke="var(--border-strong)" stroke-width="1.2"/>',
        f'<text x="20" y="30" font-size="14" font-weight="700" fill="var(--muted)">{left_title}</text>',
    ]

    # Left spokes & nodes
    lx_mgr, ly_mgr = 248.0, 58.0
    l_margin = 44.0
    l_span = 492.0 - 2 * l_margin
    for i in range(left_count):
        nx = lx_mgr if left_count == 1 else 2.0 + l_margin + (l_span * i / max(left_count - 1, 1))
        parts.append(
            f'<line x1="{lx_mgr:.1f}" y1="{ly_mgr:.1f}" x2="{nx:.1f}" y2="112" stroke="var(--border-strong)" stroke-width="1.5"/>'
        )
    parts.append(f'<circle cx="{lx_mgr:.1f}" cy="{ly_mgr:.1f}" r="10.5" fill="var(--secondary)"/>')
    for i in range(left_count):
        nx = lx_mgr if left_count == 1 else 2.0 + l_margin + (l_span * i / max(left_count - 1, 1))
        parts.append(f'<circle cx="{nx:.1f}" cy="112" r="7.5" fill="var(--bar-muted)"/>')

    # Center VS
    parts.append(
        f'<text x="532" y="78" text-anchor="middle" font-family="var(--font-num)" font-size="18" font-weight="700" fill="var(--muted)">{vs_label}</text>'
    )

    # Right hybrid box
    rx_box, rw_box = 570.0, 548.0
    parts.append(
        f'<rect x="{rx_box:.0f}" y="4" width="{rw_box:.0f}" height="138" rx="6" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.4"/>'
    )
    parts.append(
        f'<text x="{rx_box + 18:.0f}" y="30" font-size="14" font-weight="700" fill="var(--accent-ink)">{right_title}</text>'
    )

    rx_mgr, ry_mgr = rx_box + rw_box / 2, 52.0
    r_margin = 58.0
    r_span = rw_box - 2 * r_margin
    human_xs = [
        rx_mgr if humans == 1 else rx_box + r_margin + (r_span * i / max(humans - 1, 1))
        for i in range(humans)
    ]

    for hx in human_xs:
        parts.append(
            f'<line x1="{rx_mgr:.1f}" y1="{ry_mgr:.1f}" x2="{hx:.1f}" y2="92" stroke="var(--accent)" stroke-opacity="0.55" stroke-width="1.6"/>'
        )
    parts.append(f'<circle cx="{rx_mgr:.1f}" cy="{ry_mgr:.1f}" r="10.5" fill="var(--hero-bg)" stroke="var(--accent)" stroke-width="2"/>')

    cluster_w = min(72.0, (r_span / max(humans - 1, 1)) * 0.72) if humans > 1 else 72.0
    for hx in human_xs:
        parts.append(f'<circle cx="{hx:.1f}" cy="92" r="7.5" fill="var(--ink)"/>')
        for j in range(ai_per_human):
            ax = hx if ai_per_human == 1 else hx - cluster_w / 2 + (cluster_w * j / max(ai_per_human - 1, 1))
            parts.append(f'<circle cx="{ax:.1f}" cy="120" r="3.8" fill="var(--accent)"/>')

    parts.append("</svg>")
    return "".join(parts)


def render_review_gate_diagram(spec: Dict[str, Any]) -> str:
    """Multi-source Review Gate Flow SVG with animated inflow edges, sweep-highlighted risk line, and nudging execution arrow."""
    sources = spec.get("sources") or []
    items = spec.get("items", spec.get("lines", []))
    outcome_lines = spec.get("outcome_lines") or []
    for key, values, limit in (("sources", sources, 4), ("items", items, 5), ("outcome_lines", outcome_lines, 2)):
        if not isinstance(values, list) or len(values) > limit:
            raise ValueError(f"review-gate.{key} 需要数组，最多 {limit} 条，请拆页")
    if not sources or not items:
        raise ValueError("review-gate 必须提供 sources 和 items，示例数据请从 examples 显式传入")
    items = [it if isinstance(it, dict) else {"text": str(it)} for it in items]
    if any(not str(it.get("text") or "").strip() for it in items):
        raise ValueError("review-gate.items 缺少 text")
    gate_title = _esc(spec.get("gate_title") or spec.get("header") or "审阅")
    outcome_title = _esc(spec.get("outcome_title") or "审阅结果")

    w, h = 1120, 290
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">'
    ]

    # Left source boxes + flowing dashed connectors
    n_src = len(sources)
    src_h = 56 if n_src <= 3 else 48
    src_gap = 20 if n_src <= 3 else 14
    total_src_h = n_src * src_h + (n_src - 1) * src_gap
    start_y = (h - total_src_h) / 2
    gate_mid_y = h / 2

    for idx, src_txt in enumerate(sources):
        sy = start_y + idx * (src_h + src_gap)
        cy = sy + src_h / 2
        parts.append(
            f'<rect x="6" y="{sy:.1f}" width="190" height="{src_h}" rx="5" fill="var(--surface-alt)" stroke="var(--border-strong)" stroke-width="1.2"/>'
        )
        parts.append(
            f'<text x="101" y="{cy + 5:.1f}" text-anchor="middle" font-size="15" font-weight="600" fill="var(--ink)">{_esc(src_txt)}</text>'
        )
        parts.append(
            f'<line x1="196" y1="{cy:.1f}" x2="266" y2="{gate_mid_y:.1f}" stroke="var(--accent)" stroke-width="1.8" stroke-dasharray="7 5" class="anim-flow-edge"/>'
        )

    # Center review gate box
    gx, gy, gw, gh = 266, 16, 562, 258
    parts.append(
        f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="6" fill="var(--surface)" stroke="var(--secondary)" stroke-width="2"/>'
    )
    parts.append(
        f'<text x="{gx + gw / 2:.1f}" y="54" text-anchor="middle" font-size="17.5" font-weight="700" fill="var(--ink)">{gate_title}</text>'
    )
    parts.append(
        f'<line x1="{gx + 22}" y1="72" x2="{gx + gw - 22}" y2="72" stroke="var(--border)"/>'
    )

    n_it = max(len(items), 1)
    row_step = min(40.0, 176.0 / n_it)
    first_row_y = 106.0 if n_it <= 4 else 98.0
    for idx, it in enumerate(items):
        ry = first_row_y + idx * row_step
        is_hl = bool(it.get("highlight"))
        if is_hl:
            parts.append(
                f'<rect x="{gx + 18}" y="{ry - 21:.1f}" width="{gw - 36}" height="32" rx="4" fill="var(--accent-soft)" class="anim-sweep"/>'
            )
        txt_col = "var(--accent-ink)" if is_hl else "var(--ink-soft)"
        fw = "700" if is_hl else "500"
        parts.append(
            f'<text x="{gx + 26}" y="{ry:.1f}" font-size="14.5" font-weight="{fw}" fill="{txt_col}">{_esc(it.get("text") or "")}</text>'
        )

    # Animated nudging arrow -> Right execution & rule-backprop box
    parts.append(
        f'<g class="anim-arrow-nudge">'
        f'<line x1="828" y1="{gate_mid_y:.1f}" x2="878" y2="{gate_mid_y:.1f}" stroke="var(--accent)" stroke-width="2.2"/>'
        f'<polygon points="878,{gate_mid_y - 6:.1f} 892,{gate_mid_y:.1f} 878,{gate_mid_y + 6:.1f}" fill="var(--accent)"/>'
        f"</g>"
    )

    ox, oy, ow, oh = 896, 74, 218, 142
    parts.append(
        f'<rect x="{ox}" y="{oy}" width="{ow}" height="{oh}" rx="6" fill="var(--hero-bg)" stroke="var(--accent)" stroke-width="1.8"/>'
    )
    parts.append(
        f'<text x="{ox + ow / 2:.1f}" y="126" text-anchor="middle" font-size="17" font-weight="700" fill="var(--hero-ink)">{outcome_title}</text>'
    )
    for l_idx, o_line in enumerate(outcome_lines):
        parts.append(
            f'<text x="{ox + ow / 2:.1f}" y="{156 + l_idx * 24}" text-anchor="middle" font-size="13.5" fill="var(--hero-muted)">{_esc(o_line)}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


