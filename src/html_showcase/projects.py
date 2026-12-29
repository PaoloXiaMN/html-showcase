"""Persistent local projects shared by CLI and MCP. No model or network required."""
import json
import os
import tempfile
import zipfile
from datetime import date
from pathlib import Path
from uuid import uuid4

from .advisor import (ARCS, LOCKS, MODES, QUESTIONS, STAGES, business_default, changes, directions,
                      narrative, pages, questions, report, snapshot, storyboard)
from . import director
from .decks import normalize, plan
from .designs import DESIGNS
from .profiles import LAYOUTS, apply_settings, load_profile, profile_review, summary
from .studio import preview_designs
from .workflow import deliver

from .visual_director import DENSITY, direct

OPS = {
    "visual_director": ("配图规划和素材匹配。generate 项由宿主用内置生图工具执行，存入项目 assets 并带 slide_id、origin=ai 回传。request-original 仅用真实图。apply=true 写入匹配结果", "genre density art_direction assets apply"),
    "start_project": ("新建演示项目，传入已知需求和可选原稿", "title mode brief data base_dir profile"),
    "apply_profile": ("将指定配置快照应用到当前项目，重置设计与成品确认", "profile"),
    "interview_brief": ("返回最多三个尚未回答的问题与建议", ""),
    "update_brief": ("保存答案、跳过字段或采用推荐值", "brief skip defaults mode"),
    "suggest_narrative": ("推荐叙事结构并说明理由", ""),
    "create_storyboard": ("从提纲或原稿生成分镜并保存版本", "outline data narrative"),
    "propose_design": ("三种视觉方向，最多五页；选择主风格和按版式混搭", "designs design design_map"),
    "approve_stage": ("记录用户对当前大纲、设计或成品的确认", "stage"),
    "lock_content": ("设置完整锁定列表，page:ID 锁定指定页，空数组解锁", "locks"),
    "update_facts": ("新增、修改或核实证据账本条目（单点改数联动全稿并更新 FACTS.md）", "facts merge"),
    "verify_changes": ("检查候选稿与已保存稿件的差异，默认不写入", "data apply"),
    "quality_cycle": ("逐轮评审。start 生成原稿截图，score 回传 cycle_id、review_id、ratings 和基于最佳稿的 patches，默认自动生成下一轮。status 恢复，apply 需用户确认最佳稿", "action cycle_id review_id ratings answers target max_rounds patches design scope auto stop_reason"),
    "director_review": ("生成内部商业审查、排练、十问答辩和逐页截图。回传 review_id 与 ratings 完成七维评审", "screenshots review_id ratings answers"),
    "optimize_project": ("预览优化与前后对比，patches 按页码指定。确认后传 candidate_id 和 apply=true", "scope design patches audit apply candidate_id"),
    "review_project": ("生成全稿预览和四项审阅，comments 接收真实评审意见", "comments audit"),
    "resume_project": ("恢复任务书、稿件、锁定、确认和下一步", ""),
    "deliver_project": ("按确认状态分别打包内部版和客户版，默认检查排版", "pdf audit"),
}
FIELDS = {
    "genre":{"type":"string","enum":list(DENSITY)},
    "density":{"type":"number","minimum":0,"maximum":1},
    "art_direction":{"type":"string"},
    "assets":{"type":"array","items":{"type":"object","required":["file","origin"],
              "properties":{"file":{"type":"string"},"slide_id":{"type":"string"},"credit":{"type":"string"},
                            "origin":{"enum":["ai","real","product","illustration","unknown"]},
                            "alt":{"type":"string"},"tags":{"type":"array","items":{"type":"string"}}}}},
    "action":{"type":"string","enum":["start","status","score","next","stop","apply"]},
    "target":{"type":"integer","minimum":1,"maximum":100},
    "max_rounds":{"type":"integer","minimum":1,"maximum":3},
    "auto":{"type":"boolean"},
    "scope":{"type":"string","enum":director.SCOPES},
    "screenshots":{"type":"boolean"},
    "answers":{"type":"object","description":"按 1–10 编号提供基于材料的模拟答复"},
    "ratings":{"type":"object","description":"按 weights 七个维度分别传 {points,notes:[{page,reason,fix}]}，视觉专业度覆盖每页"},
    "patches":{"type":"object","description":"页码字符串到字段修改的映射"},
    "mode": {"type":"string","enum":list(MODES)}, "stage":{"type":"string","enum":list(STAGES)},
    "design":{"type":"string","enum":list(DESIGNS)}, "narrative":{"type":"string","enum":list(ARCS)},
    "outline":{"type":["string","array"]},
    **{k:{"type":"object"} for k in ("brief","data","design_map","comments","facts")},
    **{k:{"type":"boolean"} for k in ("apply","defaults","pdf","audit","merge")},
    **{k:{"type":"array","items":{"type":"string"}} for k in ("locks","skip","designs")},
}
REQUIRED = {"apply_profile":["profile"],"start_project":["title"],"approve_stage":["stage"],"lock_content":["locks"],"update_facts":["facts"]}


def tools():
    for key,(desc, fields) in OPS.items():
        yield dict(name=key, description=desc, inputSchema=dict(type="object",
            required=["project_dir"]+REQUIRED.get(key,[]),
            properties={k:FIELDS.get(k,{"type":"string"}) for k in ["project_dir"]+fields.split()}))


def write(file, value):
    file.parent.mkdir(parents=True, exist_ok=True)
    text = value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)
    with tempfile.NamedTemporaryFile(mode="w",dir=file.parent,encoding="utf8",delete=False) as f:
        f.write(text+"\n")
    os.replace(f.name,file)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(root, state):
    b = state["brief"]
    write(root/"BRIEF.md", "# "+b["title"]+"\n\n"+"\n".join(
        f"- {QUESTIONS[k][0] if k in QUESTIONS else k}　{v}" for k,v in b.items() if k!="title"))
    if state.get("profile"):
        record=state["profile"]
        write(root/"BRIEF.md",(root/"BRIEF.md").read_text(encoding="utf8")+
              f"\n本地配置　{record['name']} · v{record['version']}")
    if state.get("deck"):
        write(root/"deck.json",state["deck"])
        write(root/"STORYBOARD.md",storyboard(state["deck"]))
        if state["deck"].get("facts") or (root/"FACTS.md").exists():
            from .facts import format_facts_markdown
            write(root/"FACTS.md",format_facts_markdown(state["deck"]))
    write(root/"project.json",state)


def replace_deck(root,s,deck):
    old = s.get("deck")
    if old:
        check = changes(old,deck,s["locks"])
        if check["violations"]:
            raise ValueError("违反锁定项 "+str(check["violations"]))
        if old != deck:
            write(root/"versions"/(uuid4().hex+".json"),old)
    s.pop("director",None)
    s.pop("candidate",None)
    s["deck"] = deck
    s.pop("review",None)
    s["approved"] = []
    s.pop("proposal",None)
    if not old and (s["mode"]=="design" or s["brief"].get("editing")=="保留原文"):
        s["locks"] = list(dict.fromkeys(s["locks"]+["text","data","order","notes"]))


def gate(s,stage):
    needs = {"consultant":STAGES, "quick":(), "design":("design","final"), "autonomous":()}[s["mode"]]
    if stage in needs and stage not in s["approved"]:
        raise ValueError(f"请先确认 {stage}")


def render(s, path, client=False, audit=False, pdf=False):
    data = dict(s["deck"], include_notes=not client)
    if client:
        data["start_view"]="mobile"
    result = deliver(dict(template="slide-deck",data=data,output_path=str(path),
                          no_date_stamp=True,base_dir=s["base_dir"],audit=audit,
                          export="pdf" if pdf else None,preset="slide"))
    if not result["ok"] or (pdf and not result.get("export",{}).get("ok")):
        raise ValueError(str(result.get("audit") or result.get("errors") or result.get("export")))
    return result


def package(root,s,args):
    from .facts import resolve_facts
    resolved, _ = resolve_facts(s["deck"])
    gate(s,"final")
    outputs=s["brief"].get("outputs","全套")
    stamp=date.today().isoformat()+" "
    dest=root/"delivery"/(stamp+uuid4().hex[:8])
    packages={}
    checks={}
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder=Path(tmp)
        for client,label in [(True,"客户版"),(False,"演讲版")]:
            if outputs==("仅演讲版" if client else "仅客户版"):
                continue
            directory=folder/label
            directory.mkdir()
            pdf=client and args.get("pdf",outputs not in ("双版 HTML","仅演讲版"))
            artifact=render(s,directory/(stamp+label+".html"),client,args.get("audit",True),pdf)
            checks[label] = artifact["preflight"]
            if not client:
                notes="\n\n".join(f"## {i}. {p.get('title','')}\n\n{p.get('notes','')}"
                                     for i,p in enumerate(pages(resolved),1))
                write(directory/(stamp+"演讲稿.md"),notes)
                if s.get("director"):
                    folder_review=root/"reviews"/s["director"]["id"]
                    if read(folder_review/"source.json")==dict(deck=s["deck"],brief=s["brief"],locks=s["locks"]):
                        internal=read(folder_review/"director.json")
                        write(directory/(stamp+"模拟答辩.md"), director.handout(internal))
            archive=folder/(stamp+label+".zip")
            with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
                for file in directory.iterdir():
                    z.write(file,file.name)
            packages[label]=str(dest/archive.name)
        dest.parent.mkdir(exist_ok=True)
        folder.rename(dest)
    from .preflight import markdown
    write(dest/"preflight.json", checks)
    write(dest/"交付检查.md", markdown(checks))
    return packages, checks, str(dest/"交付检查.md")


def project(name,args):
    root=Path(args["project_dir"]).expanduser().resolve()
    file=root/"project.json"
    result={}
    if name=="start_project":
        if root.exists() and any(root.iterdir()):
            raise ValueError("请用新的空目录，或 resume_project 恢复现有项目")
        s=dict(mode=args.get("mode","consultant"),brief={"title":args["title"]},
               base_dir=str(Path(args.get("base_dir") or root/"assets").expanduser().resolve()),
               skipped=[],approved=[],locks=[])
    else:
        s=read(file)
    b=s["brief"]
    deck=s.get("deck")
    if deck and name not in ("verify_changes","resume_project","suggest_narrative","interview_brief","lock_content") and read(root/"deck.json")!=deck:
        raise ValueError("deck.json 已变化，请先 verify_changes")
    if name=="apply_profile" and "brand" in s["locks"]:
        raise ValueError("品牌已锁定，请先确认是否解除锁定")
    if name in ("start_project","apply_profile") and args.get("profile"):
        record=load_profile(args["profile"])
        s["profile"]=record
        settings=record["settings"]
        for k in ("visual","editing","outputs"):
            if k in settings:
                b.setdefault(k,settings[k])
    prefs=s.get("profile",{}).get("settings",{})
    if name=="apply_profile":
        if not args.get("profile"):
            raise ValueError("请选择命名配置")
        if deck:
            candidate=apply_settings(deck,prefs)
            if any(k.startswith("page:") for k in s["locks"]) and candidate!=deck:
                raise ValueError("已锁定页面，不能更改全局设计")
            prior=s["approved"]
            replace_deck(root,s,candidate)
            s["approved"]=[k for k in prior if k=="outline"]
            if b.get("editing")=="保留原文":
                s["locks"]=list(dict.fromkeys(s["locks"]+["text","data","order","notes"]))
    elif name in ("start_project","update_brief"):
        s["mode"]=args.get("mode",s["mode"])
        if s["mode"] not in MODES:
            raise ValueError("未知制作模式")
        b.update(args.get("brief",{}))
        if not b.get("title") or ("minutes" in b and not 1<=int(b["minutes"])<=1440):
            raise ValueError("请提供标题和有效的分钟数")
        if name=="start_project":
            for folder in ("assets","references","previews","versions","reviews","delivery"):
                (root/folder).mkdir(parents=True,exist_ok=True)
            if args.get("data"):
                for key in ("audience","goal"):
                    if args["data"].get(key):
                        b.setdefault(key,args["data"][key])
                replace_deck(root,s,business_default(normalize(apply_settings(args["data"],prefs)),b))
        else:
            s["approved"]=[]
            s.pop("review",None)
            s.pop("proposal",None)
            s["skipped"].extend(args.get("skip",[]))
        if args.get("defaults"):
            while questions(s):
                b.update({q["key"]:q["recommended"] for q in questions(s)})
        if s.get("deck") and (s["mode"]=="design" or b.get("editing")=="保留原文"):
            s["locks"]=list(dict.fromkeys(s["locks"]+["text","data","order","notes"]))
    elif name in ("resume_project","interview_brief","suggest_narrative"):
        result["narrative"]=narrative(b)
        if name=="resume_project":
            result["data"]=deck
            result["deck_file_changed"]=bool(deck and read(root/"deck.json")!=deck)
    elif name=="create_storyboard":
        arc=args.get("narrative") or narrative(b)["name"]
        if args.get("data"):
            draft=normalize(args["data"])
        elif args.get("outline"):
            if s["mode"]=="design":
                raise ValueError("设计模式请传入完整原稿 data")
            draft=plan(b["title"],args["outline"],ARCS[arc][0],
                       int(b["minutes"])*60 if b.get("minutes") else None,
                       b.get("audience",""),b.get("goal",""))["data"]
            steps=ARCS[arc][1].split("、")
            body=draft["slides"][1:]
            for i,slide in enumerate(body):
                slide.setdefault("role",steps[round(i*(len(steps)-1)/max(1,len(body)-1))])
        elif deck:
            draft=deck
        else:
            raise ValueError("需要真实提纲 outline 或原稿 data")
        draft=apply_settings(draft,prefs)
        if not deck:
            draft=business_default(draft,b)
        replace_deck(root,s,draft)
        s["arc"]=arc
        result.update(storyboard=storyboard(draft),structure=ARCS[arc][1],data=draft)
    elif not deck:
        raise ValueError("请先生成分镜或导入原稿")
    elif name=="visual_director":
        result=direct(root,s,args)
        candidate=normalize(result.pop("candidate"))
        result["applied"]=False
        if args.get("apply"):
            if candidate!=deck:
                replace_deck(root,s,candidate)
                result["applied"]=True
            if args.get("assets"):
                write(root/"assets/visual-library.json",result["library"])
        result["data"]=candidate
        result["plan_path"]=str(root/"reviews/visual-plan.json")
        write(Path(result["plan_path"]),{k:v for k,v in result.items() if k!="data"})
    elif name=="lock_content":
        for field in args["locks"]:
            if field not in LOCKS and not (field.startswith("page:") and snapshot(deck,field)):
                raise ValueError("未知锁定项 "+field)
        s["locks"]=args["locks"]
    elif name=="update_facts":
        from copy import deepcopy
        from .facts import facts_report
        incoming=args.get("facts")
        if not isinstance(incoming,dict):
            raise ValueError("facts 必须是对象字典")
        candidate=deepcopy(deck)
        if args.get("merge",True):
            merged_facts=dict(candidate.get("facts") or {})
            for fk,fv in incoming.items():
                if fk not in merged_facts and fv is not None:
                    merged_facts[fk] = fv
                elif fv is None:
                    merged_facts.pop(fk,None)
                else:
                    old = merged_facts.get(fk)
                    prior = old if isinstance(old,dict) else {"value": old}
                    patch = fv if isinstance(fv,dict) else {"value": fv}
                    item = {**prior, **patch}
                    if "formula" in patch and patch["formula"]:
                        item.pop("value", None)
                        if "status" not in patch and not prior.get("formula"):
                            item["status"] = "derived"
                    elif "value" in patch:
                        item.pop("formula", None)
                        if prior.get("status") == "derived" and "status" not in patch:
                            item.pop("status", None)
                    if (any(item.get(k) != prior.get(k) for k in ("value","formula","unit"))
                            and (prior.get("source") or prior.get("quote"))
                            and "needs_review" not in patch):
                        item["needs_review"] = True
                    merged_facts[fk] = item
        else:
            merged_facts={fk:fv for fk,fv in incoming.items() if fv is not None}
        if not merged_facts and deck.get("facts"):
            usage = facts_report(deck)
            if usage["total"] > len(usage["unused"]):
                raise ValueError("不能清空仍被引用的证据账本")
        candidate["facts"]=merged_facts
        candidate=normalize(candidate)
        replace_deck(root,s,candidate)
        result["facts_summary"]=facts_report(candidate)
        result["facts_md"]=str(root/"FACTS.md")
    elif name=="verify_changes":
        candidate=normalize(args["data"] if "data" in args else read(root/"deck.json"))
        result=changes(deck,candidate,s["locks"])
        if set(result["global_fields"]) - {"facts"} and any(x.startswith("page:") for x in s["locks"]):
            result["violations"].append("page:global")
        if args.get("apply"):
            if result["violations"]:
                raise ValueError("违反锁定项 "+str(result["violations"]))
            if candidate!=deck:
                replace_deck(root,s,candidate)
    elif name=="approve_stage":
        stage=args["stage"]
        if stage not in STAGES:
            raise ValueError("未知阶段")
        for prior in STAGES[:STAGES.index(stage)]:
            gate(s,prior)
        if stage=="design" and not s.get("proposal") or stage=="final" and not s.get("review"):
            raise ValueError("请先生成该阶段的预览")
        if stage not in s["approved"]:
            s["approved"].append(stage)
    elif name=="propose_design":
        gate(s,"outline")
        names=args.get("designs") or directions(b)
        if not args.get("designs") and deck.get("design"):
            names=list(dict.fromkeys([deck["design"]]+names))[:3]
        pick=args.get("design") or names[0]
        mix=args.get("design_map",deck.get("design_map",{}))
        if pick not in DESIGNS or not set(mix)<=set(LAYOUTS) or any(v not in DESIGNS for v in mix.values()):
            raise ValueError("未知风格或混搭版式")
        candidate=dict(deck,design=pick,design_map=mix)
        if ("brand" in s["locks"] or any(x.startswith("page:") for x in s["locks"])) and (
                deck.get("design")!=pick or deck.get("design_map",{})!=mix):
            raise ValueError("存在品牌或整页锁定，调整全局设计前请先确认范围")
        result["preview"]=preview_designs(candidate,root/"previews/options.html",
                                          names,s["base_dir"],five=True)
        prior=s["approved"]
        replace_deck(root,s,candidate)
        s["approved"]=[k for k in prior if k=="outline"]
        s["proposal"]=dict(design=pick,design_map=mix)
        result["selected"]=render(s,root/"previews/design.html",client=True)["output_path"]
        detail="\n\n"+json.dumps(summary(prefs),ensure_ascii=False,indent=2) if prefs else ""
        write(root/"DESIGN.md",f"# {DESIGNS[pick][0]} · {pick}\n\n建议主题　{DESIGNS[pick][1]}\n\n"+
              "\n".join(f"- {k}　{v}" for k,v in mix.items())+detail)
    elif name=="quality_cycle":
        from .quality import cycle_project
        result=cycle_project(root,s,args)
    elif name=="director_review":
        result=director.review(root,s,args)
    elif name=="optimize_project":
        result=director.optimize(root,s,args)
    elif name=="review_project":
        gate(s,"design")
        preview=render(s,root/"previews/full.html",audit=args.get("audit",False))
        review=report(deck,b,args.get("comments",{}))
        review["business_findings"]=director.inspect(deck,b)
        review["rehearsal"]=director.pace(deck,b,s["locks"])
        if prefs:
            review["profile_differences"]=profile_review(deck,prefs)
        review["preflight"]=preview["preflight"]
        review["audit"]=preview.get("audit","未运行 Chrome")
        write(root/"reviews/review.json",review)
        s["review"]=preview["output_path"]
        s["approved"]=[k for k in s["approved"] if k!="final"]
        result.update(review=review,preview=s["review"])
    elif name=="deliver_project":
        if read(root/"deck.json")!=deck:
            raise ValueError("源稿有外部修改，请先 verify_changes")
        if not s.get("review"):
            gate(s,"design")
            if s["mode"] in ("consultant","design"):
                raise ValueError("请先审阅全稿")
            review=report(deck,b,{})
            if prefs:
                review["profile_differences"]=profile_review(deck,prefs)
            write(root/"reviews/review.json",review)
        result["packages"],result["preflight"],result["preflight_path"]=package(root,s,args)
        s["last_delivery"]=result["packages"]
    else:
        raise ValueError("未知项目操作")
    if name not in ("resume_project","suggest_narrative","interview_brief") and not (name in ("verify_changes","visual_director") and not args.get("apply")):
        if name=="lock_content" and read(root/"deck.json")!=deck:
            write(file,s)
        else:
            save(root,s)
    if s.get("profile"):
        result["profile"]=dict(s["profile"],settings=summary(prefs))
    return dict(ok=True,project_dir=str(root),mode=s["mode"],brief=b,questions=questions(s),
                approved=s["approved"],locks=s["locks"],proposal=s.get("proposal"),
                full_preview=s.get("review"),**result)
