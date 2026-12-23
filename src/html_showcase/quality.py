"""Resumable presentation review. Content judgements come from the host or reviewer."""
from copy import deepcopy
from html import escape
from uuid import uuid4

from . import director
from .advisor import changes
from .decks import operate


def guard(before, after, locks):
    diff=changes(before,after,list(set(locks)|{"order","data","notes"}))
    if diff["violations"] or (diff["global_fields"] and any(x.startswith("page:") for x in locks)):
        raise ValueError("迭代不可改动数据、顺序、讲稿或锁定项 "+str(diff["violations"]))
    for a,b in zip(before["slides"],after["slides"]):
        for key in ("title","subtitle","lead","claim","source","time"):
            if a.get(key) and not str(b.get(key,"")).strip():
                raise ValueError("不可清空原文或来源")


def priorities(score):
    return sorted([dict(dimension=k,lost=limit-score["ratings"][k]["points"],
                        suggestions=score["ratings"][k]["notes"])
                   for k,limit in director.WEIGHTS.items() if score["ratings"][k]["points"]<limit],
                  key=lambda x:-x["lost"])


def compare(state,before,after,path):
    def enrich(d):
        meta=dict(d.get("_showcase",{}),base_dir=state["base_dir"])
        meta.setdefault("theme",director.DESIGNS[d["design"]][1] if d.get("design") else "editorial")
        if d.get("brand_theme",{}).get("base"):
            meta["theme"]=d["brand_theme"]["base"]
        return dict(d,_showcase=meta)
    operate("compare_versions",dict(data=enrich(before),other=enrich(after),report_path=str(path),no_date_stamp=True))


def capture(root,state,cycle,deck):
    from .projects import write
    local=dict(state,deck=deck)
    data=director.review(root,local,{})["director"]
    token=data["review_id"]
    folder=root/"reviews"/token
    if cycle["rounds"]:
        compare(state,state["deck"],deck,folder/"compare.html")
    cycle["rounds"].append(dict(id=token,total=None,technical=data["audit"].get("score"),
                                eligible=bool(data["audit"].get("ok"))))
    cycle["status"]="awaiting_review"
    write(folder/"candidate.json",deck)


def summary_html(cycle):
    best=cycle["best"]
    parts=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>内部评审记录</title><style>body{background:#eff4fa;color:#122842;margin:5vw auto;max-width:1050px;padding:16px;font:17px/1.6 system-ui}header{background:#0b233f;color:white;padding:24px;border-radius:12px}section{overflow:auto}table{background:white;width:100%;border-collapse:collapse}th,td{padding:12px;border-bottom:1px solid #dde5ed;text-align:left;white-space:nowrap}tr.best{background:#c9f3e8}a{color:#1458bc}article{background:white;padding:16px;margin:10px 0}</style>''',
           f'<header>内部评审　/　目标 {cycle["target"]} 分<h1>{escape(cycle["title"])}</h1>{escape(cycle["reason"])}</header>',
           '<section><table><tr><th>版本</th><th>综合</th><th>排版</th>'+''.join(f'<th>{k}</th>' for k in director.WEIGHTS)+'</tr>']
    for i,row in enumerate(cycle["rounds"]):
        label="原稿" if not i else f"第 {i} 轮"
        if i==best:
            label+=" ★"
        score="待审" if row["total"] is None else str(row["total"])
        cells="".join(f'<td>{row.get("points",{}).get(k,"—")}</td>' for k in director.WEIGHTS)
        token=row["id"]
        link=f'<a href="../{token}/compare.html">对比</a>' if i else ""
        parts.append(f'<tr class="{"best" if i==best else ""}"><td><a href="../{token}/index.html">{label}</a> {link}</td><td>{score}</td><td>{row["technical"]}</td>{cells}</tr>')
    parts.append("</table></section><p>★ 当前最佳稿。技术排版单独列示，未通过的版本不入选。同分保留较早版本。</p>")
    for item in cycle.get("priorities",[]):
        parts.append(f'<article><b>{item["dimension"]}　可提升 {item["lost"]} 分</b>')
        for note in item["suggestions"]:
            parts.append(f'<p>P{note["page"]}　{escape(note["reason"])}　{escape(note["fix"])}</p>')
        parts.append("</article>")
    return "".join(parts)+"</html>"


def cycle_project(root,state,args):
    from .projects import read,write,replace_deck
    action=args.get("action","status")
    reviews=root/"reviews"
    source={k:deepcopy(state[k]) for k in ("brief","locks","deck","base_dir")}
    if action=="start":
        target=args.get("target",90)
        limit=args.get("max_rounds",3)
        if type(target)!=int or not 1<=target<=100 or type(limit)!=int or not 1<=limit<=3:
            raise ValueError("目标分 1–100，优化轮数 1–3")
        token=uuid4().hex
        dest=reviews/token
        cycle=dict(id=token,source=source,title=state["deck"]["title"],weights=director.WEIGHTS,
                   target=target,limit=limit,best=None,rounds=[],reason="等待原稿逐页评审")
        capture(root,state,cycle,state["deck"])
        state["cycle"]=token
    else:
        token=state.get("cycle")
        if not token or (action!="status" and token!=args.get("cycle_id")):
            raise ValueError("需要当前 cycle_id，请先 start 或 status")
        dest=reviews/token
        cycle=read(dest/"cycle.json")
        if cycle["source"]!=source or director.WEIGHTS!=cycle["weights"]:
            raise ValueError("稿件、要求、锁定或评分标准已变更，请重新开始")
        if any(k in args for k in ("target","max_rounds")):
            raise ValueError("迭代中不能更改目标或轮数")
    rows=cycle["rounds"]
    current=rows[-1]
    def load_round(row):
        return read(reviews/row["id"]/"source.json")["deck"]
    def best_row():
        return rows[cycle["best"]]
    def advance():
        best=best_row()
        base=load_round(best)
        scope=args.get("scope") or ("full" if len(rows)==1 else "visual")
        opts=dict(scope=scope,patches=args.get("patches",{}))
        if args.get("design"):
            opts["design"]=args["design"]
        elif scope=="visual":
            opts["design"]=["executive-tech","strategic-analytics","product-keynote"][len(rows)-1]
        if any(set(p)-{"title","subtitle","lead","claim","compact","cards_layout","chart_position"} for p in opts["patches"].values()):
            raise ValueError("迭代仅支持观点、说明和排版字段")
        candidate=director.propose(dict(state,deck=base),opts)
        for prev,new in zip(base["slides"],candidate["slides"]):
            if "source" not in prev:
                new.pop("source",None)
        guard(state["deck"],candidate,state["locks"])
        if any(load_round(r)==candidate for r in rows):
            cycle.update(status="stopped",reason="无新的安全改动，保留最佳稿并核对待补材料。")
            return
        capture(root,state,cycle,candidate)
        cycle["reason"]="等待本轮逐页复评"
    if action=="score":
        if cycle["status"]!="awaiting_review" or args.get("review_id")!=current["id"]:
            raise ValueError("只能给当前待审稿评分一次")
        if not args.get("ratings"):
            raise ValueError("请先逐页看图并提交七维评分")
        temp=dict(state,deck=load_round(current),director={"id":current["id"]})
        data=director.review(root,temp,args)["director"]
        score=data["score"]
        current.update(total=score["total"],points={k:v["points"] for k,v in score["ratings"].items()})
        if current["eligible"] and (cycle["best"] is None or current["total"]>best_row()["total"]):
            cycle.update(best=len(rows)-1,priorities=priorities(score))
        if cycle["best"] is None:
            cycle.update(status="stopped",reason="排版未通过，需修复后再评审。")
        elif best_row()["total"]>=cycle["target"]:
            cycle.update(status="reached",reason="达到目标，保留最佳稿。")
        elif len(rows)>cycle["limit"]:
            cycle.update(status="limit",reason="达到轮次上限，保留最佳稿并核对剩余失分项。")
        elif args.get("stop_reason","").strip():
            cycle.update(status="stopped",reason=args["stop_reason"].strip())
        else:
            cycle.update(status="ready",reason="已评分，等待下一轮优化。")
            # Preserve the evaluation if a patch fails validation or Chrome exits.
            write(dest/"cycle.json",cycle)
            write(dest/"index.html",summary_html(cycle))
            if args.get("auto",True):
                advance()
    elif action=="stop" and cycle["status"]=="ready" and args.get("stop_reason","").strip():
        cycle.update(status="stopped",reason=args["stop_reason"].strip())
    elif action=="next" and cycle["status"]=="ready":
        advance()
    elif action=="apply" and cycle["status"] in ("reached","limit","stopped") and cycle["best"] is not None:
        if args.get("review_id")!=best_row()["id"]:
            raise ValueError("仅可应用已确认的最佳稿")
        deck=load_round(best_row())
        guard(state["deck"],deck,state["locks"])
        if state["deck"]!=deck:
            replace_deck(root,state,deck)
        state["director"]=dict(id=best_row()["id"])
        state.pop("cycle",None)
        return dict(applied=True,review_id=best_row()["id"])
    elif action not in ("start","status"):
        raise ValueError("当前阶段不支持此操作")
    write(dest/"cycle.json",cycle)
    write(dest/"index.html",summary_html(cycle))
    result={k:v for k,v in cycle.items() if k!="source"}
    folder=reviews/rows[-1]["id"]
    data=read(folder/"director.json")
    result.update(report=str(dest/"index.html"),review_id=rows[-1]["id"],screens=data["screens"],findings=data["findings"])
    if cycle["best"] is not None:
        best=reviews/best_row()["id"]
        result.update(best_preview=str(best/"slides.html"),best_id=best_row()["id"],
                      best_data=str(best/"candidate.json"),best_findings=read(best/"director.json")["findings"])
    return dict(cycle=result)
