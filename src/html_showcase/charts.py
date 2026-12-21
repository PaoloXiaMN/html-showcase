"""20 Consulting & Tech-Keynote Visual Components: 8 Numeric/Diagnostic Charts + 12 Business Logic & Interactive Diagrams."""

import hashlib
import html
import math
import re
from typing import Any, Dict, List, Optional

from .diagrams import (
    render_architecture_diagram,
    render_before_after_diagram,
    render_checklist_diagram,
    render_flow_diagram,
    render_flywheel_diagram,
    render_gantt_chart,
    render_quadrant_chart,
    render_review_gate_diagram,
    render_review_slip_diagram,
    render_span_compare_diagram,
    render_swimlane_diagram,
    render_timeline_diagram,
)

SUPPORTED_CHART_TYPES = [
    # 12 Client & Keynote Business Diagrams
    "before-after",
    "flow",
    "swimlane",
    "architecture",
    "flywheel",
    "quadrant",
    "gantt",
    "timeline",
    "checklist",
    "review-slip",
    "span-compare",
    "review-gate",
    # 8 Numeric & diagnostic data charts
    "bar",
    "waterfall",
    "line",
    "donut",
    "funnel",
    "radar",
    "bullet-target",
    "progress",
]


from .utils import _esc


def _svg_uid(seed: str) -> str:
    return hashlib.md5(seed.encode("utf-8", errors="ignore")).hexdigest()[:6]


def _fmt_num(v: float) -> str:
    if abs(v) >= 10000:
        return f"{v / 10000:.1f}万"
    if float(v).is_integer():
        return f"{int(v):,}"
    return f"{v:,.1f}"


def _parse_number(raw: Any) -> Optional[float]:
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw or "").strip().replace(",", "")
    m = re.match(
        r"^[¥$€£+\-]?\s*(\d+(?:\.\d+)?)\s*(万|亿|%|天|小时|分钟|周|月|年|人|家|倍|条|笔|项|元|次|单|分|pp)?$",
        s,
    )
    if not m:
        return None
    val = float(m.group(1))
    if s.startswith("-"):
        val = -val
    return val


def infer_chart_type(spec: Dict[str, Any]) -> str:
    """Automatically infer the optimal chart or business diagram type from payload structure."""
    if spec.get("type"):
        return str(spec["type"]).lower().strip()
    if "before" in spec or "after" in spec or "comparisons" in spec or (
        spec.get("rows") and isinstance(spec["rows"][0], dict) and "before" in spec["rows"][0]
    ):
        return "before-after"
    if "tiers" in spec:
        return "checklist"
    if "gate_title" in spec or ("sources" in spec and "outcome_title" in spec):
        return "review-gate"
    if "left" in spec and "right" in spec and isinstance(spec.get("right"), dict) and "ai_per_human" in spec["right"]:
        return "span-compare"
    if "evidence" in spec or "batch_stat" in spec or "rule_backprop" in spec:
        return "review-slip"
    if "lanes" in spec:
        return "swimlane"
    if "tasks" in spec or "periods" in spec:
        return "gantt"
    if "nodes" in spec or "core" in spec or "center_title" in spec:
        return "flywheel"
    if "events" in spec or "milestones" in spec:
        return "timeline"
    if "steps" in spec or "phases" in spec:
        if spec.get("steps") and isinstance(spec["steps"][0], dict) and ("lane" in spec["steps"][0] or "role" in spec["steps"][0]):
            return "swimlane"
        return "flow"
    if "layers" in spec:
        return "architecture"
    if "points" in spec:
        return "quadrant"
    if "axes" in spec or "dimensions" in spec or "series" in spec and spec.get("radar"):
        return "radar"
    if "stages" in spec:
        return "funnel"

    items = spec.get("items") or []
    if items:
        if any(i.get("kind") in ("total", "subtotal", "delta") for i in items) or (
            any(float(i.get("value", 0)) < 0 for i in items) and len(items) >= 3
        ):
            return "waterfall"
        if any("ranges" in i or "benchmark" in i for i in items):
            return "bullet-target"
        if any("target" in i for i in items) and all("value" in i for i in items):
            return "progress"
        labels = [str(i.get("label", "")) for i in items]
        time_re = re.compile(r"(^\d{1,2}月|Q[1-4]|20\d{2}|第.周|W\d+)", re.IGNORECASE)
        if len(items) >= 3 and sum(1 for lb in labels if time_re.search(lb)) >= len(items) - 1:
            return "line"
        vals = [float(i.get("value", 0)) for i in items]
        if 2 <= len(items) <= 5 and 99.0 <= sum(vals) <= 101.0:
            return "donut"
    return "bar"


def _bar_fill(item: Dict[str, Any], is_max: bool, highlight_max: bool) -> str:
    if item.get("color"):
        return item["color"]
    tone = (item.get("tone") or "").lower()
    if tone in ("danger", "risk"):
        return "var(--danger)"
    if tone in ("warn", "warning"):
        return "var(--warn)"
    if item.get("highlight") or (highlight_max and is_max):
        return "var(--accent)"
    return "var(--secondary)"


def render_bar_chart(
    items: List[Dict[str, Any]],
    palette: List[str],
    unit: str = "",
    orientation: str = "horizontal",
    target: Optional[float] = None,
    target_label: str = "目标线",
    highlight_max: bool = True,
) -> str:
    if not items:
        return '<div class="card-body">暂无数据</div>'

    vals = [float(i.get("value", 0)) for i in items]
    max_item_val = max(vals) if vals else 1.0
    scale_max = max(max_item_val, float(target or 0)) or 1.0

    if orientation == "vertical":
        w, h = 640, 232
        pad_l, pad_r, pad_t, pad_b = 40, 20, 28, 38
        chart_w = w - pad_l - pad_r
        chart_h = h - pad_t - pad_b
        n = len(items)
        step = chart_w / max(n, 1)
        bar_w = min(40, step * 0.52)
        uid = _svg_uid("vbar:" + "|".join(f"{i.get('label')}:{i.get('value')}" for i in items))

        parts = [
            f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
            f'<defs><linearGradient id="hs_vb_{uid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.20"/>'
            f'<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient></defs>',
        ]
        for g in range(5):
            y = pad_t + chart_h * (1 - g / 4)
            stroke = "var(--border-strong)" if g == 0 else "var(--border)"
            dash = "" if g == 0 else 'stroke-dasharray="2,3"'
            parts.append(
                f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
                f'stroke="{stroke}" {dash} stroke-width="1"/>'
            )

        for idx, item in enumerate(items):
            val = vals[idx]
            label = _esc(item.get("label", ""))
            is_max = (val == max_item_val) and (vals.count(max_item_val) == 1)
            color = _bar_fill(item, is_max, highlight_max)
            opacity = "1" if (item.get("highlight") or is_max or item.get("tone")) else "0.78"
            bh = (val / scale_max) * chart_h
            x = pad_l + idx * step + (step - bar_w) / 2
            y = pad_t + chart_h - bh
            val_text = _esc(item.get("display") or f"{_fmt_num(val)}{unit}")
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{max(bh, 2):.1f}" '
                f'rx="2.5" fill="{color}" fill-opacity="{opacity}" class="anim-bar-y"/>'
            )
            if bh >= 6:
                parts.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
                    f'rx="2.5" fill="url(#hs_vb_{uid})" pointer-events="none" class="anim-bar-y"/>'
                )
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{y - 6:.1f}" text-anchor="middle" '
                f'font-size="11.5" font-weight="600" font-family="var(--font-num)" fill="var(--ink)">{val_text}</text>'
            )
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{h - 13}" text-anchor="middle" '
                f'font-size="11.5" fill="var(--muted)">{label}</text>'
            )

        if target is not None:
            ty = pad_t + chart_h - (float(target) / scale_max) * chart_h
            parts.append(
                f'<line x1="{pad_l}" y1="{ty:.1f}" x2="{w - pad_r}" y2="{ty:.1f}" '
                f'stroke="var(--warn)" stroke-dasharray="4,3" stroke-width="1.5"/>'
            )
            parts.append(
                f'<text x="{w - pad_r}" y="{ty - 5:.1f}" text-anchor="end" font-size="10.5" '
                f'font-weight="600" fill="var(--warn)">{_esc(target_label)} {_fmt_num(float(target))}{_esc(unit)}</text>'
            )

        parts.append("</svg>")
        return "".join(parts)

    row_h = 35
    pad_t, pad_b = 8, 8
    max_lbl_len = max((len(str(i.get("label", ""))) for i in items), default=6)
    label_w = max(150, min(240, max_lbl_len * 13 + 26))
    val_w = 110
    w = 860
    bar_area = w - label_w - val_w - 14
    h = pad_t + pad_b + len(items) * row_h
    total = sum(max(v, 0.0) for v in vals) or 1.0
    show_share = len(items) >= 3 and unit.strip() != "%"
    uid = _svg_uid("hbar:" + "|".join(f"{i.get('label')}:{i.get('value')}" for i in items))

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        f'<defs><linearGradient id="hs_hb_{uid}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        f'<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.20"/></linearGradient></defs>',
    ]
    for idx, item in enumerate(items):
        val = vals[idx]
        label = _esc(item.get("label", ""))
        is_max = (val == max_item_val) and (vals.count(max_item_val) == 1)
        color = _bar_fill(item, is_max, highlight_max)
        opacity = "1" if (item.get("highlight") or is_max or item.get("tone")) else "0.72"
        y = pad_t + idx * row_h
        bw = (max(val, 0.0) / scale_max) * bar_area
        val_text = _esc(item.get("display") or f"{_fmt_num(val)}{unit}")
        share_text = f" ({val / total * 100:.0f}%)" if show_share and not item.get("hide_share") else ""

        font_w = "600" if (is_max or item.get("highlight")) else "400"
        ink_c = "var(--ink)" if (is_max or item.get("highlight")) else "var(--ink-soft)"

        parts.append(
            f'<text x="{label_w - 12}" y="{y + 21}" text-anchor="end" '
            f'font-size="12.5" font-weight="{font_w}" fill="{ink_c}">{label}</text>'
        )
        parts.append(
            f'<rect x="{label_w}" y="{y + 9}" width="{bar_area}" height="15" '
            f'rx="2.5" fill="var(--surface-alt)"/>'
        )
        parts.append(
            f'<rect x="{label_w}" y="{y + 9}" width="{max(bw, 3):.1f}" height="15" '
            f'rx="2.5" fill="{color}" fill-opacity="{opacity}" class="anim-bar-x"/>'
        )
        if bw >= 8:
            parts.append(
                f'<rect x="{label_w}" y="{y + 9}" width="{bw:.1f}" height="15" '
                f'rx="2.5" fill="url(#hs_hb_{uid})" pointer-events="none" class="anim-bar-x"/>'
            )
        parts.append(
            f'<text x="{label_w + bar_area + 10}" y="{y + 21}" text-anchor="start" '
            f'font-size="12.5" font-weight="600" font-family="var(--font-num)" fill="var(--ink)">{val_text}'
            f'<tspan fill="var(--muted)" font-weight="400" font-size="11.5">{_esc(share_text)}</tspan></text>'
        )

    if target is not None:
        tx = label_w + (float(target) / scale_max) * bar_area
        parts.append(
            f'<line x1="{tx:.1f}" y1="{pad_t}" x2="{tx:.1f}" y2="{h - pad_b}" '
            f'stroke="var(--warn)" stroke-dasharray="4,3" stroke-width="1.5"/>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_waterfall_chart(items: List[Dict[str, Any]], unit: str = "") -> str:
    """Financial ROI / Cost-Savings Bridge Waterfall Chart in pure inline SVG."""
    if not items:
        return '<div class="card-body">暂无瀑布图数据</div>'

    # Compute running start/end for each step; kind='total' resets/anchors from 0
    bars = []
    running = 0.0
    for idx, it in enumerate(items):
        val = float(it.get("value", 0))
        kind = (it.get("kind") or ("total" if idx == 0 else "delta")).lower()
        if kind in ("total", "subtotal"):
            total_val = val if val != 0 or idx == 0 else running
            bars.append({"item": it, "start": 0.0, "end": total_val, "val": total_val, "kind": "total"})
            running = total_val
        else:
            new_run = running + val
            bars.append({"item": it, "start": running, "end": new_run, "val": val, "kind": "delta"})
            running = new_run

    all_pts = [0.0] + [b["start"] for b in bars] + [b["end"] for b in bars]
    min_v = min(all_pts)
    max_v = max(all_pts)
    span = (max_v - min_v) * 1.15 or 1.0

    w, h = 660, 244
    pad_l, pad_r, pad_t, pad_b = 36, 20, 30, 42
    cw = w - pad_l - pad_r
    ch = h - pad_t - pad_b
    n = len(bars)
    step = cw / max(n, 1)
    bar_w = min(46, step * 0.54)

    def _y(v: float) -> float:
        return pad_t + ch - ((v - min_v) / span) * ch

    zero_y = _y(0.0)
    uid = _svg_uid("wf:" + "|".join(f"{i.get('label')}:{i.get('value')}" for i in items))
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        f'<defs><linearGradient id="hs_wf_{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.20"/>'
        f'<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient></defs>',
        f'<line x1="{pad_l}" y1="{zero_y:.1f}" x2="{w - pad_r}" y2="{zero_y:.1f}" stroke="var(--border-strong)" stroke-width="1.1"/>',
    ]

    for idx, b in enumerate(bars):
        it = b["item"]
        y1, y2 = _y(b["start"]), _y(b["end"])
        top_y = min(y1, y2)
        bh = max(abs(y2 - y1), 3.0)
        x = pad_l + idx * step + (step - bar_w) / 2

        if b["kind"] == "total":
            color = "var(--secondary)"
            sign_prefix = ""
        else:
            # Allow user override via tone ('success' for cost reduction even if negative!)
            tone = (it.get("tone") or "").lower()
            if tone == "success":
                color = "var(--success)"
            elif tone in ("danger", "warn"):
                color = "var(--danger)" if tone == "danger" else "var(--warn)"
            else:
                color = "var(--accent)" if b["val"] >= 0 else "var(--warn)"
            sign_prefix = "+" if b["val"] > 0 else ""

        # Connector dashed line from previous bar end
        if idx > 0:
            prev_x = pad_l + (idx - 1) * step + (step - bar_w) / 2 + bar_w
            conn_y = _y(bars[idx - 1]["end"])
            parts.append(
                f'<line x1="{prev_x:.1f}" y1="{conn_y:.1f}" x2="{x:.1f}" y2="{conn_y:.1f}" '
                f'stroke="var(--border-strong)" stroke-dasharray="3,2" stroke-width="1"/>'
            )

        val_txt = _esc(it.get("display") or f"{sign_prefix}{_fmt_num(b['val'])}{unit}")
        lbl = _esc(it.get("label") or "")

        parts.append(
            f'<rect x="{x:.1f}" y="{top_y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'rx="2.5" fill="{color}" class="anim-bar-y"/>'
        )
        if bh >= 6:
            parts.append(
                f'<rect x="{x:.1f}" y="{top_y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
                f'rx="2.5" fill="url(#hs_wf_{uid})" pointer-events="none" class="anim-bar-y"/>'
            )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{top_y - 6:.1f}" text-anchor="middle" '
            f'font-size="11" font-weight="700" font-family="var(--font-num)" fill="var(--ink)">{val_txt}</text>'
        )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{h - 14}" text-anchor="middle" '
            f'font-size="11" fill="var(--ink-soft)">{lbl}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_line_chart(
    items: List[Dict[str, Any]],
    palette: List[str],
    unit: str = "",
    target: Optional[float] = None,
    target_label: str = "目标",
) -> str:
    if not items:
        return '<div class="card-body">暂无数据</div>'

    w, h = 640, 224
    pad_l, pad_r, pad_t, pad_b = 36, 28, 28, 36
    cw = w - pad_l - pad_r
    ch = h - pad_t - pad_b
    vals = [float(i.get("value", 0)) for i in items]
    all_v = vals + ([float(target)] if target is not None else [])
    min_v = min(all_v)
    max_v = max(all_v)
    if max_v == min_v:
        max_v = min_v + 1.0
    low = max(0.0, min_v - (max_v - min_v) * 0.2)
    span = (max_v - low) * 1.08 or 1.0
    color = "var(--accent)"

    coords = []
    n = len(items)
    for idx, val in enumerate(vals):
        x = pad_l + (cw * idx / max(n - 1, 1)) if n > 1 else pad_l + cw / 2
        y = pad_t + ch - ((val - low) / span) * ch
        coords.append((x, y))

    line_d = " ".join(
        f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(coords)
    )
    area_d = (
        line_d
        + f" L{coords[-1][0]:.1f},{pad_t + ch:.1f} L{coords[0][0]:.1f},{pad_t + ch:.1f} Z"
    )

    uid = _svg_uid("line:" + "|".join(f"{i.get('label')}:{i.get('value')}" for i in items))
    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">',
        f'<defs><linearGradient id="hs_ln_{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" style="stop-color:{color};stop-opacity:0.24"/>'
        f'<stop offset="100%" style="stop-color:{color};stop-opacity:0.0"/></linearGradient></defs>',
    ]
    for g in range(4):
        y = pad_t + ch * (1 - g / 3)
        stroke = "var(--border-strong)" if g == 0 else "var(--border)"
        dash = "" if g == 0 else 'stroke-dasharray="2,3"'
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            f'stroke="{stroke}" {dash} stroke-width="1"/>'
        )

    if target is not None:
        ty = pad_t + ch - ((float(target) - low) / span) * ch
        parts.append(
            f'<line x1="{pad_l}" y1="{ty:.1f}" x2="{w - pad_r}" y2="{ty:.1f}" '
            f'stroke="var(--warn)" stroke-dasharray="4,3" stroke-width="1.3"/>'
        )
        parts.append(
            f'<text x="{w - pad_r}" y="{ty - 5:.1f}" text-anchor="end" font-size="10.5" '
            f'font-weight="600" fill="var(--warn)">{_esc(target_label)} {_fmt_num(float(target))}{_esc(unit)}</text>'
        )

    parts.append(f'<path d="{area_d}" fill="url(#hs_ln_{uid})"/>')
    parts.append(
        f'<path d="{line_d}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" class="anim-line-path"/>'
    )
    for idx, (x, y) in enumerate(coords):
        item = items[idx]
        val = vals[idx]
        label = _esc(item.get("label", ""))
        val_text = _esc(item.get("display") or f"{_fmt_num(val)}{unit}")
        is_last = idx == n - 1
        r = "4.5" if is_last else "3.5"
        fill_dot = color if is_last else "var(--surface)"
        if is_last:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="{color}" fill-opacity="0.2" class="anim-pulse"/>')
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill_dot}" stroke="{color}" stroke-width="2.2"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y - 9:.1f}" text-anchor="middle" font-size="11" '
            f'font-weight="{"700" if is_last else "500"}" font-family="var(--font-num)" fill="var(--ink)">{val_text}</text>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{h - 11}" text-anchor="middle" font-size="11.5" '
            f'fill="var(--muted)">{label}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_donut_chart(
    items: List[Dict[str, Any]],
    palette: List[str],
    unit: str = "",
    center_label: str = "合计",
) -> str:
    if not items:
        return '<div class="card-body">暂无数据</div>'

    total = sum(max(float(i.get("value", 0)), 0.0) for i in items) or 1.0
    size = 168
    cx = cy = size / 2
    r = 60
    stroke_w = 20
    circ = 2 * math.pi * r

    svg_parts = [
        f'<svg viewBox="0 0 {size} {size}" width="156" height="156" role="img" style="flex-shrink:0;">'
    ]
    offset = 0.0
    legend_rows = []
    for idx, item in enumerate(items):
        val = max(float(item.get("value", 0)), 0.0)
        frac = val / total
        seg = max(frac * circ - 1.5, 0.5)
        color = item.get("color") or palette[idx % len(palette)]
        svg_parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke_w}" stroke-dasharray="{seg:.2f} {circ:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})" '
            f'class="anim-donut-seg" style="--circ-len:{circ:.2f};--bar-delay:{60 + idx * 55}ms;"/>'
        )
        offset += frac * circ
        pct = f"{frac * 100:.1f}%"
        val_text = _esc(item.get("display") or f"{_fmt_num(val)}{unit}")
        legend_rows.append(
            f'<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:13.5px;padding:4px 0;border-bottom:1px dashed var(--border);">'
            f'<span style="display:flex;align-items:center;gap:8px;color:var(--ink-soft);">'
            f'<span style="width:9px;height:9px;border-radius:2px;background:{color};display:inline-block;"></span>'
            f'{_esc(item.get("label", ""))}</span>'
            f'<span style="font-family:var(--font-num);font-weight:600;color:var(--ink);">{val_text} '
            f'<span style="color:var(--muted);font-weight:400;">({pct})</span></span></div>'
        )

    svg_parts.append(
        f'<text x="{cx}" y="{cy - 5}" text-anchor="middle" font-size="11" fill="var(--muted)">{_esc(center_label)}</text>'
    )
    svg_parts.append(
        f'<text x="{cx}" y="{cy + 14}" text-anchor="middle" font-size="15.5" font-weight="700" '
        f'font-family="var(--font-num)" fill="var(--ink)">{_esc(_fmt_num(total) + unit)}</text>'
    )
    svg_parts.append("</svg>")

    return (
        '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:22px;">'
        + "".join(svg_parts)
        + '<div style="flex:1;min-width:190px;">'
        + "".join(legend_rows)
        + "</div></div>"
    )


def render_radar_chart(spec: Dict[str, Any], palette: List[str]) -> str:
    """Multi-dimensional capability / benchmark Radar Chart (supports 1-3 series overlay)."""
    axes = spec.get("axes") or spec.get("dimensions") or [i.get("label", "") for i in (spec.get("items") or [])]
    if not axes or len(axes) < 3:
        return '<div class="card-body">雷达图至少需要 3 个评估维度</div>'

    max_score = float(spec.get("max", 100)) or 100.0
    series = spec.get("series")
    if not series:
        vals = [float(i.get("value", 0)) for i in (spec.get("items") or [])]
        series = [{"name": spec.get("series_name") or "当前评估", "values": vals}]
        if any("baseline" in i for i in (spec.get("items") or [])):
            b_vals = [float(i.get("baseline", 0)) for i in (spec.get("items") or [])]
            series.insert(0, {"name": "改造前基线", "values": b_vals, "muted": True})

    n = len(axes)
    w, h = 420, 260
    cx, cy = 195, 132
    r_max = 92

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:460px;height:auto;margin:0 auto;">'
    ]
    # Concentric web polygons
    for ring in (0.25, 0.5, 0.75, 1.0):
        pts = []
        for i in range(n):
            ang = -math.pi / 2 + 2 * math.pi * i / n
            pts.append(f"{cx + r_max * ring * math.cos(ang):.1f},{cy + r_max * ring * math.sin(ang):.1f}")
        parts.append(
            f'<polygon points="{" ".join(pts)}" fill="none" stroke="var(--border)" stroke-width="{"1.2" if ring == 1.0 else "0.8"}"/>'
        )

    # Spokes & outer axis labels
    for i, ax_lbl in enumerate(axes):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        x_end = cx + r_max * math.cos(ang)
        y_end = cy + r_max * math.sin(ang)
        lx = cx + (r_max + 18) * math.cos(ang)
        ly = cy + (r_max + 14) * math.sin(ang)
        cos_v = math.cos(ang)
        anchor = "middle" if abs(cos_v) < 0.25 else ("start" if cos_v > 0 else "end")
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="var(--border)" stroke-width="0.9"/>')
        parts.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="{anchor}" font-size="11" font-weight="600" fill="var(--ink-soft)">{_esc(ax_lbl)}</text>'
        )

    # Series polygons + right legend
    legend_y = 28
    for s_idx, sr in enumerate(series):
        s_vals = sr.get("values") or []
        is_muted = bool(sr.get("muted")) or (len(series) > 1 and s_idx == 0)
        color = "var(--bar-muted)" if is_muted else (sr.get("color") or "var(--accent)")
        fill_op = "0.10" if is_muted else "0.20"
        dash = 'stroke-dasharray="4,3"' if is_muted else ""

        pts = []
        dots = []
        for i in range(n):
            v = max(0.0, min(max_score, float(s_vals[i] if i < len(s_vals) else 0)))
            ratio = v / max_score
            ang = -math.pi / 2 + 2 * math.pi * i / n
            px = cx + r_max * ratio * math.cos(ang)
            py = cy + r_max * ratio * math.sin(ang)
            pts.append(f"{px:.1f},{py:.1f}")
            if not is_muted:
                dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="{color}" stroke="var(--surface)" stroke-width="1.4"/>')

        parts.append(
            f'<polygon points="{" ".join(pts)}" fill="{color}" fill-opacity="{fill_op}" stroke="{color}" stroke-width="2" {dash}/>'
        )
        parts.extend(dots)

        # Inline Legend top-right
        ly_pos = legend_y + s_idx * 20
        parts.append(f'<rect x="330" y="{ly_pos - 8}" width="10" height="10" rx="2" fill="{color}"/>')
        parts.append(
            f'<text x="345" y="{ly_pos + 1}" font-size="11" font-weight="600" fill="var(--ink)">{_esc(sr.get("name", ""))}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_bullet_target_chart(items: List[Dict[str, Any]], unit: str = "") -> str:
    """Stephen Few / McKinsey Bullet Graph: shows actual value against benchmark bands & target marker."""
    if not items:
        return '<div class="card-body">暂无对标数据</div>'

    row_h = 40
    max_lbl = max((len(str(i.get("label", ""))) for i in items), default=6)
    label_w = max(136, min(210, max_lbl * 13 + 20))
    val_w = 104
    w = 660
    bar_area = w - label_w - val_w - 14
    h = 12 + len(items) * row_h

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">'
    ]
    for idx, it in enumerate(items):
        val = float(it.get("value", 0))
        target = float(it.get("target") or it.get("benchmark") or val * 1.15 or 100)
        max_scale = float(it.get("max") or max(val, target) * 1.25 or 100)
        y = 8 + idx * row_h

        lbl = _esc(it.get("label", ""))
        disp = _esc(it.get("display") or f"{_fmt_num(val)}{unit}")
        vw = min(bar_area, max((val / max_scale) * bar_area, 3.0))
        tx = min(bar_area, (target / max_scale) * bar_area)
        met = val >= target
        bar_col = "var(--accent)" if met else "var(--secondary)"

        parts.append(
            f'<text x="{label_w - 12}" y="{y + 22}" text-anchor="end" font-size="12.5" font-weight="600" fill="var(--ink)">{lbl}</text>'
        )
        # Qualitative background bands (60% / 85% / 100%)
        parts.append(f'<rect x="{label_w}" y="{y + 7}" width="{bar_area}" height="20" rx="2.5" fill="var(--surface-alt)"/>')
        parts.append(f'<rect x="{label_w}" y="{y + 7}" width="{bar_area * 0.72:.1f}" height="20" rx="2.5" fill="var(--border)" fill-opacity="0.55"/>')
        # Actual performance inner bar
        parts.append(
            f'<rect x="{label_w}" y="{y + 12}" width="{vw:.1f}" height="10" rx="2" fill="{bar_col}" class="anim-bar-x"/>'
        )
        # Target vertical marker line
        parts.append(
            f'<line x1="{label_w + tx:.1f}" y1="{y + 4}" x2="{label_w + tx:.1f}" y2="{y + 30}" stroke="var(--warn)" stroke-width="2.4"/>'
        )
        parts.append(
            f'<text x="{label_w + bar_area + 10}" y="{y + 21}" font-size="12" font-weight="700" font-family="var(--font-num)" fill="var(--ink)">{disp}'
            f'<tspan fill="var(--muted)" font-weight="400" font-size="10.5"> / 目标 {_fmt_num(target)}{_esc(unit)}</tspan></text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_progress_list(items: List[Dict[str, Any]], palette: List[str]) -> str:
    if not items:
        return '<div class="card-body">暂无数据</div>'
    rows = []
    for item in items:
        val = float(item.get("value", 0))
        target = float(item.get("target", 100)) or 100.0
        pct = max(0.0, min(100.0, (val / target) * 100.0))
        tone = (item.get("tone") or "").lower()
        if item.get("color"):
            color = item["color"]
        elif tone in ("danger", "risk"):
            color = "var(--danger)"
        elif tone in ("warn", "warning"):
            color = "var(--warn)"
        else:
            color = "var(--accent)"
        label = _esc(item.get("label", ""))
        display = _esc(item.get("display") or f"{pct:.0f}%")
        note = _esc(item.get("note", ""))
        rows.append(
            f'<div style="margin-bottom:12px;">'
            f'<div style="display:flex;justify-content:space-between;font-size:14px;margin-bottom:4px;">'
            f'<span style="font-weight:600;color:var(--ink);">{label}</span>'
            f'<span style="font-family:var(--font-num);font-weight:700;color:var(--ink);">{display}</span>'
            f"</div>"
            f'<div style="height:8px;border-radius:2px;background:var(--surface-alt);overflow:hidden;">'
            f'<div class="anim-bar-x" style="height:100%;width:{pct:.1f}%;background:{color};border-radius:2px;"></div>'
            f"</div>"
            + (f'<div style="font-size:12.5px;color:var(--muted);margin-top:3px;">{note}</div>' if note else "")
            + "</div>"
        )
    return "".join(rows)


def render_funnel_chart(items: List[Dict[str, Any]], palette: List[str], unit: str = "") -> str:
    if not items:
        return '<div class="card-body">暂无数据</div>'
    vals = [max(float(i.get("value", 0)), 0.0) for i in items]
    top_val = max(vals[0] if vals else 1.0, max(vals, default=1.0), 1.0)

    n = len(items)
    row_h = 42
    gap = 5
    w = 640
    label_w = 148
    conv_w = 128
    funnel_w = w - label_w - conv_w - 20
    cx = label_w + funnel_w / 2
    h = n * row_h + 12

    parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" style="display:block;max-width:100%;height:auto;">'
    ]
    for idx, item in enumerate(items):
        val = vals[idx]
        next_val = vals[idx + 1] if idx + 1 < n else val
        w_top = max((val / top_val) * funnel_w, 54.0)
        w_bot = max((next_val / top_val) * funnel_w, 54.0) if idx + 1 < n else w_top * 0.92
        y1 = 6 + idx * row_h
        y2 = y1 + row_h - gap

        pts = (
            f"{cx - w_top / 2:.1f},{y1:.1f} "
            f"{cx + w_top / 2:.1f},{y1:.1f} "
            f"{cx + w_bot / 2:.1f},{y2:.1f} "
            f"{cx - w_bot / 2:.1f},{y2:.1f}"
        )
        color = palette[min(idx, len(palette) - 1)]
        opacity = f"{max(0.95 - idx * 0.12, 0.55):.2f}"
        label = _esc(item.get("label", ""))
        val_text = _esc(item.get("display") or f"{_fmt_num(val)}{unit}")

        parts.append(f'<polygon points="{pts}" fill="{color}" fill-opacity="{opacity}"/>')
        parts.append(
            f'<text x="{label_w - 12}" y="{(y1 + y2) / 2 + 4:.1f}" text-anchor="end" '
            f'font-size="12.5" font-weight="600" fill="var(--ink-soft)">{label}</text>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{(y1 + y2) / 2 + 4:.1f}" text-anchor="middle" '
            f'font-size="12.5" font-weight="700" font-family="var(--font-num)" fill="#FFFFFF">{val_text}</text>'
        )
        if idx > 0 and vals[idx - 1] > 0:
            step_rate = val / vals[idx - 1] * 100.0
            overall_rate = val / top_val * 100.0
            parts.append(
                f'<text x="{label_w + funnel_w + 12}" y="{(y1 + y2) / 2 + 4:.1f}" text-anchor="start" '
                f'font-size="11.5" font-family="var(--font-num)" fill="var(--muted)">'
                f'环比 <tspan font-weight="600" fill="var(--ink)">{step_rate:.0f}%</tspan> · 累计 {overall_rate:.0f}%</text>'
            )
        else:
            parts.append(
                f'<text x="{label_w + funnel_w + 12}" y="{(y1 + y2) / 2 + 4:.1f}" text-anchor="start" '
                f'font-size="11.5" fill="var(--muted)">基准 100%</text>'
            )

    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Auto-Extraction Helpers
# ---------------------------------------------------------------------------

def auto_chart_from_table(columns: List[str], rows: List[List[Any]], title: str = "") -> Optional[Dict[str, Any]]:
    if not columns or not rows or len(rows) < 2 or len(rows) > 12:
        return None
    for col_idx in range(1, len(columns)):
        parsed = []
        unit = ""
        for r in rows:
            if col_idx >= len(r):
                parsed = []
                break
            raw_cell = str(r[col_idx]).strip()
            num = _parse_number(raw_cell)
            if num is None or num < 0:
                parsed = []
                break
            if not unit:
                m = re.search(r"(万|亿|%|天|小时|分钟|周|月|年|人|家|倍|条|笔|项|元|次|单|分)$", raw_cell)
                if m:
                    unit = m.group(1)
            parsed.append({"label": str(r[0]), "value": num, "display": raw_cell})
        if parsed and any(p["value"] > 0 for p in parsed):
            return {
                "type": "bar",
                "orientation": "horizontal",
                "title": title or f"{columns[col_idx]}对比",
                "unit": unit,
                "hide_share": unit == "%",
                "items": parsed,
            }
    return None


def auto_flow_from_bullets(bullets: List[str]) -> Optional[Dict[str, Any]]:
    if not bullets or not (3 <= len(bullets) <= 6):
        return None
    prefix_re = re.compile(
        r"^(阶段\s*[一二三四五六0-9]+|第\s*[一二三四五六0-9]+\s*[步阶段期周]|Step\s*\d+|Phase\s*\d+|\d+\.)\s*(?:[（(]([^）)]+)[）)])?\s*[：:·\-—]?\s*(.+)$",
        re.IGNORECASE,
    )
    steps = []
    for idx, b in enumerate(bullets):
        m = prefix_re.match(str(b).strip())
        if not m:
            return None
        _, dur_early, rest = m.group(1), (m.group(2) or "").strip(), m.group(3).strip()
        parts = re.split(r"\s*(?:—|--|－|：|:)\s*", rest, maxsplit=1)
        raw_title = parts[0].strip()
        desc = parts[1].strip() if len(parts) > 1 else ""
        dur_late = ""
        m_dur = re.match(r"^([^（(]+)[（(]([^）)]+)[）)]$", raw_title)
        if m_dur:
            raw_title = m_dur.group(1).strip()
            dur_late = m_dur.group(2).strip()
        if not raw_title or len(raw_title) > 24:
            return None
        steps.append(
            {
                "phase": f"阶段 {idx + 1:02d}",
                "title": raw_title,
                "duration": dur_early or dur_late,
                "desc": desc,
                "highlight": idx == 0,
            }
        )
    return {"type": "flow", "steps": steps}


def render_chart(chart_spec: Dict[str, Any], palette: List[str]) -> str:
    ctype = infer_chart_type(chart_spec)
    items = chart_spec.get("items") or chart_spec.get("stages") or []
    unit = chart_spec.get("unit") or ""
    target = chart_spec.get("target")
    target_label = chart_spec.get("target_label") or "目标"

    if ctype == "flow":
        return render_flow_diagram(chart_spec)
    if ctype in ("before-after", "contrast"):
        return render_before_after_diagram(chart_spec)
    if ctype in ("swimlane", "handoff"):
        return render_swimlane_diagram(chart_spec)
    if ctype in ("architecture", "layers"):
        return render_architecture_diagram(chart_spec)
    if ctype in ("flywheel", "cycle"):
        return render_flywheel_diagram(chart_spec, palette)
    if ctype in ("quadrant", "matrix-2x2"):
        return render_quadrant_chart(chart_spec)
    if ctype == "gantt":
        return render_gantt_chart(chart_spec)
    if ctype == "timeline":
        return render_timeline_diagram(chart_spec)
    if ctype in ("checklist", "self-test"):
        return render_checklist_diagram(chart_spec)
    if ctype in ("review-slip", "slip"):
        return render_review_slip_diagram(chart_spec)
    if ctype in ("span-compare", "org-span"):
        return render_span_compare_diagram(chart_spec)
    if ctype in ("review-gate", "approval-gate"):
        return render_review_gate_diagram(chart_spec)
    if ctype == "waterfall":
        return render_waterfall_chart(items, unit=unit)
    if ctype == "radar":
        return render_radar_chart(chart_spec, palette)
    if ctype in ("bullet-target", "bullet"):
        return render_bullet_target_chart(items, unit=unit)
    if ctype == "funnel":
        return render_funnel_chart(items, palette, unit=unit)
    if ctype == "line":
        return render_line_chart(items, palette, unit=unit, target=target, target_label=target_label)
    if ctype == "donut":
        return render_donut_chart(
            items, palette, unit=unit, center_label=chart_spec.get("center_label") or "合计"
        )
    if ctype == "progress":
        return render_progress_list(items, palette)
    return render_bar_chart(
        items,
        palette,
        unit=unit,
        orientation=chart_spec.get("orientation") or "horizontal",
        target=target,
        target_label=target_label,
        highlight_max=chart_spec.get("highlight_max", True),
    )
