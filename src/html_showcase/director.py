"""Local rehearsal and business review. Human/model judgements must be supplied."""
import re
from copy import deepcopy
from html import escape
from pathlib import Path
from uuid import uuid4

from .advisor import changes, pages
from .decks import operate
from .designs import DESIGNS
from .story import needs_source
from .templates.slide_deck import _parse_duration

WEIGHTS = {"商业逻辑":25,"视觉专业度":20,"信息层级":15,"数据可信度":15,
           "科技视觉":10,"叙事节奏":10,"品牌一致性":5}
SCOPES = ["light","visual","business","full"]
QUESTIONS = [
    ("CEO","decision","今天需要我批准什么，范围多大？","明确决策范围和授权上限","决策清单"),
    ("CEO","thesis","这项投入优先解决哪项业务问题？","提供战略目标和现状差距","目标与优先级"),
    ("CFO","impact","收益怎么算，哪些可以转化为现金？","补充业务量、单位成本和兑现条件","收益测算表"),
    ("CFO","comparison","改善目标能否复现？","提供同口径对照样本及统计期间","基线与目标"),
    ("CIO","stack","哪些数据会离开现有环境？","请信息部门确认数据流和权限矩阵","部署边界"),
    ("CIO","process","系统中断时如何回退？","补充人工接管和恢复演练记录","回退预案"),
    ("业务负责人","workspace","谁负责处理例外？","明确责任人、处理时限和升级路径","例外处置"),
    ("业务负责人","milestones","试点结束如何验收？","列出推广、暂停和退出条件","验收表"),
    ("采购负责人","impact","总成本包含哪些费用？","提供报价明细、运维与退出费用","采购成本拆分"),
    ("法务与合规","decision","遇到高风险异常怎么办？","说明暂停条件、授权和留痕要求","风险控制表")
]


def inspect(deck, brief):
    from .facts import resolve_facts
    resolved_deck, ledger = resolve_facts(deck)
    slides=list(pages(resolved_deck))
    findings=[]
    def flag(issue, fix):
        findings.append(dict(page=i,issue=issue,fix=fix))
    i = 1
    if ledger["needs_review"]:
        flag("变更后的数据需复核出处", "请复核：" + "、".join(ledger["needs_review"]))
    if ledger["pending"]:
        flag("证据账本含待核实条目","定稿前请核实并补齐 facts 条目：" + "、".join(ledger["pending"]))
    if ledger["missing_source"]:
        flag("证据账本条目缺少出处","请为以下 facts 条目补充 source 来源：" + "、".join(ledger["missing_source"]))
    for i,s in enumerate(slides,1):
        layout=s.get("layout")
        evidence=" ".join(str(s.get(k,"")) for k in ("source","subtitle","caption","title","lead","items"))
        if layout not in ("decision","milestones") and needs_source(s) and not deck.get("source"):
            flag("量化结论缺少来源","注明数据来源、期间和统计口径，区分目标与实测。")
        if layout=="insight" and not re.search("样本|样本量|统计期|[0-9]+份|[0-9]+年[0-9]+月",evidence):
            flag("样本范围不明","补充样本数量、时间窗口和排除条件。")
        if layout=="comparison" and re.search("目标|预计",evidence) and not s.get("assumptions") and not re.search("分解|拆解|分项", evidence):
            flag("目标缺少实现路径","逐项拆解时间或成本变化，说明验证方法。")
        if s.get("calculate")=="roi" and not s.get("assumptions") and not re.search("份.*[×*]|[×*].*份",evidence):
            flag("收益假设需要推导","列出年业务量 × 单次节约 × 单位成本，区分释放工时和现金节省。")
        if layout=="stack" and not s.get("business_value") and not re.search("减少|降低|节约|节省|避免",evidence):
            flag("架构价值待核对","讲清每层如何影响效率、风险或客户现有系统。")
        if layout=="decision" and not re.search("推广条件|通过率|验收标准|达到.*推广",evidence):
            flag("待明确正向验收条件","同时写出扩大试点的门槛和暂停条件。")
    if slides[-1].get("layout") not in ("decision","closing") and not re.search("行动|批准|下一步|试点",str(slides[-1].get("title"))):
        flag("收尾未识别到行动请求","明确谁在什么时间做什么，并对照目标 "+str(brief.get("goal","待确认")))
    return findings


def defense(slides):
    result=[]
    for role,layout,q,gap,backup in QUESTIONS:
        match=next(((i,s) for i,s in enumerate(slides,1) if s.get("layout")==layout),None)
        i,s=match or (None,{})
        answer="现有资料不足，待确认。请"+gap+"。"
        if match:
            answer="按当前提案，"+"　".join(str(s[k]) for k in ("title","subtitle","source") if s.get(k))
            if layout=="process":
                answer="现有流程覆盖正常交接。中断回退方式待确认，需由信息部门组织演练。"
            elif layout=="stack":
                answer+="　"+str(s.get("boundary","部署边界待确认"))
            elif layout=="workspace":
                answer+="　"+"　".join(str(x.get("detail","")) for x in s.get("items",[]) if isinstance(x,dict))[-100:]
            if s.get("calculate")=="roi":
                answer+=f'　成本 {s.get("cost")}，收益 {s.get("benefit")}'
        result.append(dict(role=role,page=i,question=q,answer=answer,gap=gap,backup=backup))
    return result


def pace(deck, brief, locks):
    from .facts import resolve_facts
    slides=list(pages(resolve_facts(deck)[0]))
    total=int(brief.get("minutes",0))*60 or _parse_duration(deck.get("duration")) or 1200
    rows=[]
    for i,s in enumerate(slides,1):
        kind=s.get("layout","content")
        seconds=_parse_duration(deck.get("cover_time") if "id" not in s else s.get("time"))
        weight,cue={
            "cover":(1,"点明听众收益"),"hero-stage":(1,"开场后停顿"),
            "thesis":(2,"提出问题，留两秒思考"),"impact":(3,"先报结论，再解释假设"),
            "insight":(3,"先报关键数字，再解读差异"),"comparison":(3,"对照基线、目标与口径"),
            "decision":(2,"明确请求并留出回应时间"),"closing":(2,"收束观点，邀请提问")
        }.get(kind,(2,"说明这一页如何支持下一步"))
        if s.get("walkthrough"):
            weight=3+len(s.get("items",[]))*.5
            cue="逐步点击，每步解释一次业务影响"
        if i>1 and kind==slides[i-2].get("layout") and kind=="content":
            cue+="。与前页结构相同，可考虑合并"
        rows.append(dict(page=i,title=s.get("title",""),seconds=seconds,cue=cue,weight=weight,
                         fixed=bool(seconds or "page:"+s.get("id","") in locks)))
    free=[r for r in rows if not r["fixed"]]
    left=total-sum(r["seconds"] for r in rows)
    warning=""
    if left<len(free) or (not free and left) or any(r["fixed"] and not r["seconds"] for r in rows):
        warning="锁定页或已定时长与目标冲突，请手动核对。"
    else:
        weight=sum(r["weight"] for r in free)
        for index,r in enumerate(free):
            seconds=1+int((left-len(free)+index)*r["weight"]/weight)
            left-=seconds
            r["seconds"]=seconds
            weight-=r["weight"]
    return dict(target=total,rows=rows,warning=warning)


def assess(ratings, count):
    if ratings is None:
        return dict(status="待逐页审阅",total=None,weights=WEIGHTS)
    if not isinstance(ratings,dict) or set(ratings)!=set(WEIGHTS):
        raise ValueError("请完整提供七维评分")
    covered=set()
    total=0
    for name,limit in WEIGHTS.items():
        row=ratings[name]
        if not isinstance(row,dict) or type(row.get("points"))!=int or not 0<=row["points"]<=limit:
            raise ValueError(name+" 分值超出范围")
        notes=row.get("notes")
        if not isinstance(notes,list) or not notes:
            raise ValueError("每个维度都要有页码与依据")
        for n in notes:
            if (not isinstance(n,dict) or type(n.get("page"))!=int or not 1<=n["page"]<=count
                    or not all(isinstance(n.get(k),str) and n[k].strip() for k in ("reason","fix"))):
                raise ValueError("请提供有效页码、依据和建议")
            if name=="视觉专业度":
                covered.add(n["page"])
        total+=row["points"]
    if len(covered)!=count:
        raise ValueError("视觉专业度需要覆盖每一页截图")
    return dict(status="外部评审意见",total=total,weights=WEIGHTS,ratings=ratings)


def report_html(data):
    def h(value):
        return escape(str(value))
    score=data["score"]
    audit=data.get("audit",{})
    parts=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>内部演示审阅</title><style>
body{background:#eff3f8;color:#172f46;font:17px/1.65 system-ui;margin:0}
main{margin:auto;max-width:1100px;padding:4vw}header{background:#0c233d;color:white;padding:36px;border-radius:14px}
header b,a{color:#56dfca}nav{display:flex;flex-wrap:wrap;gap:24px;margin-top:22px}
article,details{background:white;border-radius:12px;padding:20px;margin:14px 0;break-inside:avoid}
summary{cursor:pointer;font-weight:650}img{width:100%;display:block;border-radius:6px}
h2{margin-top:44px}small{color:#506277}strong{color:#007569}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:740px){.grid{grid-template-columns:1fr}header{padding:20px}}
</style><main><header><b>HTML SHOWCASE　 /　 仅供内部讨论</b>''',
           f'<h1>{h(data["title"])}</h1>技术排版　{h(audit.get("score","未检查"))}　　综合评审　{h(score["total"] if score["total"] is not None else score["status"])}',
           '<nav><a href="#logic">商业逻辑</a><a href="#pages">逐页排练</a><a href="#qa">模拟答辩</a></nav></header>',
           '<h2 id="logic">商业逻辑</h2>规则提示仅用于复核，未核实原始数据。']
    for f in data["findings"]:
        parts.append(f'<article><strong>P{f["page"]}　{h(f["issue"])}</strong><br>{h(f["fix"])}</article>')
    parts.append('<article>'+'　'.join(f'{k} {score.get("ratings",{}).get(k,{}).get("points","—")}/{v}' for k,v in WEIGHTS.items())+'</article>')
    timing=data["timing"]
    parts.append(f'<h2 id="pages">逐页排练　·　目标 {timing["target"]//60} 分 {timing["target"]%60} 秒</h2>{h(timing["warning"])}<div class="grid">')
    for r in timing["rows"]:
        i=r["page"]
        img=f'<img loading="lazy" src="{h(Path(data["screens"][i-1]).name)}" alt="第 {i} 页">' if data["screens"] else ""
        parts.append(f'<article>{img}<strong>P{i}　{r["seconds"]} 秒</strong><br>{h(r["title"])}<br><small>{h(r["cue"])}</small>')
        for dim,rating in score.get("ratings",{}).items():
            for n in rating["notes"]:
                if n["page"]==i:
                    parts.append(f'<p><b>{dim}</b>　{h(n["reason"])}<br>{h(n["fix"])}</p>')
        parts.append('</article>')
    parts.append('</div><h2 id="qa">模拟答辩</h2>')
    for q in data["questions"]:
        parts.append(f'<details><summary>{q["role"]}　{q["question"]}</summary><p>{h(q["answer"])}</p>'
                     f'<strong>{q["gap"]}</strong><br>备用页　{q["backup"]}　·　参考页 {q["page"] or "待补"}</details>')
    return "".join(parts)+'</main></html>'


def review(root,state,args):
    from .projects import write, read, render
    from .exporter import export_html
    deck=state["deck"]
    brief=state["brief"]
    source=dict(deck=deck,brief=brief,locks=state["locks"])
    from .facts import resolve_facts
    slides=list(pages(resolve_facts(deck)[0]))
    if args.get("ratings") is not None or "answers" in args:
        record=state.get("director")
        if not record or args.get("review_id")!=record["id"]:
            raise ValueError("请先生成当前版本截图，提供 review_id")
        dest=root/"reviews"/record["id"]
        if read(dest/"source.json")!=source:
            raise ValueError("项目已变更，请重新截图")
        data=read(dest/"director.json")
        if "ratings" in args and (len(data["screens"])!=len(slides) or not all(Path(p).is_file() for p in data["screens"])):
            raise ValueError("本次评审缺少完整截图")
        if "ratings" in args:
            data["score"]=assess(args["ratings"],len(slides))
        for key,value in args.get("answers",{}).items():
            if not str(key).isdigit() or not 1<=int(key)<=len(data["questions"]) or not isinstance(value,str) or not value.strip():
                raise ValueError("答辩补充需要 1–10 的编号与非空文本")
            data["questions"][int(key)-1]["answer"]=value
    else:
        token=uuid4().hex
        dest=root/"reviews"/token
        dest.mkdir(parents=True)
        data=dict(title=deck["title"],review_id=token,findings=inspect(deck,brief),
                  timing=pace(deck,brief,state["locks"]),questions=defense(slides),
                  screens=[],score=assess(None,len(slides)))
        if args.get("screenshots",True):
            path=dest/"slides.html"
            render(state,path,client=True)
            from .exporter import audit_html
            data["audit"]=audit_html(str(path),preset="slide")
            images=export_html(str(path),"png",str(dest/"page.png"),preset="slide",scale=1,all_slides=True)
            data["screens"]=images["output_paths"]
            if len(data["screens"])!=len(slides):
                raise ValueError("截图数量与页数不一致")
        write(dest/"source.json",source)
        state["director"]=dict(id=token)
    write(dest/"director.json",data)
    write(dest/"index.html",report_html(data))
    return dict(director=data,report_path=str(dest/"index.html"))


def propose(state,args):
    before=state["deck"]
    deck=deepcopy(before)
    locks=state["locks"]
    scope=args.get("scope","light")
    if scope not in SCOPES:
        raise ValueError("未知优化范围")
    protected=any(k.startswith("page:") for k in locks)
    if scope in ("light","visual","full") and not protected and "brand" not in locks:
        settings=deck.setdefault("typography",{})
        settings.setdefault("margin",64)
        settings.setdefault("radius",8)
        settings.setdefault("title_px",40)
        if scope!="light":
            from .advisor import directions
            design=args.get("design") or directions(state["brief"])[0]
            if design not in DESIGNS:
                raise ValueError("无效设计")
            deck["design"]=design
            deck["design_map"]={"stack":"engineering-blueprint","insight":"strategic-analytics",
                                "comparison":"strategic-analytics","hero-stage":"product-keynote"}
    if scope in ("business","full"):
        plan=pace(deck,state["brief"],locks)
        for s,row in zip(pages(deck),plan["rows"]):
            if "page:"+s.get("id","") in locks:
                continue
            if not plan["warning"] and not row["fixed"]:
                if "id" in s:
                    s["time"]=str(row["seconds"])+" 秒"
                elif not protected:
                    deck["cover_time"]=str(row["seconds"])+" 秒"
            if "text" not in locks and "data" not in locks and s.get("claim") and s.get("layout","content")=="content" and not s.get("title"):
                s["title"]=s["claim"]
            if s.get("calculate") in ("roi","change") and not s.get("source") and not deck.get("source") and not set(locks)&{"text","data"}:
                s["source"]="测算依据待补充"
    allowed={"light":set(),"visual":{"layout","compact","cards_layout","chart_position"},
             "business":{"title","subtitle","lead","transition","claim","source","time","notes"}}
    allowed["full"]=allowed["visual"]|allowed["business"]
    for page,patch in args.get("patches",{}).items():
        index=int(page)-1
        slides=list(pages(deck))
        if index<0 or index>=len(slides) or "id" not in slides[index] or not isinstance(patch,dict) or not set(patch)<=allowed[scope]:
            raise ValueError("补丁超出范围或页码无效")
        if any(not isinstance(value,str) for field,value in patch.items() if field!="compact"):
            raise ValueError("补丁字段应为文本")
        if "layout" in patch and patch["layout"]!=slides[index].get("layout","content"):
            old=slides[index].get("layout","content")
            if {old,patch["layout"]} != {"content","dark"}:
                raise ValueError("跨结构换版请用完整原稿 verify_changes，避免隐藏原数据")
        slides[index].update(patch)
    diff=changes(before,deck,locks)
    if diff["violations"] or protected and diff["global_fields"]:
        raise ValueError("违反锁定项 "+str(diff["violations"]))
    return deck


def optimize(root,state,args):
    from .projects import write,read,replace_deck,render
    before=state["deck"]
    if args.get("apply") is True:
        token=state.get("candidate")
        if not token or token!=args.get("candidate_id"):
            raise ValueError("请先预览并提供 candidate_id")
        dest=root/"reviews"/token
        record=read(dest/"plan.json")
        if before!=record["before"] or state["brief"]!=record["brief"] or state["locks"]!=record["locks"]:
            raise ValueError("项目已变化，请重新预览")
        after=propose(state,record["args"])
        if after!=record["after"]:
            raise ValueError("建议已变化，请重新预览")
        if after!=before:
            replace_deck(root,state,after)
        state.pop("candidate",None)
        return dict(applied=after!=before,findings=inspect(after,state["brief"]))
    after=propose(state,args)
    token=uuid4().hex
    dest=root/"reviews"/token
    dest.mkdir(parents=True)
    def compare_input(deck):
        saved=dict(deck.get("_showcase",{}),base_dir=state["base_dir"])
        if deck.get("brand_theme",{}).get("base"):
            saved["theme"]=deck["brand_theme"]["base"]
        saved.setdefault("theme",DESIGNS[deck["design"]][1] if deck.get("design") else "editorial")
        return dict(deck,_showcase=saved)
    path=dest/"compare.html"
    operate("compare_versions",dict(data=compare_input(before),other=compare_input(after),
                                    report_path=str(path),no_date_stamp=True))
    preview=render(dict(state,deck=after),dest/"candidate.html",client=True,audit=args.get("audit",False))
    record=dict(before=before,after=after,brief=state["brief"],locks=state["locks"],args=args)
    write(dest/"plan.json",record)
    state["candidate"]=token
    return dict(candidate_id=token,comparison=str(path),preview=preview["output_path"],audit=preview.get("audit"),
                diff=changes(before,after,state["locks"]),findings=inspect(after,state["brief"]))


def handout(data):
    lines=["# 内部排练与模拟答辩","以下内容依据稿件生成，待确认项请勿当作事实。"]
    for row in data["timing"]["rows"]:
        lines.append(f'- P{row["page"]}　{row["seconds"]} 秒　{row["cue"]}')
    for q in data["questions"]:
        lines.extend([f'## {q["role"]}　{q["question"]}',q["answer"],q["gap"],"建议备用页　"+q["backup"]])
    return "\n\n".join(lines)
