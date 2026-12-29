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


BUSINESS = {
    "pain": "客户当前最想解决的问题是什么？",
    "decision": "由谁拍板，需要本次会议批准什么？",
    "baseline": "当前成本、耗时或错误率是多少，统计口径是什么？",
    "evidence": "哪些改善已有实测依据，哪些只是预测？",
    "alternative": "与现有方案相比，优势在哪里？客户最担心什么？",
    "assets": "有哪些可公开的产品截图、架构图或品牌素材？",
    "messages": "希望听众记住哪三个观点？",
}
QUESTIONS.update({key:(prompt,["待补充"]) for key,prompt in BUSINESS.items()})


def business(brief):
    return brief.get("style") in ("consulting","executive") or bool(re.search("工业|制造|融资|投资人|投资者|投标|技术评审|工程部署|产品首发|客户|企业|商业|销售|采购|路演|董事会|科技|产品发布|解决方案|投研|架构|商务", " ".join(
        str(brief.get(key,"")) for key in ("title","goal","audience","visual","scene"))))


def questions(state):
    brief = state["brief"]
    if state["mode"] in ("quick", "autonomous"):
        return []
    keys = ("visual", "outputs", "boundary") if state["mode"] == "design" else [
        key for key in QUESTIONS if key not in BUSINESS]
    if state["mode"]=="consultant" and business(brief):
        keys = "goal audience minutes pain decision baseline evidence alternative materials boundary assets messages visual editing outputs".split()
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
    text = str(brief.get("visual") or "")+" "+str(brief.get("title") or "")
    for cue,name in [("人文","warm-human"),("东方","chinese-modern"),("杂志","editorial-magazine")]:
        if cue in str(brief.get("visual") or ""):
            return [name,"executive-tech","product-keynote"]
    if business(brief):
        first = next((name for cue,name in [
            ("架构|工程|部署|技术评审","engineering-blueprint"),("发布|新品|首发","product-keynote"),
            ("投研|分析|数据","strategic-analytics"),("智能科技|AI 创新","ai-intelligence")
        ] if re.search(cue,text)), "executive-tech")
        return list(dict.fromkeys([first,"executive-tech","product-keynote","ai-intelligence"]))[:3]
    options = ["strategy-consulting", "product-launch", "chinese-modern"]
    for cue, name in [("人文", "warm-human"), ("极简", "executive-minimal"), ("科技", "product-launch"),
                      ("东方", "chinese-modern"), ("数据", "data-story"), ("杂志", "editorial-magazine")]:
        if cue in text:
            return list(dict.fromkeys([name] + options))[:3]
    return options


def business_default(deck, brief=None):
    """Choose a preset only for unstyled business decks."""
    if any(deck.get(k) for k in ("design","design_map","brand_theme","theme_overrides","theme","_showcase","typography")):
        return deck
    context={**deck, **(brief or {})}
    if not business(context):
        return deck
    return dict(deck,design=directions(context)[0])


def pages(deck):
    if cover_offset(deck):
        yield dict(layout="cover", title=deck["title"], notes=deck.get("cover_notes", ""))
    yield from deck["slides"]


def storyboard(deck):
    from .facts import resolve_facts
    rows = describe(deck)["storyboard"]
    deck, _ = resolve_facts(deck)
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
                if field in ("text", "data") and k in ("block_offsets","cover_offsets","composition","photos","image_brief","cover_inset","inset_photo"):
                    continue
                if field == "data" and k in ("design","design_map","time","duration","layout","style","start_view","wrap","rationale","transition",
                                             "zoom","title_px","split_ratio","swap_cols","compact","cards_layout","media_position","chart_position","dark","light"):
                    continue
                name = path+"/"+k
                group = ("notes" if k in ("notes","cover_notes") else
                         "brand" if k in ("typography","brand_theme","theme_overrides","logo","cover_logo","client_logo","brand_color","extra_css","theme") else
                         "data" if k in ("facts","cost","benefit","calculate","source","sources","metric","metrics","chart","diagram","table","value","unit","delta","support","hero_metric","evidence") else None)
                if group == field:
                    result[name] = v
                elif field == "text" and group not in ("brand","notes") and k not in (
                        "layout","design","design_map","style","time","duration","start_view","cards_layout",
                        "chart_position","media_position","zoom","title_px","split_ratio","swap_cols","compact","dark","light",
                        "tone","signal","icon","wrap","color","role","transition","rationale"):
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
    from .facts import resolve_facts
    old_view, _ = resolve_facts(before)
    new_view, _ = resolve_facts(after)
    diff = [k for k in groups if snapshot(before,k) != snapshot(after,k)
            or snapshot(old_view,k) != snapshot(new_view,k)]
    old = {s["id"]:s for s in before["slides"]}
    new = {s["id"]:s for s in after["slides"]}
    rendered_old = {s["id"]:s for s in old_view["slides"]}
    rendered_new = {s["id"]:s for s in new_view["slides"]}
    return dict(changed=diff, violations=[k for k in locks if k in diff],
                pages=sorted(k for k in old.keys() | new.keys() if old.get(k)!=new.get(k) or rendered_old.get(k)!=rendered_new.get(k)),
                global_fields=sorted(k for k in before.keys() | after.keys()
                                     if k!="slides" and before.get(k)!=after.get(k)))


def report(deck, brief, comments):
    from .facts import facts_report, resolve_facts
    resolved_deck, ledger = resolve_facts(deck)
    review = describe(deck)
    titles = [s.get("title","").strip() for s in pages(resolved_deck)]
    gaps = review["needs_evidence"]
    seconds = review["total_sec"]
    return {
        "content": {"重复标题": sorted({t for t in titles if t and titles.count(t)>1}),
                    "缺少标题": [i for i,t in enumerate(titles,1) if not t], "目标": brief.get("goal","待确认")},
        "visual": {"结构提醒": review["visual_review"]["issues"], "版式建议": review["layout_tips"]},
        "data": {"待补依据的页面ID": gaps, "证据账本": ledger, "事实核验": "仅检查来源标注，未自动核实原始数据"},
        "coach": {"分配秒数": seconds, "目标秒数": int(brief.get("minutes",0))*60,
                  "未写讲稿": [i for i,s in enumerate(pages(resolved_deck),1) if not s.get("notes")],
                  "提醒": review["warnings"]},
        "host_comments": deepcopy(comments),
    }
