"""16:9 Executive & Tech-Keynote Slide Deck template with progressive reveal, blackout, and dual-preview speaker console."""

import json as _json
import re
from typing import Any, Dict, List

from ..charts import WIDE_DIAGRAM_TYPES, auto_flow_from_bullets, infer_chart_type, render_chart
from ..utils import _esc
from .common import (
    _chart_palette,
    _badge_class,
    _kpi_tone_class,
    _render_cards_grid,
    _render_data_table,
    _render_media_frame,
    _render_side_column,
)
from .presenter import PRESENTER_VIEW_HTML
from .stage import render_stage


def _parse_duration(raw: str) -> int:
    seconds = 0.0
    for amount, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(小时|分钟|分|秒|min|h|s)", str(raw or ""), re.I):
        factor = 3600 if unit.lower() in ("小时", "h") else (1 if unit.lower() in ("秒", "s") else 60)
        seconds += float(amount) * factor
    return int(round(seconds))


def _grid_split_attrs(s: Dict[str, Any]) -> str:
    attrs = [' data-split-grid="grid"']
    if s.get("swap_cols"):
        attrs.append(' data-hs-swap="1"')
    ratio = str(s.get("split_ratio") or "")
    if ":" in ratio:
        parts = ratio.split(":", 1)
        try:
            a, b = float(parts[0]), float(parts[1])
            if a > 0 and b > 0:
                attrs.append(f' data-hs-split="{_esc(ratio)}"')
        except ValueError:
            pass
    return "".join(attrs)


def _grid_split_css(s: Dict[str, Any], default_cols: str) -> str:
    ratio = str(s.get("split_ratio") or "")
    if ":" in ratio:
        parts = ratio.split(":", 1)
        try:
            a, b = float(parts[0]), float(parts[1])
            if a > 0 and b > 0:
                return f"grid-template-columns:{default_cols};--hs-split:{a:g}fr {b:g}fr;"
        except ValueError:
            pass
    return f"grid-template-columns:{default_cols};"


def _slide_meta_attrs(s: Dict[str, Any], layout: str, default_zoom: float = None) -> tuple:
    id_attr = f' data-slide-id="{_esc(s["id"])}"' if s.get("id") else ""
    lay_attr = f' data-layout="{_esc(layout)}"'
    zoom_attr = f' data-hs-zoom="{float(s["zoom"]):.3g}"' if s.get("zoom") is not None else ""
    tpx_attr = f' data-hs-title-px="{int(s["title_px"])}"' if s.get("title_px") is not None else ""
    cmp_attr = ' data-hs-compact="1"' if s.get("compact") else ""
    styles = []
    if s.get("zoom") is not None:
        styles.append(f"--stage-zoom:{float(s['zoom']):.3g};")
    elif default_zoom is not None:
        styles.append(f"--stage-zoom:{default_zoom};")
    if s.get("title_px") is not None:
        styles.append(f"--slide-title-px:{int(s['title_px'])}px;")
    style_attr = f' style="{"".join(styles)}"' if styles else ""
    cmp_cls = " slide-compact" if s.get("compact") else ""
    return f"{lay_attr}{id_attr}{zoom_attr}{tpx_attr}{cmp_attr}", style_attr, cmp_cls


def render_slide_deck(data: Dict[str, Any], theme_name: str, *, palette=None) -> str:
    from ..business import LAYOUTS, compose
    palette = palette or _chart_palette(data, theme_name)
    deck_title = _esc(data.get("title", "商务汇报"))
    author = _esc(data.get("author", ""))
    date = _esc(data.get("date", ""))
    client = _esc(data.get("client", ""))
    confidentiality = _esc(data.get("confidentiality") or "CONFIDENTIAL")
    slides = data.get("slides") or []

    all_slides: List[Dict[str, Any]] = []
    if not slides or (slides[0].get("layout") != "cover" and not data.get("omit_cover")):
        all_slides.append(
            {
                "layout": "cover",
                "eyebrow": data.get("tag") or "EXECUTIVE PRESENTATION",
                "title": data.get("title", "商务演示汇报"),
                "subtitle": data.get("subtitle", ""),
                "show_subtitle": data.get("show_subtitle", True),
                "pills": data.get("pills") or [],
                "speaker": data.get("speaker"),
                "stats": data.get("stats"),
                "foot_point": data.get("cover_foot"),
                "notes": data.get("cover_notes"),
                "block_offsets": data.get("cover_offsets", []),
                "inset_photo": data.get("cover_inset"),
                "time": data.get("cover_time"),
            }
        )
    all_slides.extend(slides)
    total = len(all_slides)

    slide_els = []
    notes_list = []
    times_list = []
    jump_items = []

    _SEC_DIV_LAYOUTS = ("section", "section-divider", "divider", "chapter")
    auto_chapters = []
    sec_counter = 0
    for _si, _sl in enumerate(all_slides):
        _ly = (_sl.get("layout") or "content").lower()
        if _ly in _SEC_DIV_LAYOUTS:
            sec_counter += 1
            _raw_num = str(_sl.get("section_num") or _sl.get("index") or _sl.get("part") or f"{sec_counter:02d}")
            _digits = re.sub(r"[^0-9A-Za-z]", "", _raw_num)[-2:] or f"{sec_counter:02d}"
            auto_chapters.append(
                {
                    "slide_idx": _si,
                    "num": _digits.upper(),
                    "title": str(_sl.get("short_title") or _sl.get("title") or f"篇章 {sec_counter}"),
                }
            )

    cur_sec_ord = 0
    for idx, s in enumerate(all_slides):
        layout = (s.get("layout") or "content").lower()
        is_dark = bool(s.get("dark")) or layout == "dark"
        active_cls = " active" if idx == 0 else ""
        notes_list.append(str(s.get("notes") or ""))
        times_list.append(str(s.get("time") or ""))
        pg_str = f"{idx + 1:02d} / {total:02d}"
        s_title_plain = _esc(
            s.get("title")
            or s.get("kicker")
            or s.get("claim")
            or ("封面" if layout == "cover" else f"第 {idx + 1} 页")
        )
        s_eye_plain = _esc(
            s.get("eyebrow")
            or ("COVER" if layout == "cover" else ("SECTION" if layout in _SEC_DIV_LAYOUTS else f"SLIDE {idx + 1:02d}"))
        )
        jump_items.append(
            f'<button type="button" class="jump-card" onclick="deckJump({idx})">'
            f'<div class="jump-num">{idx + 1:02d} · {s_eye_plain}</div>'
            f'<div class="jump-title">{s_title_plain}</div></button>'
        )
        use_step = bool(s.get("step_reveal")) or (
            bool(data.get("step_reveal"))
            and s.get("step_reveal") is not False
            and layout not in ("cover", "closing") + _SEC_DIV_LAYOUTS
        )
        step_attr = (
            f' data-step-reveal="1" data-step-initial="{max(0, int(s.get("step_initial", 1)))}"'
            if use_step
            else ""
        )

        if layout=="photo" or (layout=="cover" and s.get("photos")):
            from ..photos import compose as photo_compose
            slide_els.append(photo_compose(s,idx,active_cls,pg_str,_slide_meta_attrs(s,layout),confidentiality))
            continue
        if layout in LAYOUTS:
            slide_els.append(compose(s, idx, active_cls, pg_str, confidentiality, step_attr))
            continue
        if layout == "cover":
            meta_attrs, style_attr, cmp_cls = _slide_meta_attrs(s, "cover")
            eyebrow = _esc(s.get("eyebrow") or "EXECUTIVE BRIEFING")
            raw_ctitle = str(s.get("cover_title") or data.get("cover_title") or s.get("title") or deck_title)
            if "\n" not in raw_ctitle and len(raw_ctitle) > 18 and "：" in raw_ctitle:
                raw_ctitle = raw_ctitle.replace("：", "：\n", 1)
            stitle = _esc(raw_ctitle)
            pre_ct = ' data-hs-preline=""' if "\n" in raw_ctitle else ""
            ssub = _esc(s.get("subtitle") or "") if s.get("show_subtitle") is not False else ""
            pre_cs = ' data-hs-preline=""' if "\n" in str(s.get("subtitle") or "") else ""
            pills = s.get("pills") or []
            pills_html = (
                '<div class="deck-pills">'
                + "".join(f'<span class="deck-pill">{_esc(p)}</span>' for p in pills)
                + "</div>"
                if pills
                else ""
            )
            speaker = s.get("speaker") or {}
            stats = s.get("stats") or []
            cred_html = ""
            if speaker or stats:
                sp_name = _esc(speaker.get("name") or author)
                sp_role = _esc(speaker.get("role") or "")
                left_sp = (
                    f'<div style="display:flex;flex-direction:column;gap:4px;">'
                    f'<div style="font-size:19px;font-weight:700;color:var(--hero-ink);">{sp_name}</div>'
                    + (f'<div style="font-size:14px;color:var(--hero-muted);">{sp_role}</div>' if sp_role else "")
                    + "</div>"
                )
                stat_cols = []
                for st_i, st_item in enumerate(stats):
                    sep = (
                        '<div style="width:1px;height:34px;background:rgba(255,255,255,0.16);"></div>'
                        if st_i > 0
                        else ""
                    )
                    stat_cols.append(
                        sep
                        + f'<div style="display:flex;flex-direction:column;gap:2px;">'
                        f'<div class="kpi-value" style="font-size:25px;font-weight:700;color:var(--hero-ink);">{_esc(st_item.get("value", ""))}</div>'
                        f'<div style="font-size:13.5px;color:var(--hero-muted);">{_esc(st_item.get("label", ""))}</div></div>'
                    )
                right_st = f'<div style="display:flex;align-items:center;gap:28px;">{"".join(stat_cols)}</div>' if stat_cols else ""
                cred_html = (
                    f'<div style="display:flex;justify-content:space-between;align-items:center;gap:24px;margin-top:28px;padding-top:20px;border-top:1px solid rgba(255,255,255,0.15);">'
                    f"{left_sp}{right_st}</div>"
                )

            meta_items = [x for x in ((f"呈送：{client}" if client else ""), author, date) if x]
            foot_str = _esc(s.get("foot_point") or " · ".join(meta_items) or "提示：按 N 演讲者视图 · O/G 目录快跳 · L 激光笔 · F 全屏")
            cover_logo = _esc(s.get("cover_logo") or s.get("logo") or data.get("cover_logo") or data.get("logo") or data.get("client_logo") or "")
            cover_logo_html = f'<img class="cover-logo" src="{cover_logo}" alt="Logo" />' if cover_logo else ""
            slide_els.append(
                f'<section class="slide slide-dark{cmp_cls}{active_cls}" data-index="{idx}"{meta_attrs}{style_attr}>'
                f'<div class="cover-top"><span class="cover-brand">{cover_logo_html}<span>{eyebrow}</span></span><span class="hero-confidential">{confidentiality}</span></div>'
                f'<div class="cover-center" style="max-width:100%;">'
                f'<div style="width:48px;height:4px;background:var(--accent);margin-bottom:16px;border-radius:2px;"></div>'
                f'<h1 class="cover-title"{pre_ct} style="max-width:960px;">{stitle}</h1>'
                + (f'<p class="cover-sub"{pre_cs}>{ssub}</p>' if ssub else "")
                + pills_html
                + cred_html
                + "</div>"
                f'<div class="slide-foot dark-foot"><span>{foot_str}</span><span class="pg">{pg_str}</span></div>'
                "</section>"
            )
            continue

        if layout in ("data-hero", "full-data", "hero-metric"):
            dh_eyebrow = _esc(s.get("eyebrow") or "KEY METRIC · 关键指标")
            dh_kicker = _esc(s.get("kicker") or s.get("lead") or "")
            dh_title = _esc(s.get("title") or s.get("claim") or "")
            metric = s.get("metric") or s.get("hero_metric") or {}
            if not isinstance(metric, dict):
                metric = {"value": metric}
            m_value = _esc(metric.get("value", s.get("value", "")))
            m_unit = _esc(metric.get("unit") or s.get("unit") or "")
            m_label = _esc(metric.get("label") or "")
            m_delta = _esc(metric.get("delta", ""))
            m_tone = str(metric.get("tone") or "accent")
            dh_claim = _esc(s.get("claim") or s.get("subtitle") or "")
            dh_source = _esc(s.get("source") or data.get("source") or "")
            dh_foot = _esc(
                s.get("foot_point")
                or (f"数据口径：{dh_source}" if dh_source else "")
                or " · ".join(x for x in (client, author, date) if x)
                or "提示：按 N 演讲者视图 · O/G 目录快跳 · F 全屏"
            )
            wm_raw = str(s.get("watermark") or m_value)
            wm_digits = re.sub(r"[^0-9.]", "", wm_raw)[:6] or ""
            wm_html = (
                f'<div class="dh-watermark">{_esc(wm_digits)}</div>' if wm_digits else ""
            )
            delta_html = (
                f'<span class="badge {_badge_class(m_tone)}">{m_delta}</span>' if m_delta else ""
            )
            support = s.get("support") or s.get("metrics") or []
            sup_html = ""
            if support:
                cells = []
                if len(support) > 5:
                    raise ValueError(f"第 {idx + 1} 页 data-hero 最多支持 5 条辅助数据，请拆页")
                for it in support:
                    if not isinstance(it, dict):
                        cells.append(f'<div class="dh-sup-item"><div class="dh-sup-label">{_esc(it)}</div></div>')
                        continue
                    sv = _esc(it.get("value", ""))
                    sl = _esc(it.get("label") or "")
                    sn = _esc(it.get("note") or "")
                    cells.append(
                        f'<div class="dh-sup-item">'
                        + (f'<div class="dh-sup-val">{sv}</div>' if sv else "")
                        + (f'<div class="dh-sup-label">{sl}</div>' if sl else "")
                        + (f'<div class="dh-sup-note">{sn}</div>' if sn else "")
                        + "</div>"
                    )
                sup_html = f'<div class="dh-support">{"".join(cells)}</div>'
            meta_attrs, style_attr, cmp_cls = _slide_meta_attrs(s, layout)
            light_cls = " data-hero-light" if s.get("light") else ""
            foot_cls = "" if s.get("light") else " dark-foot"
            pre_dc = ' data-hs-preline=""' if "\n" in str(s.get("claim") or s.get("subtitle") or s.get("title") or "") else ""
            slide_els.append(
                f'<section class="slide data-hero{light_cls}{cmp_cls}{active_cls}" data-index="{idx}"{meta_attrs}{step_attr}{style_attr}>'
                f'<div class="dh-top"><span class="dh-eyebrow">{dh_eyebrow}</span>'
                f'<span class="hero-confidential">{confidentiality}</span></div>'
                f'<div class="dh-body">{wm_html}'
                + (f'<div class="dh-kicker">{dh_kicker}</div>' if dh_kicker else "")
                + f'<div class="dh-main"><div class="kpi-value dh-value">{m_value}</div>'
                + (f'<div class="dh-unit">{m_unit}</div>' if m_unit else "")
                + delta_html
                + "</div>"
                + (f'<div class="dh-label">{m_label}</div>' if m_label else "")
                + (f'<div class="dh-claim"{pre_dc}>{dh_claim or dh_title}</div>' if (dh_claim or dh_title) else "")
                + sup_html
                + "</div>"
                f'<div class="slide-foot{foot_cls}"><span>{dh_foot}</span><span class="pg">{pg_str}</span></div>'
                "</section>"
            )
            continue

        if layout in _SEC_DIV_LAYOUTS:
            cur_sec_ord += 1
            raw_snum = str(s.get("section_num") or s.get("index") or s.get("part") or f"{cur_sec_ord:02d}")
            wm_num = _esc(re.sub(r"[^0-9A-Za-z]", "", raw_snum)[-2:].upper() or f"{cur_sec_ord:02d}")
            sd_eye = _esc(s.get("eyebrow") or f"PART {wm_num} · 核心篇章")
            sd_title = _esc(s.get("title") or f"第 {cur_sec_ord} 部分")
            sd_sub = _esc(s.get("subtitle") or s.get("lead") or s.get("claim") or "")
            sd_foot = _esc(
                s.get("foot_point")
                or " · ".join(x for x in (deck_title, author, date) if x)
            )
            chaps = s.get("chapters")
            chap_html = ""
            if chaps and isinstance(chaps, list):
                c_items = []
                if len(chaps) > 6:
                    raise ValueError("章节导航最多显示 6 项，请精简或使用自动导航")
                for ci, ch_it in enumerate(chaps):
                    if isinstance(ch_it, dict):
                        cn = _esc(ch_it.get("num") or f"{ci + 1:02d}")
                        ct = _esc(ch_it.get("title") or ch_it.get("label") or "")
                        c_act = " active" if (ch_it.get("active") or ci + 1 == cur_sec_ord) else ""
                    else:
                        cn = f"{ci + 1:02d}"
                        ct = _esc(ch_it)
                        c_act = " active" if ci + 1 == cur_sec_ord else ""
                    c_items.append(
                        f'<div class="sec-chap-item{c_act}"><span class="sec-chap-num">{cn}</span><span class="sec-chap-txt">{ct}</span></div>'
                    )
                chap_html = f'<div class="sec-chapters">{"".join(c_items)}</div>'
            elif len(auto_chapters) >= 2 and not s.get("hide_chapters"):
                c_items = []
                start = min(max(cur_sec_ord - 3, 0), max(0, len(auto_chapters) - 6))
                for ac in auto_chapters[start:start + 6]:
                    c_act = " active" if ac["slide_idx"] == idx else ""
                    c_items.append(
                        f'<div class="sec-chap-item{c_act}"><span class="sec-chap-num">{_esc(ac["num"])}</span><span class="sec-chap-txt">{_esc(ac["title"])}</span></div>'
                    )
                chap_html = f'<div class="sec-chapters">{"".join(c_items)}</div>'

            meta_attrs, style_attr, cmp_cls = _slide_meta_attrs(s, layout)
            sd_light = " slide-section-light" if s.get("light") else ""
            sd_foot_cls = "" if s.get("light") else " dark-foot"
            pre_st = ' data-hs-preline=""' if "\n" in str(s.get("title") or "") else ""
            slide_els.append(
                f'<section class="slide slide-section{sd_light}{cmp_cls}{active_cls}" data-index="{idx}"{meta_attrs}{style_attr}>'
                f'<div class="dh-top"><span class="dh-eyebrow">{_esc(deck_title)}</span>'
                f'<span class="hero-confidential">{confidentiality}</span></div>'
                f'<div class="sec-div-body">'
                f'<div class="sec-div-watermark">{wm_num}</div>'
                f'<div class="sec-div-kicker"><span class="sec-div-bar"></span><span>{sd_eye}</span></div>'
                f'<h2 class="sec-div-title"{pre_st}>{sd_title}</h2>'
                + (f'<p class="sec-div-sub">{sd_sub}</p>' if sd_sub else "")
                + chap_html
                + "</div>"
                f'<div class="slide-foot{sd_foot_cls}"><span>{sd_foot}</span><span class="pg">{pg_str}</span></div>'
                "</section>"
            )
            continue

        if layout == "closing":
            eyebrow = _esc(s.get("eyebrow") or "THANK YOU · 结语与交流")
            stitle = _esc(s.get("title") or deck_title)
            ssub = _esc(s.get("subtitle") or "")
            takeaways = s.get("takeaways") or []
            qr_img = s.get("qr_image")
            foot_str = _esc(s.get("foot_point") or author or deck_title)

            meta_attrs, style_attr, cmp_cls = _slide_meta_attrs(s, "closing")
            if qr_img or takeaways:
                tk_rows = []
                for t_i, tk in enumerate(takeaways):
                    if isinstance(tk, dict):
                        tk_t = _esc(tk.get("title") or "")
                        tk_d = _esc(tk.get("desc") or "")
                        tk_rows.append(
                            f'<div style="font-size:14.5px;line-height:1.55;color:var(--hero-muted);">'
                            f'<strong style="color:var(--hero-ink);">0{t_i + 1} · {tk_t}</strong>：{tk_d}</div>'
                        )
                    else:
                        tk_rows.append(f'<div style="font-size:14.5px;line-height:1.55;color:var(--hero-muted);">{_esc(tk)}</div>')

                left_close = (
                    '<div style="display:flex;flex-direction:column;gap:20px;">'
                    + (f'<p style="font-size:19px;line-height:1.6;color:var(--hero-ink);font-weight:500;">{ssub}</p>' if ssub else "")
                    + (
                        f'<div style="border-left:2.5px solid var(--accent);padding-left:18px;display:flex;flex-direction:column;gap:12px;">{"".join(tk_rows)}</div>'
                        if tk_rows
                        else ""
                    )
                    + "</div>"
                )
                c_name = _esc(s.get("contact_name") or author)
                c_role = _esc(s.get("contact_role") or "")
                qr_cap = _esc(s.get("qr_caption") or "扫码添加微信直接交流")
                qr_tag = (
                    f'<img src="{_esc(qr_img)}" alt="二维码" style="width:188px;height:auto;margin:12px auto 10px;display:block;border-radius:6px;background:#FFF;padding:4px;"/>'
                    if qr_img
                    else ""
                )
                right_close = (
                    f'<div style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.16);border-radius:6px;padding:18px 22px;text-align:center;">'
                    f'<div style="font-size:19px;font-weight:700;color:var(--hero-ink);">{c_name}</div>'
                    + (f'<div style="font-size:14px;color:var(--hero-muted);margin-top:4px;">{c_role}</div>' if c_role else "")
                    + qr_tag
                    + f'<div style="font-size:13.5px;color:var(--hero-muted);">{qr_cap}</div></div>'
                )
                split_at = _grid_split_attrs(s)
                split_cs = _grid_split_css(s, "1.2fr 0.8fr")
                slide_els.append(
                    f'<section class="slide slide-dark{cmp_cls}{active_cls}" data-index="{idx}"{meta_attrs}{style_attr}>'
                    f'<div class="slide-head" style="border-bottom-color:rgba(255,255,255,0.15);">'
                    f'<div class="slide-eyebrow" style="color:var(--accent);">{eyebrow}</div>'
                    f'<h2 class="slide-title" style="color:var(--hero-ink);">{stitle}</h2></div>'
                    f'<div class="slide-body"><div{split_at} style="display:grid;{split_cs}gap:36px;align-items:center;">{left_close}{right_close}</div></div>'
                    f'<div class="slide-foot dark-foot"><span>{foot_str}</span><span class="pg">{pg_str}</span></div>'
                    "</section>"
                )
                continue

            pills = s.get("pills") or []
            pills_html = (
                '<div class="deck-pills">' + "".join(f'<span class="deck-pill">{_esc(p)}</span>' for p in pills) + "</div>"
                if pills
                else ""
            )
            slide_els.append(
                f'<section class="slide slide-dark{cmp_cls}{active_cls}" data-index="{idx}"{meta_attrs}{style_attr}>'
                f'<div class="cover-top"><span>{deck_title}</span><span class="hero-confidential">{confidentiality}</span></div>'
                f'<div class="cover-center"><div class="slide-eyebrow" style="color:var(--accent);">{eyebrow}</div>'
                f'<h1 class="cover-title">{stitle}</h1>'
                + (f'<p class="cover-sub">{ssub}</p>' if ssub else "")
                + pills_html
                + "</div>"
                f'<div class="slide-foot dark-foot"><span>{foot_str}</span><span class="pg">{pg_str}</span></div>'
                "</section>"
            )
            continue

        eyebrow = _esc(s.get("eyebrow") or "")
        stitle = _esc(s.get("title") or "")
        lead = _esc(s.get("lead") or s.get("subtitle") or "")

        head_border = ' style="border-bottom-color:rgba(255,255,255,0.15);"' if is_dark else ""
        eye_style = ' style="color:var(--accent);"' if is_dark else ""
        title_style = ' style="color:var(--hero-ink);"' if is_dark else ""
        lead_style = ' style="color:var(--hero-muted);"' if is_dark else ""

        pre_ht = ' data-hs-preline=""' if "\n" in str(s.get("title") or "") else ""
        pre_hl = ' data-hs-preline=""' if "\n" in str(s.get("lead") or s.get("subtitle") or "") else ""
        head_html = (
            f"<div class=\"slide-head\"{head_border}>"
            + (f"<div class=\"slide-eyebrow\"{eye_style}>{eyebrow}</div>" if eyebrow else "")
            + f"<h2 class=\"slide-title\"{pre_ht}{title_style}>{stitle}</h2>"
            + (f"<div class=\"slide-lead\"{pre_hl}{lead_style}>{lead}</div>" if lead else "")
            + "</div>"
        )

        body_parts = []
        if s.get("hero_quote"):
            q_eyebrow = _esc(s.get("quote_label") or "核心试金石")
            q_sub = _esc(s.get("hero_sub") or "")
            body_parts.append(
                f'<div style="border-left:4px solid var(--accent);padding:4px 0 4px 22px;margin-bottom:18px;">'
                f'<div style="font-size:15px;font-weight:700;color:var(--accent);letter-spacing:0.04em;margin-bottom:8px;">{q_eyebrow}</div>'
                f'<div style="font-size:34px;font-weight:700;line-height:1.3;color:{"var(--hero-ink)" if is_dark else "var(--ink)"};">{_esc(s["hero_quote"])}</div>'
                + (f'<div style="font-size:17px;color:{"var(--hero-muted)" if is_dark else "var(--ink-soft)"};margin-top:10px;line-height:1.55;">{q_sub}</div>' if q_sub else "")
                + "</div>"
            )

        if s.get("callout") and not s.get("callout_bottom"):
            body_parts.append(
                f'<div class="tldr" style="margin-bottom:11px;padding:9px 14px;">'
                f'<div class="tldr-body" style="font-size:14.5px;">{_esc(s["callout"])}</div></div>'
            )

        if s.get("metrics"):
            cols = min(max(len(s["metrics"]), 1), 4)
            m_cards = []
            for m in s["metrics"]:
                raw_tone = m.get("tone", "accent")
                delta = _esc(m.get("delta", ""))
                note = _esc(m.get("note", ""))
                delta_html = f'<span class="badge {_badge_class(raw_tone)}">{delta}</span>' if delta else ""
                note_html = f"<span>{note}</span>" if note else ""
                m_cards.append(
                    f'<div class="kpi-card{_kpi_tone_class(raw_tone)}" style="padding:11px 14px;">'
                    f'<div class="kpi-label">{_esc(m.get("label", ""))}</div>'
                    f'<div class="kpi-value" style="font-size:25px;">{_esc(m.get("value", ""))}</div>'
                    + (f'<div class="kpi-footer" style="margin-top:5px;">{delta_html}{note_html}</div>' if (delta or note) else "")
                    + "</div>"
                )
            body_parts.append(f'<div class="grid grid-{cols}" style="margin-bottom:11px;">{"".join(m_cards)}</div>')

        ch_spec = s.get("chart") or s.get("diagram")
        s_bullets = list(s.get("bullets") or [])
        s_cards = s.get("cards") or []
        cards_layout = str(s.get("cards_layout") or "")
        s_auto = data.get("auto_visual", True) is not False and (s.get("auto_visual", True) is not False)

        if not ch_spec and s_auto and s_bullets and not s_cards and not s.get("table"):
            auto_fl = auto_flow_from_bullets(s_bullets)
            if auto_fl:
                ch_spec = auto_fl
                s_bullets = []

        has_chart = bool(ch_spec)
        media_spec = s.get("media") or s.get("image")
        has_media = bool(media_spec)
        has_side = bool(s_bullets or s_cards)
        c_type = infer_chart_type(ch_spec) if has_chart else ""
        if c_type == "flow":
            standalone = not (has_side or has_media or s.get("table") or s.get("compact") or
                              s.get("metrics") or s.get("hero_quote"))
            ch_spec = dict(ch_spec, _projection=True, _standalone=standalone,
                           _guided=bool(s.get("callout") or ch_spec.get("title")))
        wide_diagram = has_chart and (c_type in WIDE_DIAGRAM_TYPES or bool(ch_spec.get("full_width")))

        if has_media and has_side and not has_chart:
            has_extra_v = bool(s.get("metrics") or s.get("callout") or s.get("table"))
            m_box = _render_media_frame(media_spec, s, max_h=300 if has_extra_v else 372)
            side_col = _render_side_column(s_cards, s_bullets, default_bullets_title=s.get("bullets_title") or "核心要点")
            split_at = _grid_split_attrs(s)
            if str(s.get("media_position") or "right").lower() == "left":
                split_cs = _grid_split_css(s, "1.14fr 0.86fr")
                body_parts.append(
                    f'<div{split_at} style="display:grid;{split_cs}gap:18px;align-items:center;">{m_box}{side_col}</div>'
                )
            else:
                split_cs = _grid_split_css(s, "0.86fr 1.14fr")
                body_parts.append(
                    f'<div{split_at} style="display:grid;{split_cs}gap:18px;align-items:center;">{side_col}{m_box}</div>'
                )
        elif has_chart and has_side and not wide_diagram:
            ch = ch_spec
            ct = (
                f'<div class="card-title"><span>{_esc(ch.get("title", ""))}</span>'
                + (f'<span style="font-size:12.5px;color:var(--muted);font-weight:400;">{_esc(ch.get("subtitle", ""))}</span>' if ch.get("subtitle") else "")
                + "</div>"
                if ch.get("title")
                else ""
            )
            chart_wrap = (
                render_chart(ch, palette)
                if c_type in ("review-slip", "slip")
                else f'<div class="card">{ct}{render_chart(ch, palette)}</div>'
            )
            side_col = _render_side_column(s_cards, s_bullets, default_bullets_title="核心解读")

            pair = ' class="studio-pair"' if data.get("design") and not s.get("chart_position") and not s.get("split_ratio") else ""
            split_at = _grid_split_attrs(s)
            if s.get("chart_position") == "right" or c_type in ("review-slip", "slip"):
                split_cs = _grid_split_css(s, "0.86fr 1.14fr")
                body_parts.append(
                    f'<div{split_at} style="display:grid;{split_cs}gap:16px;align-items:stretch;">{side_col}{chart_wrap}</div>'
                )
            else:
                split_cs = _grid_split_css(s, "1.18fr 1fr")
                body_parts.append(
                    f'<div{pair}{split_at} style="display:grid;{split_cs}gap:16px;align-items:start;">{chart_wrap}{side_col}</div>'
                )
        else:
            if s.get("cards_first") and s_cards:
                body_parts.append(f'<div style="margin-bottom:11px;">{_render_cards_grid(s_cards, cards_layout, dark_mode=is_dark, projected=True)}</div>')
                s_cards = []
            if has_chart:
                ch = ch_spec
                ct = (
                    f'<div class="card-title"><span>{_esc(ch.get("title", ""))}</span>'
                    + (f'<span style="font-size:12.5px;color:var(--muted);font-weight:400;">{_esc(ch.get("subtitle", ""))}</span>' if ch.get("subtitle") else "")
                    + "</div>"
                    if ch.get("title")
                    else ""
                )
                if c_type in ("checklist", "self-test", "review-slip", "slip"):
                    body_parts.append(render_chart(ch, palette))
                else:
                    body_parts.append(f'<div class="card" style="margin-bottom:{11 if (has_media or s_cards or s_bullets or s.get("table") or s.get("callout_bottom")) else 0}px;padding:13px 16px;">{ct}{render_chart(ch, palette)}</div>')
            if has_media:
                has_extra_v = bool(has_chart or s_cards or s_bullets or s.get("metrics") or s.get("callout") or s.get("table"))
                m_html = _render_media_frame(media_spec, s, max_h=270 if has_extra_v else 404)
                body_parts.append(f'<div style="margin-bottom:{11 if (s_cards or s_bullets) else 0}px;">{m_html}</div>')
            if s_cards:
                body_parts.append(_render_cards_grid(s_cards, cards_layout, dark_mode=is_dark, projected=True))
            if s_bullets:
                body_parts.append(
                    '<div class="card"><ul class="bullet-list">'
                    + "".join(f"<li>{_esc(b)}</li>" for b in s_bullets)
                    + "</ul></div>"
                )

        if s.get("table") and s["table"].get("columns") and s["table"].get("rows"):
            mt = "margin-top:11px;" if body_parts else ""
            body_parts.append(f'<div style="{mt}">{_render_data_table(s["table"]["columns"], s["table"]["rows"])}</div>')

        if s.get("callout") and s.get("callout_bottom"):
            body_parts.append(
                f'<div class="tldr" style="margin-top:11px;margin-bottom:0;padding:9px 14px;">'
                f'<div class="tldr-body" style="font-size:14.5px;">{_esc(s["callout"])}</div></div>'
            )

        foot_left = _esc(s.get("foot_point") or s.get("takeaway") or s.get("source") or f"{deck_title} · {confidentiality}")
        dark_cls = " slide-dark" if is_dark else ""
        dark_foot_cls = " dark-foot" if is_dark else ""
        body_html = "".join(body_parts)
        no_svg_html = re.sub(r"<svg[\s\S]*?</svg>", " ", body_html, flags=re.I)
        text_len = len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", no_svg_html)).strip())
        svg_cnt = len(re.findall(r"<svg\b", body_html, flags=re.I))
        media_cnt = len(re.findall(r'class="media-frame\b', body_html))
        tbl_cnt = len(re.findall(r"<table\b", body_html, flags=re.I))
        plain_len = text_len + svg_cnt * 220 + media_cnt * 320 + tbl_cnt * 240
        if s.get("compact"):
            stage_zoom = 1.0
        elif plain_len <= 150:
            stage_zoom = 1.22
        elif plain_len <= 380:
            stage_zoom = 1.15
        elif plain_len <= 600:
            stage_zoom = 1.06
        else:
            stage_zoom = 1.0
        meta_attrs, style_attr, cmp_cls = _slide_meta_attrs(s, layout, default_zoom=stage_zoom)
        slide_els.append(
            f'<section class="slide{dark_cls}{cmp_cls}{active_cls}" data-index="{idx}"{meta_attrs}{step_attr}{style_attr}>'
            f"{head_html}"
            f'<div class="slide-body">{body_html}</div>'
            f'<div class="slide-foot{dark_foot_cls}"><span style="font-weight:500;">{foot_left}</span><span class="pg">{pg_str}</span></div>'
            "</section>"
        )

    from ..photos import frame
    for i, item in enumerate(all_slides):
        if item.get("inset_photo"):
            if item.get("layout","content") not in ("content","dark","cover","closing") or item.get("photos"):
                raise ValueError("侧图仅用于普通封面、正文和结尾")
            photo=frame(item["inset_photo"],i,0,"split")
            markup=slide_els[i].replace('class="slide ', 'class="slide ph-side ',1)
            slide_els[i]=markup.rsplit("</section>",1)[0]+f'<div class="ph-gallery">{photo}</div></section>'
    if data.get("include_notes") is False:
        notes_list = [""] * total
    notes_json = _json.dumps(notes_list, ensure_ascii=False).replace("<", r"\u003c")
    times_json = _json.dumps(times_list, ensure_ascii=False).replace("<", r"\u003c")

    target_sec = _parse_duration(data.get("duration") or data.get("target_duration") or "")
    if target_sec <= 0:
        target_sec = sum(_parse_duration(t) for t in times_list)
    if target_sec <= 0:
        target_sec = 2700

    # Escape closing tags so embedded presenter HTML stays safely inside the outer <script>.
    presenter_html_json = _json.dumps(PRESENTER_VIEW_HTML, ensure_ascii=False).replace("</", "<\\/")

    if data.get("design_map"):
        for index, slide in enumerate(all_slides):
            layout = slide.get("layout", "content")
            if layout in _SEC_DIV_LAYOUTS:
                layout = "section"
            if layout in ("hero-metric","full-data"):
                layout = "data-hero"
            name = data["design_map"].get(layout, data.get("design"))
            if name:
                slide_els[index] = slide_els[index].replace('<section ', f'<section data-design="{_esc(name)}" ', 1)
    from ..editor_position import position_script
    return render_stage(slide_els, jump_items, notes_json, times_json, presenter_html_json, target_sec, total, data.get("start_view", "slides"), data.get("editable", True), data.get("include_notes") is not False, position_script(all_slides))
