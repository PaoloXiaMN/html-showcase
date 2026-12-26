"""Shared building blocks for all consulting & tech-keynote HTML templates."""

import re
from typing import Any, Dict, List

from ..charts import auto_chart_from_table, auto_flow_from_bullets, render_chart
from ..utils import _esc
from ..themes import resolve_theme
from ..projection import clauses, signal, units

_NUM_CELL_RE = re.compile(
    r"^[¥$€£+\-]?\d[\d,.\s]*(?:%|万|亿|天|小时|分钟|周|月|年|人|家|倍|条|笔|项|元|次|单|分|pp)*$"
)


def _chart_palette(data, theme_name):
    """Fallback for callers rendering a template fragment without render_document."""
    overrides = data.get("brand_theme") or data.get("theme_overrides")
    return resolve_theme(theme_name, overrides)["chart_palette"].split(",")


def _is_num_cell(val: Any) -> bool:
    s = str(val if val is not None else "").strip()
    return bool(s and _NUM_CELL_RE.match(s))


def _badge_class(tone: str) -> str:
    mapping = {
        "accent": "badge-accent",
        "success": "badge-success",
        "up": "badge-success",
        "good": "badge-success",
        "low": "badge-success",
        "warn": "badge-warn",
        "warning": "badge-warn",
        "medium": "badge-warn",
        "danger": "badge-danger",
        "down": "badge-danger",
        "risk": "badge-danger",
        "high": "badge-danger",
    }
    return mapping.get((tone or "").lower(), "badge-neutral")


def _kpi_tone_class(tone: str) -> str:
    t = (tone or "").lower()
    if t in ("success", "up", "good"):
        return " kpi-success"
    if t in ("warn", "warning"):
        return " kpi-warn"
    if t in ("danger", "down", "risk"):
        return " kpi-danger"
    if t == "accent":
        return " kpi-accent"
    return ""


def _render_hero(data: Dict[str, Any], default_conf: str = "INTERNAL · 商务简报") -> str:
    tag = _esc(data.get("tag", ""))
    date = _esc(data.get("date", ""))
    author = _esc(data.get("author", ""))
    client = _esc(data.get("client", ""))
    version = _esc(data.get("version", ""))
    confidentiality = _esc(data.get("confidentiality") or default_conf)
    title = _esc(data.get("title", "未命名文档"))
    subtitle = _esc(data.get("subtitle", ""))
    logo = _esc(data.get("logo") or data.get("client_logo") or "")
    logo_html = f'<img class="hero-logo" src="{logo}" alt="Logo" />' if logo else ""

    meta_parts = []
    if tag:
        meta_parts.append(f'<span class="hero-tag">{tag}</span>')
    if client:
        meta_parts.append(f"<span>呈送：<strong>{client}</strong></span>")
    if author:
        meta_parts.append(f"<span>{author}</span>")
    if date:
        meta_parts.append(f"<span>{date}</span>")
    if version:
        meta_parts.append(f"<span>{version}</span>")

    top_html = (
        f'<div class="hero-top"><div class="hero-meta">{logo_html}{"".join(meta_parts)}</div>'
        f'<span class="hero-confidential">{confidentiality}</span></div>'
    )
    sub_html = f'<div class="hero-sub">{subtitle}</div>' if subtitle else ""
    return f'<header class="hero">{top_html}<h1>{title}</h1>{sub_html}</header>'


def _section_header(idx: int, title: str, subtitle: str = "") -> str:
    sub_html = f'<span class="section-sub">{_esc(subtitle)}</span>' if subtitle else ""
    return (
        f'<div class="section-header">'
        f'<div class="section-title-wrap">'
        f'<span class="section-index">{idx:02d}</span>'
        f'<h2 class="section-title">{_esc(title)}</h2>'
        f"</div>{sub_html}</div>"
    )


def _render_footer(data: Dict[str, Any]) -> str:
    footer = data.get("footer") or {}
    source = data.get("source")
    left = _esc(
        footer.get("left")
        or (f"数据口径：{source}" if source else None)
        or data.get("author")
        or "Executive Deliverable"
    )
    if footer.get("right"):
        right_html = _esc(footer["right"])
    else:
        d_txt = _esc(data.get("date") or "离线自包含交付件")
        right_html = f'{d_txt}<span class="no-print"> · 点击模块可聚光高亮 (按 L 激光笔 / R 重播动效)</span>'
    return f'<footer class="doc-footer"><span>{left}</span><span>{right_html}</span></footer>'


def _render_kpi_cards(metrics: List[Dict[str, Any]]) -> str:
    if not metrics:
        return ""
    cols = min(max(len(metrics), 1), 4)
    cards = []
    for m in metrics:
        label = _esc(m.get("label", ""))
        value = _esc(m.get("value", ""))
        delta = _esc(m.get("delta", ""))
        raw_tone = m.get("tone", "neutral")
        tone = _badge_class(raw_tone)
        kpi_cls = _kpi_tone_class(raw_tone)
        note = _esc(m.get("note", ""))
        delta_html = f'<span class="badge {tone}">{delta}</span>' if delta else ""
        note_html = f"<span>{note}</span>" if note else ""
        footer = f'<div class="kpi-footer">{delta_html}{note_html}</div>' if (delta or note) else ""
        cards.append(
            f'<div class="kpi-card{kpi_cls}"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div>{footer}</div>'
        )
    return f'<section class="section"><div class="grid grid-{cols}">{"".join(cards)}</div></section>'


def _render_cards_grid(cards: List[Dict[str, Any]], layout_hint: str = "", dark_mode: bool = False, projected: bool = False) -> str:
    if layout_hint in ("2", "2-col", "2x2"):
        cols = 2
    elif layout_hint in ("3", "3-col"):
        cols = 3
    elif layout_hint in ("4", "4-col") or (not layout_hint and len(cards) == 4):
        cols = 4
    else:
        cols = min(max(len(cards), 1), 3)

    width = {2: 27, 3: 19, 4: 14}.get(cols, 52)
    paired = any("；" in str(c.get("body", "")) or units(c.get("body", "")) > width for c in cards)
    c_html = []
    for c in cards:
        tone_raw = (c.get("tone") or "").lower()
        light = signal(c) if projected else ""
        attr = f' data-signal="{light}"' if light else ""
        top_style = ""
        if not dark_mode:
            if tone_raw in ("danger", "red", "high", "risk"):
                top_style = ' style="border-top:3px solid var(--danger);"'
            elif tone_raw in ("warn", "warning", "amber", "medium"):
                top_style = ' style="border-top:3px solid var(--warn);"'
            elif tone_raw in ("success", "green", "good"):
                top_style = ' style="border-top:3px solid var(--success);"'

        eyebrow = (
            f'<div class="card-kicker" style="font-size:12.5px;font-weight:700;letter-spacing:0.06em;color:{"var(--accent)" if dark_mode else "var(--accent-ink)"};margin-bottom:4px;font-family:var(--font-mono);">{_esc(c["eyebrow"])}</div>'
            if c.get("eyebrow")
            else ""
        )
        badge = (
            f'<span class="badge {_badge_class(c.get("tone", "neutral"))}">{_esc(c["badge"])}</span>'
            if c.get("badge")
            else ""
        )
        c_bullets = c.get("bullets") or []
        inner = ""
        body_col = "color:var(--hero-muted);" if dark_mode else ""
        if c.get("body"):
            wrap = c.get("wrap", "paired" if paired else "auto")
            copy = clauses(c["body"], width, wrap) if projected else _esc(c["body"])
            inner += f'<div class="card-body" style="margin-bottom:{8 if c_bullets else 0}px;{body_col}">{copy}</div>'
        if c_bullets:
            li_style = ' style="color:var(--hero-muted);"' if dark_mode else ""
            inner += '<ul class="bullet-list">' + "".join(f"<li{li_style}>{_esc(x)}</li>" for x in c_bullets) + "</ul>"
        if c.get("footer"):
            f_col = "var(--accent)" if dark_mode else (
                "var(--danger)" if tone_raw in ("danger", "red") else ("var(--warn)" if tone_raw in ("warn", "warning") else "var(--accent-ink)")
            )
            inner += f'<div class="card-end" style="margin-top:10px;padding-top:8px;border-top:1px dashed {"rgba(255,255,255,0.16)" if dark_mode else "var(--border)"};font-size:13px;font-weight:700;color:{f_col};">{_esc(c["footer"])}</div>'

        if dark_mode:
            is_hl_dark = bool(c.get("highlight"))
            bg_dark = "rgba(var(--accent-rgb), 0.15)" if is_hl_dark else "rgba(255,255,255,0.06)"
            bd_dark = "rgba(var(--accent-rgb), 0.48)" if is_hl_dark else "rgba(255,255,255,0.14)"
            bt_dark = "var(--accent)" if is_hl_dark else "rgba(255,255,255,0.28)"
            c_html.append(
                f'<div class="card"{attr} style="background:{bg_dark};border-color:{bd_dark};border-top:3px solid {bt_dark};">'
                f"{eyebrow}"
                f'<div class="card-title"><span style="color:var(--hero-ink);">{_esc(c.get("title", ""))}</span>{badge}</div>{inner}</div>'
            )
        else:
            hl = " card-highlight" if c.get("highlight") else ""
            c_html.append(
                f'<div class="card{hl}"{attr}{top_style}>{eyebrow}<div class="card-title"><span>{_esc(c.get("title", ""))}</span>{badge}</div>{inner}</div>'
            )
    return f'<div class="grid grid-{cols}" data-card-grid>{"".join(c_html)}</div>'


def _render_side_column(
    cards: List[Dict[str, Any]],
    bullets: List[str],
    default_bullets_title: str = "核心解读",
) -> str:
    """Shared vertical side column renderer for slide-deck media-split and chart+side layouts."""
    if cards:
        items = []
        for c in cards:
            items.append(
                f'<div class="card{" card-highlight" if c.get("highlight") else ""}" style="padding:13px 15px;">'
                + (
                    f'<div style="font-size:12.5px;font-weight:700;color:var(--accent-ink);margin-bottom:3px;font-family:var(--font-mono);">{_esc(c["eyebrow"])}</div>'
                    if c.get("eyebrow")
                    else ""
                )
                + f'<div class="card-title" style="margin-bottom:5px;"><span>{_esc(c.get("title", ""))}</span></div>'
                + (f'<div class="card-body">{_esc(c.get("body", ""))}</div>' if c.get("body") else "")
                + (
                    '<ul class="bullet-list" style="margin-top:5px;">'
                    + "".join(f"<li>{_esc(b)}</li>" for b in c["bullets"])
                    + "</ul>"
                    if c.get("bullets")
                    else ""
                )
                + (
                    f'<div style="margin-top:10px;padding-top:8px;border-top:1px dashed var(--border);font-size:13px;font-weight:700;color:var(--accent-ink);">{_esc(c["footer"])}</div>'
                    if c.get("footer")
                    else ""
                )
                + "</div>"
            )
        return f'<div style="display:flex;flex-direction:column;gap:10px;">{"".join(items)}</div>'

    return (
        f'<div class="card"><div class="card-title"><span>{_esc(default_bullets_title)}</span></div><ul class="bullet-list">'
        + "".join(f"<li>{_esc(b)}</li>" for b in bullets)
        + "</ul></div>"
    )


def _render_media_frame(media_raw: Any, owner: Dict[str, Any], max_h: int = 390) -> str:
    """Render a product screenshot, architecture image, or photo inside a browser/device/glass showcase frame."""
    if not media_raw:
        return ""
    m = media_raw if isinstance(media_raw, dict) else {"src": str(media_raw)}
    src = _esc(m.get("src") or m.get("image") or m.get("url") or "")
    if not src:
        return ""
    alt = _esc(m.get("alt") or m.get("title") or owner.get("title") or "Showcase Media")
    caption = _esc(m.get("caption") or owner.get("image_caption") or "")
    frame = str(m.get("frame") or owner.get("image_frame") or "browser").lower()
    url_bar = _esc(m.get("url_bar") or m.get("window_title") or m.get("title") or owner.get("image_url") or "LIVE WORKSPACE · 实机视图")
    badge = _esc(m.get("badge") or owner.get("image_badge") or "")
    badge_tone = _badge_class(m.get("tone") or "accent")

    cap_html = (
        f'<div class="media-caption"><span>{caption}</span>'
        + (f'<span class="badge {badge_tone}">{badge}</span>' if (badge and frame != "browser") else "")
        + "</div>"
        if (caption or (badge and frame != "browser"))
        else ""
    )

    if frame in ("plain", "none"):
        return (
            f'<figure class="media-frame media-plain" data-spotlight="1">'
            f'<div class="media-viewport"><img src="{src}" alt="{alt}" style="max-height:{max_h}px;"/></div>'
            f"{cap_html}</figure>"
        )

    if frame in ("glass", "device"):
        return (
            f'<figure class="media-frame media-glass" data-spotlight="1">'
            f'<div class="media-viewport"><img src="{src}" alt="{alt}" style="max-height:{max_h}px;"/></div>'
            f"{cap_html}</figure>"
        )

    badge_html = f'<span class="badge {badge_tone}">{badge}</span>' if badge else ""
    chrome_h = 34
    img_max = max(180, max_h - chrome_h - (30 if caption else 0))
    return (
        f'<figure class="media-frame media-browser" data-spotlight="1">'
        f'<div class="media-chrome">'
        f'<div class="media-dots"><i></i><i></i><i></i></div>'
        f'<div class="media-url">{url_bar}</div>'
        f'<div class="media-status">{badge_html}</div>'
        f"</div>"
        f'<div class="media-viewport"><img src="{src}" alt="{alt}" style="max-height:{img_max}px;"/></div>'
        f"{cap_html}</figure>"
    )


def _render_data_table(columns: List[str], rows: List[List[Any]]) -> str:
    if not columns or not rows:
        return ""
    num_cols = set()
    for col_idx in range(len(columns)):
        if col_idx == 0:
            continue
        col_vals = [r[col_idx] for r in rows if col_idx < len(r) and str(r[col_idx]).strip() != "-"]
        if col_vals and all(_is_num_cell(v) for v in col_vals):
            num_cols.add(col_idx)

    ths = "".join(
        f'<th class="{"num" if i in num_cols else ""}">{_esc(c)}</th>'
        for i, c in enumerate(columns)
    )
    trs = []
    for r in rows:
        tds = []
        for i, cell in enumerate(r):
            cls = ' class="num"' if i in num_cols else ""
            cell_html = f"<strong>{_esc(cell)}</strong>" if i == 0 else _esc(cell)
            tds.append(f"<td{cls}>{cell_html}</td>")
        trs.append(f"<tr>{''.join(tds)}</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def _render_tabs_block(tabs: List[Dict[str, Any]], palette: List[str], group_id: str) -> str:
    """Interactive scenario/phase tabs (auto-unfolds cleanly on print)."""
    btns = []
    panels = []
    for i, tb in enumerate(tabs):
        active = " active" if i == 0 else ""
        lbl = _esc(tb.get("label") or tb.get("title") or f"视图 {i + 1}")
        btns.append(
            f'<button type="button" class="exec-tab-btn{active}" onclick="execSwitchTab(this, \'{group_id}\', {i})">{lbl}</button>'
        )
        p_blocks = [f'<div class="exec-tab-print-title">▸ {lbl}</div>']
        if tb.get("summary") or tb.get("body"):
            p_blocks.append(
                f'<div class="card" style="margin-bottom:10px;"><div class="card-body">{_esc(tb.get("summary") or tb.get("body"))}</div></div>'
            )
        if tb.get("cards"):
            p_blocks.append(_render_cards_grid(tb["cards"]))
        ch = tb.get("chart") or tb.get("diagram")
        if ch:
            ct = f'<div class="card-title"><span>{_esc(ch.get("title", ""))}</span></div>' if ch.get("title") else ""
            p_blocks.append(f'<div class="card">{ct}{render_chart(ch, palette)}</div>')
        if tb.get("bullets"):
            items = "".join(f"<li>{_esc(b)}</li>" for b in tb["bullets"])
            p_blocks.append(f'<div class="card"><ul class="bullet-list">{items}</ul></div>')
        if tb.get("table") and tb["table"].get("columns") and tb["table"].get("rows"):
            p_blocks.append(_render_data_table(tb["table"]["columns"], tb["table"]["rows"]))
        panels.append(f'<div class="exec-tab-panel{active}">{"".join(p_blocks)}</div>')

    return (
        f'<div class="exec-tabs" id="{group_id}">'
        f'<div class="exec-tab-bar">{"".join(btns)}</div>'
        f'{"".join(panels)}</div>'
    )


def _render_sections_list(sections: List[Dict[str, Any]], palette: List[str], auto_vis_global: bool, start_idx: int = 1) -> tuple:
    parts = []
    sec_idx = start_idx
    for sec in sections:
        header = _section_header(sec_idx, sec.get("title", ""), sec.get("subtitle", ""))
        body_blocks = []
        auto_vis = auto_vis_global and (sec.get("auto_visual", True) is not False)
        chart_obj = sec.get("chart") or sec.get("diagram")
        bullets = sec.get("bullets") or []
        cards = sec.get("cards") or []
        sec_table = sec.get("table")

        if sec.get("tabs"):
            body_blocks.append(_render_tabs_block(sec["tabs"], palette, f"tabgrp_{sec_idx}"))

        if sec.get("body"):
            body_blocks.append(f'<div class="card"><div class="card-body">{_esc(sec["body"])}</div></div>')

        auto_flow = auto_flow_from_bullets(bullets) if (auto_vis and bullets and not chart_obj and not cards) else None
        if auto_flow:
            chart_obj = auto_flow
            bullets = []

        if bullets:
            items = "".join(f"<li>{_esc(b)}</li>" for b in bullets)
            body_blocks.append(f'<div class="card"><ul class="bullet-list">{items}</ul></div>')

        if cards:
            body_blocks.append(_render_cards_grid(cards))

        if sec.get("media") or sec.get("image"):
            body_blocks.append(_render_media_frame(sec.get("media") or sec.get("image"), sec, max_h=460))

        if not chart_obj and auto_vis and sec_table and sec_table.get("auto_chart", True) is not False:
            chart_obj = auto_chart_from_table(
                sec_table.get("columns") or [],
                sec_table.get("rows") or [],
                title=sec_table.get("chart_title") or "",
            )

        if chart_obj:
            chart_html = render_chart(chart_obj, palette)
            chart_title = chart_obj.get("title")
            chart_sub = chart_obj.get("subtitle")
            ct_html = (
                f'<div class="card-title"><span>{_esc(chart_title)}</span>'
                + (f'<span style="font-size:13px;color:var(--muted);font-weight:400;">{_esc(chart_sub)}</span>' if chart_sub else "")
                + "</div>"
                if chart_title
                else ""
            )
            body_blocks.append(f'<div class="card">{ct_html}{chart_html}</div>')

        for extra_ch in sec.get("charts") or []:
            ech_html = render_chart(extra_ch, palette)
            ech_title = extra_ch.get("title")
            ech_sub = extra_ch.get("subtitle")
            ect_html = (
                f'<div class="card-title"><span>{_esc(ech_title)}</span>'
                + (f'<span style="font-size:13px;color:var(--muted);font-weight:400;">{_esc(ech_sub)}</span>' if ech_sub else "")
                + "</div>"
                if ech_title
                else ""
            )
            body_blocks.append(f'<div class="card">{ect_html}{ech_html}</div>')

        if sec_table and sec_table.get("columns") and sec_table.get("rows"):
            body_blocks.append(_render_data_table(sec_table["columns"], sec_table["rows"]))

        parts.append(f'<section class="section">{header}{"<div style=height:10px></div>".join(body_blocks)}</section>')
        sec_idx += 1

    return "".join(parts), sec_idx


def _render_actions_section(actions: List[Dict[str, Any]], sec_idx: int, title: str = "下一步行动与责任矩阵") -> str:
    if not actions:
        return ""
    rows = []
    for a in actions:
        owner = _esc(a.get("owner", "-"))
        due = _esc(a.get("due", "-"))
        status = _esc(a.get("status", "待启动"))
        tone = _badge_class(a.get("tone", "accent"))
        rows.append(
            f"<tr><td><strong>{_esc(a.get('item', ''))}</strong></td>"
            f"<td>{owner}</td><td style='font-family:var(--font-num);white-space:nowrap;'>{due}</td>"
            f"<td><span class='badge {tone}'>{status}</span></td></tr>"
        )
    return (
        '<section class="section">'
        + _section_header(sec_idx, title, "明确责任人与截止节点")
        + '<div class="table-wrap"><table>'
        "<thead><tr><th>关键行动项</th><th>责任人</th><th>截止节点</th><th>当前状态</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div></section>"
    )
