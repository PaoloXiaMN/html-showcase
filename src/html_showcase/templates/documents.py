"""7 Document-style Consulting HTML Templates (brief, proposal, diagnostic, roadmap, comparison, dashboard, freeform)."""

from typing import Any, Dict

from ..charts import auto_chart_from_table, infer_chart_type, render_chart
from ..themes import resolve_theme
from ..utils import _esc
from .common import (
    _WIDE_DIAGRAM_TYPES,
    _badge_class,
    _render_actions_section,
    _render_data_table,
    _render_footer,
    _render_hero,
    _render_kpi_cards,
    _render_sections_list,
    _section_header,
)


def render_executive_brief(data: Dict[str, Any], theme_name: str) -> str:
    theme = resolve_theme(theme_name, data.get("brand_theme") or data.get("theme_overrides"))
    palette = theme["chart_palette"].split(",")
    parts = [_render_hero(data)]

    if data.get("summary"):
        label = _esc(data.get("summary_label") or "EXECUTIVE SUMMARY · 核心结论")
        parts.append(
            f'<div class="tldr"><div class="tldr-label">{label}</div>'
            f'<div class="tldr-body">{_esc(data["summary"])}</div></div>'
        )

    parts.append(_render_kpi_cards(data.get("metrics") or []))
    sec_html, next_idx = _render_sections_list(
        data.get("sections") or [], palette, data.get("auto_visual", True) is not False
    )
    parts.append(sec_html)
    parts.append(_render_actions_section(data.get("actions") or [], next_idx))
    parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'


def render_client_proposal(data: Dict[str, Any], theme_name: str) -> str:
    theme = resolve_theme(theme_name, data.get("brand_theme") or data.get("theme_overrides"))
    palette = theme["chart_palette"].split(",")
    parts = [_render_hero(data, default_conf="CLIENT PROPOSAL · 客户专属方案")]

    vp = data.get("value_proposition") or data.get("summary")
    if vp:
        parts.append(
            '<div class="tldr"><div class="tldr-label">VALUE PROPOSITION · 核心价值承诺</div>'
            f'<div class="tldr-body">{_esc(vp)}</div></div>'
        )

    parts.append(_render_kpi_cards(data.get("metrics") or data.get("outcomes") or []))

    sec_html, next_idx = _render_sections_list(
        data.get("sections") or [], palette, data.get("auto_visual", True) is not False
    )
    parts.append(sec_html)

    coop = data.get("cooperation") or {}
    if coop.get("client_items") or coop.get("provider_items"):
        c_list = "".join(f"<li>{_esc(x)}</li>" for x in (coop.get("client_items") or []))
        p_list = "".join(f"<li>{_esc(x)}</li>" for x in (coop.get("provider_items") or []))
        parts.append(
            '<section class="section">'
            + _section_header(next_idx, "双方协同分工与启动边界", "清晰界定交付物与配合前提")
            + '<div class="grid grid-2">'
            f'<div class="card card-highlight"><div class="card-title"><span>{_esc(coop.get("provider_title") or "我方交付承诺")}</span>'
            '<span class="badge badge-accent">交付方</span></div>'
            f'<ul class="bullet-list">{p_list}</ul></div>'
            f'<div class="card"><div class="card-title"><span>{_esc(coop.get("client_title") or "客户配合与环境准备")}</span>'
            '<span class="badge badge-neutral">客户方</span></div>'
            f'<ul class="bullet-list">{c_list}</ul></div>'
            "</div></section>"
        )
        next_idx += 1

    parts.append(_render_actions_section(data.get("actions") or [], next_idx, title="近期启动里程碑"))
    parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'


def render_diagnostic_report(data: Dict[str, Any], theme_name: str) -> str:
    theme = resolve_theme(theme_name, data.get("brand_theme") or data.get("theme_overrides"))
    palette = theme["chart_palette"].split(",")
    parts = [_render_hero(data, default_conf="DIAGNOSTIC ASSESSMENT · 诊断评估报告")]

    score = data.get("score")
    grade = _esc(data.get("grade") or "具备速赢落地条件")
    verdict = _esc(data.get("verdict") or data.get("summary") or "")
    if score is not None or verdict:
        score_box = (
            f'<div style="flex-shrink:0;text-align:center;padding-right:20px;border-right:1px solid var(--border);">'
            f'<div style="font-size:12.5px;font-weight:700;color:var(--muted);letter-spacing:0.06em;">综合就绪度评分</div>'
            f'<div class="kpi-value" style="font-size:36px;color:var(--accent-ink);margin:2px 0;">{_esc(score)}</div>'
            f'<span class="badge badge-accent">{grade}</span></div>'
            if score is not None
            else ""
        )
        parts.append(
            f'<div class="card card-highlight" style="display:flex;align-items:center;gap:20px;margin-bottom:20px;">'
            f"{score_box}"
            f'<div style="flex:1;"><div class="tldr-label">DIAGNOSTIC VERDICT · 核心诊断结论</div>'
            f'<div class="tldr-body">{verdict}</div></div></div>'
        )

    parts.append(_render_kpi_cards(data.get("metrics") or []))

    sec_idx = 1
    findings = data.get("findings") or []
    if findings:
        f_cards = []
        sev_labels = {"high": "高优阻塞", "danger": "高优阻塞", "medium": "中度摩擦", "warn": "中度摩擦", "low": "基础优化"}
        for fd in findings:
            sev = (fd.get("severity") or "medium").lower()
            b_cls = _badge_class(sev)
            b_txt = _esc(fd.get("badge") or sev_labels.get(sev, "待改进"))
            impact = fd.get("impact")
            rx = fd.get("prescription") or fd.get("action")
            f_cards.append(
                f'<div class="card">'
                f'<div class="card-title"><span>{_esc(fd.get("title", ""))}</span><span class="badge {b_cls}">{b_txt}</span></div>'
                + (f'<div class="card-body" style="margin-bottom:8px;"><strong>现状影响：</strong>{_esc(impact)}</div>' if impact else "")
                + (
                    f'<div style="font-size:13.5px;padding:7px 10px;border-radius:4px;background:var(--accent-soft);color:var(--ink);">'
                    f'<strong style="color:var(--accent-ink);">处方建议：</strong>{_esc(rx)}</div>'
                    if rx
                    else ""
                )
                + "</div>"
            )
        cols = 2 if len(f_cards) >= 2 else 1
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "核心卡点诊断与处方清单", "按业务损耗严重度排序")
            + f'<div class="grid grid-{cols}">{"".join(f_cards)}</div></section>'
        )
        sec_idx += 1

    sec_html, next_idx = _render_sections_list(
        data.get("sections") or [], palette, data.get("auto_visual", True) is not False, start_idx=sec_idx
    )
    parts.append(sec_html)
    parts.append(_render_actions_section(data.get("actions") or [], next_idx, title="建议速赢切入行动"))
    parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'


def render_roadmap_blueprint(data: Dict[str, Any], theme_name: str) -> str:
    theme = resolve_theme(theme_name, data.get("brand_theme") or data.get("theme_overrides"))
    palette = theme["chart_palette"].split(",")
    parts = [_render_hero(data, default_conf="DELIVERY BLUEPRINT · 实施作战蓝图")]

    if data.get("summary"):
        parts.append(
            '<div class="tldr"><div class="tldr-label">DELIVERY OBJECTIVE · 总体交付目标与验收原则</div>'
            f'<div class="tldr-body">{_esc(data["summary"])}</div></div>'
        )

    sec_idx = 1
    gates = data.get("gates") or []
    if gates:
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "阶段门禁与验收判据（Stage-Gates）", "达标后进入下一阶段")
            + f'<div class="card">{render_chart({"type": "flow", "steps": gates}, palette)}</div></section>'
        )
        sec_idx += 1

    if data.get("gantt"):
        g_spec = dict(data["gantt"])
        g_spec["type"] = "gantt"
        gt_title = g_spec.get("title") or "项目里程碑甘特排期"
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, gt_title, g_spec.get("subtitle") or "")
            + f'<div class="card">{render_chart(g_spec, palette)}</div></section>'
        )
        sec_idx += 1

    sec_html, next_idx = _render_sections_list(
        data.get("sections") or [], palette, data.get("auto_visual", True) is not False, start_idx=sec_idx
    )
    parts.append(sec_html)

    risks = data.get("risks") or []
    if risks:
        r_rows = [
            [
                r.get("risk", ""),
                r.get("trigger", "-"),
                r.get("mitigation", ""),
                r.get("owner", "-"),
            ]
            for r in risks
        ]
        parts.append(
            '<section class="section">'
            + _section_header(next_idx, "交付风险预案与安全护栏")
            + _render_data_table(["关键风险项", "预警触发信号", "应对与兜底机制", "责任方"], r_rows)
            + "</section>"
        )
        next_idx += 1

    parts.append(_render_actions_section(data.get("actions") or [], next_idx))
    parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'


def render_comparison_matrix(data: Dict[str, Any], theme_name: str) -> str:
    theme = resolve_theme(theme_name, data.get("brand_theme") or data.get("theme_overrides"))
    palette = theme["chart_palette"].split(",")
    parts = [_render_hero(data)]

    recommendation = data.get("recommendation")
    if recommendation:
        parts.append(
            '<div class="tldr"><div class="tldr-label">DECISION RECOMMENDATION · 推荐决策</div>'
            f'<div class="tldr-body">{_esc(recommendation)}</div></div>'
        )

    options = data.get("options") or []
    criteria = data.get("criteria") or []
    sec_idx = 1

    if options and criteria:
        ths = ["<th>评估维度 / 权重</th>"]
        for opt in options:
            hl = " col-highlight" if opt.get("recommended") else ""
            rec_tag = ' <span class="badge badge-accent">推荐</span>' if opt.get("recommended") else ""
            ths.append(f'<th class="{hl.strip()}">{_esc(opt.get("name", ""))}{rec_tag}</th>')

        trs = []
        for row in criteria:
            dim = _esc(row.get("dimension", ""))
            weight = row.get("weight")
            dim_cell = f"<strong>{dim}</strong>" + (
                f'<span style="display:inline-block;margin-left:6px;font-size:12.5px;color:var(--muted);font-family:var(--font-num);">({ _esc(weight) })</span>'
                if weight
                else ""
            )
            tds = [f"<td>{dim_cell}</td>"]
            values = row.get("values") or {}
            for opt in options:
                key = opt.get("id") or opt.get("name", "")
                hl = ' class="col-highlight"' if opt.get("recommended") else ""
                val = values.get(key, "-")
                tds.append(f"<td{hl}>{_esc(val)}</td>")
            trs.append(f"<tr>{''.join(tds)}</tr>")

        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "多维度量化对比矩阵", "高亮列为首选推荐路线")
            + '<div class="table-wrap"><table>'
            f"<thead><tr>{''.join(ths)}</tr></thead>"
            f"<tbody>{''.join(trs)}</tbody></table></div></section>"
        )
        sec_idx += 1

    if data.get("chart") or data.get("diagram"):
        ch = data.get("chart") or data.get("diagram")
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, ch.get("title") or "多维能力对标")
            + f'<div class="card">{render_chart(ch, palette)}</div></section>'
        )
        sec_idx += 1

    if options:
        cols = min(max(len(options), 1), 3)
        cards = []
        for opt in options:
            hl = " card-highlight" if opt.get("recommended") else ""
            badge_text = "首选推荐" if opt.get("recommended") else (opt.get("badge") or "备选方案")
            badge_tone = "badge-accent" if opt.get("recommended") else "badge-neutral"
            pros = opt.get("pros") or []
            cons = opt.get("cons") or []
            cost = opt.get("cost")
            summary = opt.get("summary")

            inner = []
            if summary:
                inner.append(f'<div class="card-body" style="margin-bottom:10px;">{_esc(summary)}</div>')
            if cost:
                inner.append(
                    f'<div style="font-size:13.5px;padding:8px 10px;border-radius:4px;background:var(--surface-alt);border-left:2.5px solid var(--warn);margin-bottom:10px;">'
                    f'<strong>核心代价：</strong>{_esc(cost)}</div>'
                )
            if pros:
                inner.append(
                    '<div style="font-size:12.5px;font-weight:700;color:var(--success);margin-bottom:4px;letter-spacing:0.04em;">核心优势</div>'
                    '<ul class="bullet-list" style="margin-bottom:10px;">'
                    + "".join(f"<li>{_esc(p)}</li>" for p in pros)
                    + "</ul>"
                )
            if cons:
                inner.append(
                    '<div style="font-size:12.5px;font-weight:700;color:var(--danger);margin-bottom:4px;letter-spacing:0.04em;">边界与风险</div>'
                    '<ul class="bullet-list">'
                    + "".join(f"<li>{_esc(c)}</li>" for c in cons)
                    + "</ul>"
                )

            cards.append(
                f'<div class="card{hl}">'
                f'<div class="card-title"><span>{_esc(opt.get("name", ""))}</span>'
                f'<span class="badge {badge_tone}">{_esc(badge_text)}</span></div>'
                f'{"".join(inner)}</div>'
            )

        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "各方案收益与代价拆解（Trade-offs）")
            + f'<div class="grid grid-{cols}">{"".join(cards)}</div></section>'
        )
        sec_idx += 1

    decision_notes = data.get("decision_notes") or []
    if decision_notes:
        items = "".join(f"<li>{_esc(n)}</li>" for n in decision_notes)
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "拍板前提与风控底线")
            + f'<div class="card"><ul class="bullet-list">{items}</ul></div></section>'
        )

    parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'


def render_kpi_dashboard(data: Dict[str, Any], theme_name: str) -> str:
    theme = resolve_theme(theme_name, data.get("brand_theme") or data.get("theme_overrides"))
    palette = theme["chart_palette"].split(",")
    parts = [_render_hero(data)]

    if data.get("summary"):
        parts.append(
            '<div class="tldr"><div class="tldr-label">KEY OBSERVATION · 经营核心观察</div>'
            f'<div class="tldr-body">{_esc(data["summary"])}</div></div>'
        )

    parts.append(_render_kpi_cards(data.get("kpis") or data.get("metrics") or []))

    sec_idx = 1
    charts = list(data.get("charts") or [])
    table = data.get("table")
    if not charts and data.get("auto_visual", True) is not False and table and table.get("columns") and table.get("rows"):
        auto_ch = auto_chart_from_table(table["columns"], table["rows"], title=table.get("chart_title") or "")
        if auto_ch:
            charts.append(auto_ch)

    if charts:
        cols = 2 if len(charts) >= 2 else 1
        chart_cards = []
        for ch in charts:
            title = _esc(ch.get("title", "数据图表"))
            subtitle = _esc(ch.get("subtitle", ""))
            is_wide = bool(ch.get("full_width")) or infer_chart_type(ch) in _WIDE_DIAGRAM_TYPES
            span = ' style="grid-column: 1 / -1;"' if is_wide else ""
            sub_html = f'<span style="font-size:13px;color:var(--muted);font-weight:400;">{subtitle}</span>' if subtitle else ""
            svg = render_chart(ch, palette)
            chart_cards.append(
                f'<div class="card"{span}><div class="card-title"><span>{title}</span>{sub_html}</div>{svg}</div>'
            )
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "核心趋势与结构拆解")
            + f'<div class="grid grid-{cols}">{"".join(chart_cards)}</div></section>'
        )
        sec_idx += 1

    if table and table.get("columns") and table.get("rows"):
        t_title = table.get("title", "核心经营明细")
        t_sub = table.get("subtitle", "")
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, t_title, t_sub)
            + _render_data_table(table["columns"], table["rows"])
            + "</section>"
        )
        sec_idx += 1

    insights = data.get("insights") or []
    if insights:
        items = "".join(f"<li>{_esc(i)}</li>" for i in insights)
        parts.append(
            '<section class="section">'
            + _section_header(sec_idx, "管理层洞察与纠偏动作")
            + f'<div class="card"><ul class="bullet-list">{items}</ul></div></section>'
        )

    parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'


def render_freeform(data: Dict[str, Any], theme_name: str) -> str:
    parts = []
    if data.get("title") and not data.get("omit_hero"):
        parts.append(_render_hero(data))
    raw_body = data.get("html") or ""
    parts.append(f'<section class="section">{raw_body}</section>')
    if not data.get("omit_footer"):
        parts.append(_render_footer(data))
    return f'<main class="page">{"".join(parts)}</main>'
