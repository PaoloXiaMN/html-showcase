"""Offline image planning, asset attribution and editorial checks for slide decks."""
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

from .decks import cover_offset
from .facts import resolve_facts
from .photos import COMPOSITIONS, ORIGINS

DENSITY = {"keynote":.70, "launch":.80, "investor":.40, "proposal":.50, "consulting":.30, "operations":.15}
PRIVATE = ("prompt","internal","file","tags","license","slide_id","path")
FORMATS = (".jpg",".jpeg",".png",".webp",".avif")
REAL = re.compile(r"实拍|访谈|客户案例|真实案例|客户现场|生产现场|customer case|case study",re.I)
PRODUCT = re.compile(r"实机|截图|操作演示|界面|screenshot|product demo",re.I)


def read_library(root, additions):
    folder=(root/"assets").resolve()
    path=folder/"visual-library.json"
    catalog=json.loads(path.read_text(encoding="utf8")) if path.exists() else []
    if not isinstance(catalog,list) or not isinstance(additions,list):
        raise ValueError("素材库和 assets 须为数组")
    known={}
    for item in catalog + additions:
        if not isinstance(item,dict) or not isinstance(item.get("file"),str):
            raise ValueError("每条素材需要 file")
        f=(folder/item["file"]).resolve()
        if folder not in f.parents or not f.is_file() or f.suffix.lower() not in FORMATS:
            raise ValueError("素材须为项目 assets/ 目录内存在的本地图片")
        if item.get("origin","unknown") not in ORIGINS:
            raise ValueError("origin 需要 real、product、ai、illustration 或 unknown")
        if not isinstance(item.get("tags",[]),list):
            raise ValueError("素材 tags 须为数组")
        known[f.relative_to(folder).as_posix()]={**item,"file":f.relative_to(folder).as_posix()}
    # Unclassified items can be discovered, but are never auto-assigned.
    for f in sorted(folder.rglob("*")):
        if f.is_file() and f.suffix.lower() in FORMATS and folder in f.resolve().parents:
            key=f.relative_to(folder).as_posix()
            known.setdefault(key,dict(file=key,origin="unknown"))
    return list(known.values())


def review(deck):
    offset=cover_offset(deck)
    pages=offset+len(deck["slides"])
    seen, styles=defaultdict(list),defaultdict(list)
    findings=[]
    count, last, streak=0,None,0
    def warn(kind, pg, msg):
        findings.append(dict(type=kind,pages=pg if isinstance(pg,list) else [pg],msg=msg))
    cover=[dict(title=deck.get("title"),inset_photo=deck.get("cover_inset"))] if offset else []
    for pg,slide in enumerate(cover+deck["slides"],1):
        photos=slide.get("photos") or ([slide["inset_photo"]] if slide.get("inset_photo") else [])
        mode=slide.get("composition","split" if slide.get("inset_photo") else "immersive") if photos or slide.get("layout")=="photo" else None
        if any(p.get("src") for p in photos) or slide.get("media") or slide.get("image"):
            count+=1
        streak=streak+1 if mode and last==mode else 1
        last=mode
        if streak==3:
            warn("repeated-layout",[pg-2,pg-1,pg],"连续三页使用相同图文版式，检查叙事节奏")
        if not mode:
            continue
        if not photos or any(not p.get("src") for p in photos):
            warn("missing-photo",pg,"图片尚未补齐")
        for p in photos:
            if not p.get("src"):
                continue
            identity=hashlib.sha256(p["src"].encode()).digest()
            if pg not in seen[identity]:
                seen[identity].append(pg)
            if p.get("style"):
                styles[str(p["style"])].append(pg)
            if not p.get("alt"):
                warn("missing-alt",pg,"补充图片说明")
            if p.get("origin","unknown")=="unknown" or not p.get("credit"):
                warn("missing-credit",pg,"核对图片来源类型与公开署名")
            if p.get("origin")=="ai" and (slide.get("require_real") or REAL.search(str(slide.get("title",""))) or PRODUCT.search(str(slide.get("title","")))):
                warn("ai-evidence",pg,"真实案例或实机展示需使用可核实的原图")
            if mode in ("immersive","metric","ambient") and p.get("mask",88)<45:
                warn("weak-mask",pg,"背景遮罩较弱，请检查投影可读性")
    for refs in seen.values():
        if len(refs)>1:
            warn("reused-photo",refs,"多页使用相同图片，确认是否有意呼应")
    if len(styles)>1:
        warn("mixed-style",sorted(set(sum(styles.values(),[]))),"存在多种图片风格标注，请核对一致性")
    return dict(status="review" if findings else "pass",illustrated=count,pages=pages,
                ratio=round(count/pages,3),findings=findings)


def direct(root, state, args):
    deck=state["deck"]
    resolved,_=resolve_facts(deck)
    from .advisor import business
    visual=state["brief"].get("visual")
    tech=(business({**deck,**state["brief"]}) or args.get("genre") in ("proposal","investor","launch","consulting","operations")
          or deck.get("design") in ("executive-tech","engineering-blueprint","strategic-analytics","product-keynote","ai-intelligence"))
    custom=args.get("art_direction") or (visual if visual not in ("专业克制","科技发布") else None)
    style=custom or ("企业级科技摄影，按业务选择设备、产品或作业现场。深蓝、石墨灰与冷白，精确侧光呈现材质和结构，留出排版空间"
                     if tech else "日常抓拍，使用现场原有光线，保留物件正常的使用痕迹和自然色彩")
    genre=args.get("genre","keynote")
    if genre not in DENSITY:
        raise ValueError("无效演示类型")
    ratio=args.get("density",DENSITY[genre])
    if type(ratio) not in (float,int) or not 0<=ratio<=1:
        raise ValueError("density 应在 0–1 之间")
    assets=read_library(root,args.get("assets",[]))
    before=review(resolved)
    quota=max(0,int(before["pages"]*ratio+.5)-before["illustrated"])
    candidate=deepcopy(deck)
    used={Path(p["src"]).name for sl in deck["slides"] for p in sl.get("photos",[]) if p.get("src")}
    rows=[]
    offset=cover_offset(deck)
    for i,s in enumerate(resolved["slides"]):
        layout=s.get("layout","content")
        pg=i+1+offset
        title=s.get("title","")
        row=dict(page=pg,id=s["id"],title=title,action="keep")
        rows.append(row)
        if s.get("photos") and any(p.get("src") for p in s["photos"]):
            row["reason"]="保留已有图像"
            continue
        if s.get("inset_photo") or "page:"+s["id"] in state["locks"] or s.get("image") or s.get("media"):
            row["reason"]="保留锁定页或原有图片"
            continue
        if layout not in ("cover","content","section","closing","data-hero","photo") or any(
                s.get(k) for k in ("chart","diagram","cards","table","items","support","metrics","stats","speaker",
                                   "pills","hero_quote","callout","walkthrough","chapters","logo","cover_logo","kicker","delta",
                                   "cover_title","section_title","section_num","hero_metric")) or (
                isinstance(s.get("metric"),dict) and s["metric"].get("delta")):
            row["reason"]="保留图表或复杂内容"
            continue
        if layout=="cover" and any(deck.get(k) for k in ("logo","client_logo","cover_logo","pills","speaker","stats")):
            row["reason"]="保留品牌封面"
            continue
        if len(s.get("bullets",[]))>3 or sum(bool(s.get(k)) for k in ("claim","lead","subtitle"))>1:
            row["reason"]="正文较多，保留信息层级"
            continue
        kind="product" if PRODUCT.search(title) else "real" if REAL.search(title) or s.get("require_real") else "concept"
        mode=s.get("composition") or ("metric" if s.get("metric") else
              {"cover":"immersive","section":"ambient","closing":"ambient"}.get(layout,"split" if i%2 else "asymmetric"))
        if mode not in COMPOSITIONS or mode in ("storyboard","compare") or (mode=="metric" and not s.get("metric")):
            row["reason"]="请逐张指定组图或补齐数据"
            continue
        priority=4 if kind!="concept" else 3 if layout in ("cover","section","photo") else 2 if layout=="closing" else 1
        if s.get("image_brief"): priority+=5
        row.update(priority=priority,kind=kind,composition=mode)
    shots={"split":"平视中景，抓住一个进行中的动作","asymmetric":"近看一件正在使用的物品",
           "immersive":"稍远处交代人物和空间的关系","banner":"从侧面观察场景中的动作"}
    if tech:
        shots={"immersive":"完整展示工作环境和主体设备","split":"聚焦一项实际操作及其对象",
               "asymmetric":"特写关键部件及连接关系","banner":"横向展示工位布局"}
    for row in sorted((r for r in rows if "priority" in r),key=lambda x:-x["priority"]):
        i=row["page"]-offset-1
        s=candidate["slides"][i]
        kind=row["kind"]
        mode=row["composition"]
        brief=str(s.get("image_brief") or row["title"])
        matches=[]
        for asset in assets:
            if asset.get("origin","unknown")=="unknown" or Path(asset["file"]).name in used:
                continue
            if kind!="concept" and asset["origin"]!=kind:
                continue
            if asset.get("slide_id") and asset["slide_id"]!=row["id"]:
                continue
            score=100 if asset.get("slide_id")==row["id"] else sum(1 for tag in asset.get("tags",[]) if tag and str(tag).casefold() in brief.casefold())
            if score:
                matches.append((score,asset.get("origin") in ("real","product"),asset))
        best=max(matches,key=lambda p:p[:2])[2] if matches else None
        if quota<=0 and not (best and best.get("slide_id")) and not s.get("image_brief"):
            row.update(reason="保留视觉停顿，已达到目标图量")
            continue
        if not best and kind=="concept" and not s.get("image_brief") and re.fullmatch(
                r"(?:核心价值|总结|谢谢|目录|未来展望|下一步|解决方案|我们的愿景|共创未来|感谢.{0,4}|结束语)[！。! ]*",brief.strip()):
            row.update(reason="没有具体场景，保留文字页。可在 image_brief 指定物件或动作。")
            continue
        quota-=1
        if best:
            row.update(action="match",file=best["file"])
            used.add(Path(best["file"]).name)
            pic={k:best[k] for k in ("origin","alt","credit","style","caption","x","y","zoom","opacity","mask") if k in best}
            pic["src"]=str((root/"assets"/best["file"]).resolve())
            s.update(photos=[pic],composition=mode)
            if s.get("layout")!="cover":
                s["layout"]="photo"
        elif kind!="concept":
            row.update(action="request-original",reason="等待授权实拍或实机素材，不生成替代证据")
        else:
            framing={"immersive":"横幅 16:9，主体置右，左半部暗色留白","metric":"横幅 16:9，左侧留出指标空间",
                     "ambient":"横幅 16:9，中部低细节","banner":"超宽横幅，主体落在水平中线"}.get(mode,"接近方形，主体居中，预留裁切空间")
            shot=shots.get(mode) if not custom and not s.get("image_brief") else ""
            guidance="" if custom else "画面只讲一件事，不让人物对镜头摆拍。避免无关的握手、发光线条和夸张滤镜"
            if tech and not custom:
                guidance="保持合理的装配关系和尺度，避免发光大脑、悬浮面板、粒子光束和摆拍握手。禁止虚构产品界面或客户证据"
            row.update(action="generate",prompt="。".join(filter(None,(
                style, f"概念示意，场景依据为《{brief}》", shot, framing,
                guidance,"不要文字、标志或水印。"))))
    return dict(plan=rows,library=assets,art_direction=style,target_density=ratio,
                before=before,after=review(candidate),candidate=candidate)
