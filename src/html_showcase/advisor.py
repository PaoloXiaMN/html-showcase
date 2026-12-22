"""Host-neutral interview, narrative suggestions and source-level checks."""
import re
from copy import deepcopy

from .decks import cover_offset
from .story import describe

MODES = ("consultant", "quick", "design", "autonomous")
STAGES = ("outline", "design", "final")
LOCKS = ("text", "data", "order", "brand", "notes")
QUESTIONS = {
    "goal": ("听众离场后，你最希望他们做什么？", ["确定下一步行动", "建立认知", "批准方案", "掌握方法"]),
    "audience": ("谁会听这场演示？", ["业务管理者", "客户决策者", "技术团队", "混合听众"]),
    "minutes": ("现场可用多少分钟？", [20, 10, 30, 45, 60]),
    "editing": ("原稿允许改到什么程度？", ["保留原文", "轻度润色", "专业重构", "深度共创", "自主创作"]),
    "materials": ("有什么材料可作为依据？", ["仅用提供的资料", "另补资料", "允许外部研究"]),
    "boundary": ("哪些内容可以对外展示？", ["对外稿仅使用已确认的公开信息", "内部使用", "另列保密范围"]),
    "visual": ("希望现场给人怎样的感觉？", ["专业克制", "科技发布", "温暖人文", "东方留白"]),
    "outputs": ("需要哪些交付物？", ["全套", "仅客户版", "仅演讲版", "双版 HTML"]),
}
ARCS = {
    "金字塔": ("executive", "结论、关键依据、待决策事项"),
    "SCQA": ("consulting", "情境、冲突、问题、答案"),
    "WHY–HOW–WHAT": ("keynote", "动机、实现路径、具体成果"),
    "痛点与价值": ("consulting", "客户痛点、解决方案、可验证价值"),
    "趋势与行动": ("keynote", "趋势、洞察、行动"),
    "故事与启示": ("storytelling", "故事、冲突、转折、启示"),
    "变革路径": ("storytelling", "现状、目标、过渡路径"),
    "学习闭环": ("workshop", "认知、方法、练习、复盘"),
}


def questions(state):
    brief = state["brief"]
    if state["mode"] in ("quick", "autonomous"):
        return []
    keys = ("visual", "outputs", "boundary") if state["mode"] == "design" else QUESTIONS
    pending = []
    for key in keys:
        if brief.get(key) or key in state["skipped"]:
            continue
        prompt, options = QUESTIONS[key]
        pick = 0
        if key == "visual" and "发布" in str(brief):
            pick = 1
        if key == "goal" and "培训" in str(brief):
            pick = 3
        pending.append(dict(key=key, question=prompt, options=options, recommended=options[pick]))
    return pending[:3]


def narrative(brief):
    text = " ".join(str(brief.get(k, "")) for k in ("title", "goal", "audience"))
    for pattern, key, reason in [
        ("培训|练习|掌握|课堂", "学习闭环", "给现场练习和反馈留时间"),
        ("变革|转型", "变革路径", "先明确现状与目标的差距"),
        ("批准|决策|董事会|汇报", "金字塔", "先说清需要听众做的决定"),
        ("客户|销售|采购", "痛点与价值", "从客户要解决的问题展开"),
        ("故事|经历", "故事与启示", "用转折引出观点"),
        ("战略|发布", "WHY–HOW–WHAT", "先解释动机，再展示成果"),
        ("行业|趋势", "趋势与行动", "把行业变化落到具体行动"),
        (".*", "SCQA", "以一个明确问题组织材料"),
    ]:
        if re.search(pattern, text):
            return dict(name=key, style=ARCS[key][0], structure=ARCS[key][1],
                        reason=reason, alternatives=list(ARCS))


def directions(brief):
    text = str(brief.get("visual") or brief.get("title"))
    options = ["strategy-consulting", "product-launch", "chinese-modern"]
    for cue, name in [("人文", "warm-human"), ("极简", "executive-minimal"), ("科技", "product-launch"),
                      ("东方", "chinese-modern"), ("数据", "data-story"), ("杂志", "editorial-magazine")]:
        if cue in text:
            return list(dict.fromkeys([name] + options))[:3]
    return options


def pages(deck):
    if cover_offset(deck):
        yield dict(layout="cover", title=deck["title"], notes=deck.get("cover_notes", ""))
    yield from deck["slides"]


def storyboard(deck):
    rows = describe(deck)["storyboard"]
    lines = ["# 逐页分镜"]
    for i, (row, slide) in enumerate(zip(rows, pages(deck))):
        nxt = rows[i+1]["title"] if i+1 < len(rows) else "收束与行动"
        lines.extend(["", f'## {i+1}. {row["title"]} · {row["seconds"]} 秒',
                      f'- 目的　{slide.get("claim") or row["role"]}',
                      f'- 版式　{row["layout"]} · {slide.get("rationale") or row["role"]}',
                      f'- 素材与依据　{slide.get("source") or deck.get("source") or "未标注"}',
                      f'- 讲稿　{row["notes"] or "待补"}',
                      f'- 过渡　{slide.get("transition") or nxt}'])
    return "\n".join(lines)


def snapshot(deck, field):
    if field == "order":
        return [s["id"] for s in deck["slides"]], cover_offset(deck)
    if field.startswith("page:"):
        key = field[5:]
        return next((s for s in deck["slides"] if s["id"] == key), None)
    def extract(obj, path=""):
        result = {}
        if isinstance(obj, list):
            for i, el in enumerate(obj):
                result.update(extract(el, path+"/"+str(i)))
        elif isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("id", "_showcase"):
                    continue
                if field == "data" and k in ("design","design_map","time","duration","layout","style","start_view","wrap","rationale","transition"):
                    continue
                name = path+"/"+k
                group = ("notes" if k in ("notes","cover_notes") else
                         "brand" if k in ("typography","brand_theme","theme_overrides","logo","cover_logo","client_logo","brand_color","extra_css","theme") else
                         "data" if k in ("source","sources","metric","metrics","chart","diagram","table","value","unit","delta","support","hero_metric","evidence") else None)
                if group == field:
                    result[name] = v
                elif field == "text" and group not in ("brand","notes") and k not in (
                        "layout","design","design_map","style","time","duration","start_view","cards_layout",
                        "chart_position","tone","signal","icon","wrap","color","role","transition","rationale"):
                    result.update(extract(v, name))
                elif not group and field != "text":
                    result.update(extract(v, name))
        elif field == "text" and isinstance(obj, str):
            result[path] = obj
        elif field == "data" and isinstance(obj,str):
            numbers = re.findall(r"[+-]?\d+(?:[.,]\d+)*[%％]?",obj)
            if numbers:
                result[path] = numbers
        elif field == "data" and type(obj) in (int, float):
            result[path] = obj
        return result
    root = {k:v for k,v in deck.items() if k!="slides"}
    values = {s["id"]: extract(s) for s in deck["slides"]}
    if field == "brand":
        values = {k:v for k,v in values.items() if v}
    if field=="brand":
        return extract(root), values, deck.get("design"), deck.get("design_map",{}), deck.get("_showcase",{}).get("theme")
    return extract(root), values


def changes(before, after, locks):
    groups = list(dict.fromkeys(list(LOCKS)+locks))
    diff = [k for k in groups if snapshot(before,k) != snapshot(after,k)]
    old = {s["id"]:s for s in before["slides"]}
    new = {s["id"]:s for s in after["slides"]}
    return dict(changed=diff, violations=[k for k in locks if k in diff],
                pages=sorted(k for k in old.keys() | new.keys() if old.get(k)!=new.get(k)),
                global_fields=sorted(k for k in before.keys() | after.keys()
                                     if k!="slides" and before.get(k)!=after.get(k)))


def report(deck, brief, comments):
    review = describe(deck)
    titles = [s.get("title","").strip() for s in pages(deck)]
    gaps = review["needs_evidence"]
    seconds = review["total_sec"]
    return {
        "content": {"重复标题": sorted({t for t in titles if t and titles.count(t)>1}),
                    "缺少标题": [i for i,t in enumerate(titles,1) if not t], "目标": brief.get("goal","待确认")},
        "visual": {"结构提醒": review["visual_review"]["issues"], "版式建议": review["layout_tips"]},
        "data": {"待补依据的页面ID": gaps, "事实核验": "仅检查来源标注，未自动核实原始数据"},
        "coach": {"分配秒数": seconds, "目标秒数": int(brief.get("minutes",0))*60,
                  "未写讲稿": [i for i,s in enumerate(pages(deck),1) if not s.get("notes")],
                  "提醒": review["warnings"]},
        "host_comments": deepcopy(comments),
    }
