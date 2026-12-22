"""Named, local presentation preferences. Only a small design vocabulary is persisted."""
from collections import Counter
import json
import html
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree

from .designs import DESIGNS
from .themes import THEMES, resolve_theme
from .library import brand_kit, read_json

LIMITS = {"title_px": (24, 46), "cover_px": (36, 72), "margin": (28, 86), "radius": (0, 28)}
COLORS = ("accent", "secondary", "hero_bg", "bg")
ENUMS = {"theme": THEMES, "design": DESIGNS, "start_view": ("slides","scroll","mobile"),
         "visual": ("专业克制","科技发布","温暖人文","东方留白"),
         "editing": ("保留原文","轻度润色","专业重构","深度共创","自主创作"),
         "outputs": ("全套","仅客户版","仅演讲版","双版 HTML")}
from .business import LAYOUTS as BUSINESS_LAYOUTS
LAYOUTS = BUSINESS_LAYOUTS + ("cover","section","data-hero","content","media-split","dark","closing")
ACTIONS = ("learn","inspect","save","list","show","export","restore")


def validate(settings):
    if not isinstance(settings,dict):
        raise ValueError("配置必须是 JSON 对象")
    for key,v in settings.items():
        if key in ENUMS:
            valid = isinstance(v,str) and v in ENUMS[key]
        elif key in LIMITS:
            lo,hi=LIMITS[key]
            valid=type(v) is int and lo<=v<=hi
        elif key in COLORS:
            valid=isinstance(v,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",v)
        elif key=="font":
            valid=isinstance(v,str) and re.fullmatch(r"[\w .-]{1,60}",v)
        elif key=="design_map":
            valid=isinstance(v,dict) and all(k in LAYOUTS and isinstance(x,str) and x in DESIGNS for k,x in v.items())
        elif key=="logo":
            valid=isinstance(v,str) and len(v)<4000000 and re.fullmatch(
                r"data:image/(?:png|jpeg|svg\+xml|webp|gif);base64,[A-Za-z0-9+/]+=*",v)
        else:
            valid=False
        if not valid:
            raise ValueError("无效或不支持的偏好字段："+key)
    return settings


def _home():
    return Path(os.environ.get("HTML_SHOWCASE_HOME","~/.html-showcase")).expanduser()/"profiles"


def _folder(name):
    if not isinstance(name,str) or not re.fullmatch(r"[\w-]{1,48}",name):
        raise ValueError("名称只允许中英文、数字、下划线、连字符，最长 48 字")
    folder=_home()/name
    if folder.is_symlink():
        raise ValueError("配置目录不能是链接")
    return folder


def _versions(name):
    return sorted(p.stem for p in _folder(name).glob("*.json") if re.fullmatch(r"\d{6}",p.stem))


def load_profile(name,version=None):
    versions=_versions(name)
    key=str(version).zfill(6) if version is not None else (versions[-1] if versions else None)
    if key not in versions:
        raise ValueError("未找到偏好或版本："+name)
    return dict(name=name,version=int(key),settings=validate(read_json(_folder(name)/(key+".json"))))


def _from_deck(deck):
    out={k:deck[k] for k in ("design","design_map","start_view") if deck.get(k)}
    out.update({k:v for k,v in deck.get("typography",{}).items() if k in LIMITS or k=="font"})
    brand=deck.get("brand_theme") or deck.get("theme_overrides") or {}
    out.update({k:brand[k] for k in COLORS if brand.get(k)})
    theme=brand.get("base") or deck.get("_showcase",{}).get("theme")
    if theme:
        out["theme"]=theme
    return out


def _pptx(path):
    out={}
    with zipfile.ZipFile(path) as z:
        theme=next((n for n in sorted(z.namelist()) if re.fullmatch(r"ppt/theme/theme\d+\.xml",n)),None)
        if not theme or z.getinfo(theme).file_size>4000000:
            raise ValueError("没有可读取的 PPTX 主题")
        xml=ElementTree.fromstring(z.read(theme))
        for token,key in (("accent1","accent"),("accent2","secondary"),("dk2","hero_bg")):
            node=xml.find(".//{*}clrScheme/{*}"+token+"/{*}srgbClr")
            if node is not None:
                out[key]="#"+node.attrib["val"]
        for element in ("ea","latin"):
            node=xml.find(".//{*}majorFont/{*}"+element)
            if node is not None and node.get("typeface"):
                out["font"]=node.get("typeface")
                break
    return out


def _html(path):
    raw=path.read_text(encoding="utf-8",errors="replace")
    css="\n".join(re.findall(r"<style\b[^>]*>(.*?)</style>",raw,re.S|re.I))
    out={}
    for key in COLORS:
        found=re.search(r"--"+key.replace("_","-")+r"\s*:\s*(#[\da-f]{6})\b",css,re.I)
        if found:
            out[key]=found[1]
    if "bg" in out:
        out["theme"]=next((name for name,values in THEMES.items()
                           if values["bg"].lower()==out["bg"].lower()),"consulting-navy")
    if not out:
        from .exporter import extract_brand_theme
        found=extract_brand_theme(source=str(path))
        if found["detected_palette"]:
            out.update({k:found["brand_theme"][k] for k in COLORS if k in found["brand_theme"]})
    for selector,prop,key in [(r"\.cover-title","font-size","cover_px"),(r"\.slide-title|\bh2","font-size","title_px"),
                              (r"\.card","border-radius","radius"),(r"\.slide","padding","margin")]:
        matches=re.findall(r"(?:"+selector+r")\s*\{[^{}]*?"+prop+r"\s*:\s*(\d+)px(?:\s+(\d+)px)?",css)
        if matches:
            a,b=matches[-1]
            n=int(b or a)
            if LIMITS[key][0]<=n<=LIMITS[key][1]:
                out[key]=n
    font=re.search(r"""(?:--font-sans|font-family)\s*:\s*["']?([\w .-]{1,60})""",css)
    if font:
        out["font"]=font[1].strip()
    map_tag=re.search(r'<meta name="hs-map" content="([^"]+)"',raw)
    if map_tag:
        out["design_map"]=json.loads(html.unescape(map_tag[1]))
    for name in ("font","margin","cover_px","title_px","radius","design","theme"):
        match=re.search(r'<meta name="hs-'+name+r'" content="([^"]+)"',raw)
        if match:
            out[name]=int(match[1]) if name in LIMITS else match[1]
    return out


def inspect_reference(source):
    path=Path(source).expanduser().resolve()
    ext=path.suffix.lower()
    if ext==".json":
        raw=read_json(path)
        if raw.get("format")=="html-showcase-profile-1":
            return validate(raw["settings"])
        return validate(_from_deck(raw) if "slides" in raw or "brand_theme" in raw else
                        {k:v for k,v in raw.items() if k in COLORS or k in LIMITS or k in ENUMS or k=="font"})
    if ext==".pptx":
        return validate(_pptx(path))
    if ext in (".html",".htm"):
        return validate(_html(path))
    if ext not in (".pdf",".png",".jpg",".jpeg",".gif",".webp",".svg"):
        raise ValueError("请使用本地 PPTX、HTML、JSON、PDF 或图片")
    from .exporter import extract_brand_theme
    with tempfile.TemporaryDirectory() as tmp:
        if ext==".pdf":
            png=Path(tmp)/"cover.png"
            if shutil.which("pdftoppm"):
                cmd=["pdftoppm","-f","1","-l","1","-singlefile","-scale-to","960","-png",str(path),str(png.with_suffix(""))]
            elif shutil.which("sips"):
                cmd=["sips","-s","format","png",str(path),"--out",str(png)]
            else:
                raise ValueError("PDF 取色需要 pdftoppm 或 macOS sips")
            subprocess.run(cmd,check=True,capture_output=True,timeout=30)
            path=png
        result=extract_brand_theme(source=str(path))
        if not result["detected_palette"]:
            raise ValueError("未检测到可用色值")
        return {k:v for k,v in result["brand_theme"].items() if k in COLORS}


def apply_settings(data,settings):
    """Keep project content separate. An explicitly selected kit replaces its brand group."""
    validate(settings)
    out=deepcopy(data)
    for k in ("design","design_map","start_view"):
        if k in settings:
            out[k]=deepcopy(settings[k])
    if "design" in settings and "design_map" not in settings:
        out.pop("design_map",None)
    if "logo" in settings or any(k in settings for k in COLORS):
        for key in ("logo","client_logo","cover_logo","brand_theme","theme_overrides"):
            out.pop(key,None)
        for slide in out.get("slides",[]):
            if slide.get("layout")=="cover":
                slide.pop("logo",None)
                slide.pop("cover_logo",None)
        if "logo" in settings:
            out["logo"]=settings["logo"]
    if "theme" in settings or any(k in settings for k in COLORS):
        theme=settings.get("theme","consulting-navy")
        out["brand_theme"]={**out.get("brand_theme",{}),"base":theme,
                            **{k:settings[k] for k in COLORS if k in settings}}
    typography={k:v for k,v in settings.items() if k in LIMITS or k=="font"}
    if typography:
        out["typography"]=typography
    return out


def typography_css(settings):
    allowed={**LIMITS,"font":None}
    if not isinstance(settings,dict) or set(settings)-set(allowed):
        raise ValueError("不支持的排版参数")
    validate(settings)
    rules={"cover_px":(".slide .cover-title","font-size"),"title_px":(".slide .slide-title","font-size"),
           "margin":(".deck-stage .slide","padding-inline"),"radius":(".slide .card,.slide .kpi-card","border-radius")}
    css=""
    for k,(selector,prop) in rules.items():
        if k in settings:
            css+=f"{selector}{{{prop}:{settings[k]}px!important}}\n"
    if "font" in settings:
        css+=f''':root{{--font-sans:"{settings['font']}",system-ui,sans-serif}}
.slide :is(.slide-title,.cover-title,.sec-div-title){{font-family:var(--font-sans)!important}}'''
    return css


def profile_review(deck,settings):
    """Separate intended design choices from actual deck fields, without logging logos."""
    actual=_from_deck(deck)
    differences=[]
    for key,wanted in settings.items():
        if key in ("editing","outputs","visual"):
            continue
        if key=="logo":
            cover=deck["slides"][0] if deck["slides"][0].get("layout")=="cover" else {}
            logo=cover.get("cover_logo") or cover.get("logo") or deck.get("cover_logo") or deck.get("logo") or deck.get("client_logo")
            if logo!=wanted or (deck.get("omit_cover") and not cover):
                differences.append({"key":"logo","status":"标志不同或缺少封面"})
        elif actual.get(key)!=wanted:
            differences.append(dict(key=key,expected=wanted,actual=actual.get(key)))
    return differences


def summary(settings):
    return {k:("已嵌入" if k=="logo" else v) for k,v in settings.items()}


def export_profile(record,directory):
    from .renderer import render_document
    root=Path(directory).expanduser().resolve()
    if root.exists() and any(root.iterdir()):
        raise ValueError("请使用空目录导出品牌包")
    settings=record["settings"]
    source=Path(__file__).resolve().parents[2]/"examples/studio.json"
    data=apply_settings(read_json(source),settings)
    theme=settings.get("theme",DESIGNS.get(settings.get("design"),("", "editorial"))[1])
    result=render_document("slide-deck",data,theme)
    if not result["ok"]:
        raise ValueError(result["errors"])
    resolved=resolve_theme(theme,data.get("brand_theme"))
    root.mkdir(parents=True,exist_ok=True)
    def save(name,value):
        (root/name).write_text(value,encoding="utf8")
    save("profile.json",json.dumps(dict(format="html-showcase-profile-1",settings=settings),ensure_ascii=False,indent=2))
    save("theme.json",json.dumps({"brand_theme":data.get("brand_theme",{"base":theme}),
                                 **({"logo":data["logo"]} if "logo" in data else {})},ensure_ascii=False,indent=2))
    save("layouts.json",json.dumps({k:v for k,v in settings.items() if k in ("design","design_map","font") or k in LIMITS},indent=2,ensure_ascii=False))
    save("DESIGN.md","# 设计规范\n\n"+"\n".join(f"- {k}　{v}" for k,v in summary(settings).items())+
         "\n\n## 实际主题色\n\n"+"\n".join(f"- {k}　{resolved[k]}" for k in COLORS))
    save("preview.html",result["html"])
    return str(root)


def profile(action,args):
    name=args.get("name")
    if action=="export" and not args.get("output_dir"):
        raise ValueError("请提供空的输出目录 output_dir")
    if action=="learn":
        # No scanning and no implicit persistence. Count distinct, explicitly supplied projects.
        roots={Path(p).expanduser().resolve() for p in args.get("projects",[])}
        if len(roots)<2:
            raise ValueError("请明确指定至少两个不同的项目目录")
        votes={}
        for root in roots:
            state=read_json(root/"project.json")
            values={**state["brief"],**_from_deck(state.get("deck") or {})}
            for key in ("design","visual","editing","outputs","start_view"):
                if values.get(key) in ENUMS[key]:
                    votes.setdefault(key,Counter())[values[key]]+=1
        settings={}
        for key,counts in votes.items():
            value,n=counts.most_common(1)[0]
            if n>len(roots)/2:
                settings[key]=value
        return dict(ok=True,projects=len(roots),votes=votes,settings=settings,saved=False)
    if action=="list":
        return dict(ok=True,profiles=[p.name for p in sorted(_home().glob("*")) if p.is_dir()
                    and not p.is_symlink() and re.fullmatch(r"[\w-]{1,48}",p.name) and _versions(p.name)])
    if action in ("show","restore","export"):
        if action=="restore" and not args.get("version"):
            raise ValueError("恢复需要指定版本")
        record=load_profile(name,args.get("version"))
        if action=="export":
            return dict(ok=True,output_dir=export_profile(record,args["output_dir"]))
        if action=="show":
            return dict(ok=True,versions=_versions(name),**dict(record,settings=summary(record["settings"])))
        settings=record["settings"]
    elif action in ("inspect","save"):
        settings=load_profile(args["inherit"])["settings"] if args.get("inherit") else {}
        if args.get("project_dir"):
            state=read_json(Path(args["project_dir"]).expanduser()/"project.json")
            settings.update({k:v for k,v in state["brief"].items() if k in ("visual","editing","outputs") and v in ENUMS[k]})
            settings.update(_from_deck(state.get("deck") or {}))
        if args.get("source"):
            settings.update(inspect_reference(args["source"]))
        settings.update(args.get("settings",{}))
        if args.get("logo"):
            settings["logo"]=brand_kit({"brand_theme":{}},args["logo"])["logo"]
        validate(settings)
        if not settings:
            raise ValueError("没有可复用的偏好，请指定参考稿或设计参数")
        if action=="inspect":
            return dict(ok=True,settings=summary(settings))
    else:
        raise ValueError("未知偏好操作")
    folder=_folder(name)
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    versions=_versions(name)
    version=int(versions[-1])+1 if versions else 1
    with (folder/f"{version:06d}.json").open("x",encoding="utf8") as file:
        json.dump(settings,file,ensure_ascii=False,indent=2)
    return dict(ok=True,name=name,version=version,settings=summary(settings))
