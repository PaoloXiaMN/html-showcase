"""Deterministic run of show. No network calls or invented evidence."""
import re
from .studio import visual_review
from .projection import layout_advice
from .templates.slide_deck import _parse_duration

ARCS = {
    "keynote": ("开场问题", "核心观点", "现场证明", "行动邀请"),
    "consulting": ("核心结论", "问题诊断", "证据与方案", "实施安排"),
    "storytelling": ("情境", "冲突", "转折", "回到主题"),
    "workshop": ("学习目标", "方法示范", "参与练习", "复盘讨论"),
    "executive": ("决策问题", "关键依据", "方案权衡", "确认行动"),
}


def distribute(slides, seconds, fixed):
    """Keep explicit page timings. Apportion the remaining seconds by weight."""
    if type(seconds) is not int or seconds < 1:
        raise ValueError("duration_sec 必须为正整数")
    free = []
    remaining = seconds
    for i, slide in enumerate(slides):
        time = _parse_duration(slide.get("time", ""))
        if i in fixed:
            if not time:
                raise ValueError(f"第 {i+1} 页时长无效")
            remaining -= time
        else:
            weight = {"cover": 1, "section": 2, "data-hero": 3}.get(slide.get("layout"), 4)
            free.append((i, weight))
    if remaining < len(free) or (not free and remaining):
        raise ValueError("总时长与固定页时长冲突，请给每个未指定的页面至少留 1 秒")
    budget = remaining - len(free)
    total = sum(w for _, w in free)
    elapsed = 0
    for i, w in free:
        portion = (elapsed + w) * budget // total - elapsed * budget // total
        slides[i]["time"] = f"{1 + portion} 秒"
        elapsed += w


def outline_rows(text):
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("- ", "* ", "• ")) and rows:
            rows[-1].setdefault("bullets", []).append(line[2:].strip())
            continue
        heading, sep, detail = line.lstrip("# ").partition("：")
        row = {"title": heading if sep and heading and detail else line.lstrip("# ")}
        if sep and heading and detail:
            row["bullets"] = [detail]
        rows.append(row)
    return rows


def needs_source(slide):
    if str(slide.get("source") or "").strip():
        return False
    fields = ("title", "lead", "subtitle", "claim", "bullets", "cards", "callout", "hero_quote", "table")
    return slide.get("layout") in ("impact","comparison","insight") or any(slide.get(k) for k in ("metric", "metrics", "chart", "diagram")) or any(
        re.search(r"\d", str(slide.get(k, ""))) for k in fields)


def describe(deck):
    from .facts import resolve_facts
    deck, ledger = resolve_facts(deck)
    slides = deck["slides"]
    arc = ARCS.get(deck.get("style"), ARCS["keynote"])
    offset = int(not deck.get("omit_cover") and slides[0].get("layout") != "cover")
    at = _parse_duration(deck.get("cover_time", "")) if offset else 0
    rows, gaps, warnings = [], [], []
    tips = layout_advice(1, deck, "cover") if offset else []
    if offset:
        rows.append(dict(page=1, id=None, title=deck["title"], role="封面", layout="cover",
                         start_sec=0, seconds=at, notes=deck.get("cover_notes", "")))
    for i, slide in enumerate(slides):
        layout = slide.get("layout", "content")
        n = i + 1 + offset
        tips.extend(layout_advice(n, slide, layout))
        role = arc[min(3, max(0, (n - 2) * 3 // max(1, len(slides) + offset - 2)))]
        if layout == "cover":
            role = "封面"
        elif layout == "closing":
            role = arc[-1]
        seconds = _parse_duration(slide.get("time", ""))
        if not deck.get("source") and needs_source(slide):
            gaps.append(slide["id"])
        if not seconds:
            warnings.append(f"第 {n} 页未分配时长")
        rows.append(dict(page=n, id=slide["id"], title=slide.get("title", ""),
                         role=slide.get("role") or role, layout=layout, start_sec=at,
                         seconds=seconds, notes=slide.get("notes", "")))
        at += seconds
    target = _parse_duration(deck.get("duration", ""))
    if target and target != at:
        warnings.append(f"已分配 {at} 秒，与目标 {target} 秒不一致")
    visual = visual_review(slides, offset)
    for issue in visual["issues"]:
        pos = str(issue["page"]) if "page" in issue else f'{issue["start"]}–{issue["end"]}'
        warnings.append(f'第 {pos} 页：{issue["advice"]}')
    return dict(visual_review=visual, storyboard=rows, total_sec=at, needs_evidence=gaps, warnings=warnings, layout_tips=tips, facts_summary=ledger)
