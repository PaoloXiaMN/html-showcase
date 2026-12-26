"""Offline outline planning and non-destructive operations on editable decks."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path

from .templates.schemas import TEMPLATE_REGISTRY, validate_input
from .library import versions
from .story import describe, distribute, outline_rows
from .templates.slide_deck import _parse_duration
from .utils import production_dated_path

# Maximum bullets per page and default speaking seconds.
STYLES = {"keynote": (2, 40), "consulting": (5, 75), "storytelling": (3, 55),
          "workshop": (4, 100), "executive": (3, 35)}
OPERATIONS = {
    "save_version": ("保存演示稿快照，返回版本 ID", ["data", "project_dir"]),
    "list_versions": ("按时间倒序列出项目快照", ["project_dir"]),
    "restore_version": ("读取历史版本，另存为新稿", ["project_dir", "version_id"]),
    "review_deck": ("输出逐页节奏、时长、讲者提示、证据缺口与排版建议 layout_tips", ["data"]),
    "duplicate_slide": ("复制页面并生成新 ID，可用 patch 调整副本", ["data", "id"]),
    "delete_slide": ("从返回的新稿删除指定页", ["data", "id"]),
    "split_slide": ("按指定条目数拆分独立列表", ["data", "id", "cut"]),

    "plan_deck": ("按提纲规划可渲染的演示稿，给出时长、备注和待补证据", ["title", "outline"]),
    "update_slide": ("按稳定 ID 合并单页字段", ["data", "id", "patch"]),
    "insert_slide": ("在指定 ID 后插页，省略 after_id 时追加", ["data", "slide"]),
    "reorder_slides": ("按全部页面 ID 重排", ["data", "order"]),
    "compare_versions": ("比较页面增删、字段变化、顺序和全局设置", ["data", "other"]),
    "preview_slide": ("按 ID 预览单页 PNG，保留全稿页码", ["data", "id", "output_path"]),
}
FIELDS = {
    **{k: {"type": "string"} for k in ("project_dir", "version_id", "label", "audience", "goal", "report_path")},
    "duration_sec": {"type": "integer", "minimum": 1},
    "cut": {"type": "integer", "minimum": 1},
    "title": {"type": "string"}, "style": {"type": "string", "enum": list(STYLES)},
    "outline": {"type": ["string", "array"], "description": "每行一个要点，或字符串/页面对象数组"},
    "id": {"type": "string"}, "after_id": {"type": "string"},
    "order": {"type": "array", "items": {"type": "string"}},
    **{k: {"type": "object"} for k in ("data", "other", "patch", "slide")},
    "output_path": {"type": "string"}, "no_date_stamp": {"type": "boolean"},
    "theme": {"type": "string"}, "base_dir": {"type": "string"},
}


def operation_schema(name):
    keys = OPERATIONS[name][1] + ["output_path", "no_date_stamp"]
    keys += {"plan_deck": ["style", "duration_sec", "audience", "goal"],
             "save_version": ["label"], "duplicate_slide": ["patch"],
             "compare_versions": ["report_path"], "insert_slide": ["after_id"],
             "preview_slide": ["theme", "base_dir"]}.get(name, [])
    return {"type": "object", "required": OPERATIONS[name][1],
            "properties": {k: FIELDS[k] for k in keys}}


def normalize(data):
    from .facts import resolve_facts
    resolved, _ = resolve_facts(data)
    validate_input(resolved, TEMPLATE_REGISTRY["slide-deck"]["schema"])
    deck = deepcopy(data)
    slides = deck["slides"]
    used = {s["id"] for s in slides if "id" in s}
    if any(not key.strip() for key in used) or len(used) != sum("id" in s for s in slides):
        raise ValueError("页面 id 不可重复或为空")
    for slide in slides:
        if "id" not in slide:
            raw = json.dumps(slide, sort_keys=True).encode()
            base = "s-" + hashlib.sha256(raw).hexdigest()[:12]
            key = base
            n = 1
            while key in used:
                n += 1
                key = f"{base}-{n}"
            slide["id"] = key
            used.add(key)
    if any(s.get("layout") == "cover" for s in slides[1:]):
        raise ValueError("封面只能出现在第一页")
    return deck


def cover_offset(deck):
    return int(not deck.get("omit_cover") and deck["slides"][0].get("layout") != "cover")


def plan(title, outline, style, duration_sec=None, audience="", goal=""):
    limit, seconds = STYLES[style]
    if isinstance(outline, str):
        outline = outline_rows(outline)
    slides = [{"layout": "cover", "title": title, "time": "15 秒", "notes": f"介绍主题：{title}"}]
    fixed = set()
    if goal:
        slides[0]["subtitle"] = goal
    if audience:
        slides[0]["notes"] = f"面向{audience}，介绍主题：{title}"
    for item in outline:
        if isinstance(item, str):
            heading, sep, detail = item.partition("：")
            item = {"title": heading, "bullets": [detail]} if sep and heading and detail else {"title": item}
        if not isinstance(item, dict) or not item.get("title"):
            raise ValueError("提纲每项需要标题")
        slide = deepcopy(item)
        if "layout" not in slide:
            keys = set(slide) - {"title", "notes", "source", "time", "id", "eyebrow", "claim", "lead"}
            if "metric" in keys and keys <= {"metric", "support"}:
                slide["layout"] = "data-hero"
            elif "media" in keys:
                slide["layout"] = "media-split"
            elif "hero_quote" in keys or (style == "storytelling" and len(slides) % 3 == 0):
                slide["layout"] = "dark"
            elif not keys and style in ("keynote", "storytelling") and not slide.get("lead"):
                slide["layout"] = "section"
            else:
                slide["layout"] = "content"
        if slide["layout"] in ("content", "dark", "media-split"):
            if "metric" in slide:
                slide["metrics"] = [slide.pop("metric")] + slide.get("metrics", [])
            if "claim" in slide and not slide.get("lead"):
                slide["lead"] = slide["claim"]
        if "time" in slide:
            fixed.add(len(slides))
        slide.setdefault("time", f"{seconds} 秒")
        slide.setdefault("notes", f"说明「{slide['title']}」的依据和影响。")
        if style == "workshop":
            slide.setdefault("step_reveal", True)
            slide.setdefault("bullets_title", "讨论要点")
        if style == "executive":
            slide.setdefault("eyebrow", "决策要点")
        if style == "consulting":
            slide.setdefault("compact", True)
        bullets = slide.get("bullets", [])
        if not isinstance(bullets, list):
            raise ValueError("bullets 必须是数组")
        if len(bullets) > limit and slide["layout"] in ("content", "dark") and not (
                set(slide) & {"chart", "diagram", "cards", "media", "table", "metrics", "hero_quote"}):
            slide["bullets"] = bullets[:limit]
            slides.append(slide)
            for start in range(limit, len(bullets), limit):
                part = dict(slide, bullets=bullets[start:start+limit], title=slide["title"] + "（续）")
                part.pop("id", None)
                part["time"] = f"{seconds} 秒"
                part["notes"] = f"继续说明「{slide['title']}」的剩余要点。"
                slides.append(part)
        else:
            slides.append(slide)
    if len(slides) == 1:
        raise ValueError("提纲不能为空")
    if duration_sec is not None:
        distribute(slides, duration_sec, fixed)
    deck = normalize({"title": title, "style": style, "slides": slides, "audience": audience, "goal": goal})
    if duration_sec is not None:
        deck["duration"] = f"{duration_sec} 秒"
    for row, slide in zip(describe(deck)["storyboard"], deck["slides"]):
        if slide.get("notes") == f"说明「{slide['title']}」的依据和影响。":
            slide["notes"] = f"{row['role']}：{slide['title']}。" + (f"联系目标「{goal}」。" if goal else "")
    return {"data": deck, **describe(deck)}


def split_list(slide, cut):
    keys = [k for k in ("bullets", "cards", "metrics") if slide.get(k)]
    if (len(keys) != 1 or slide.get("layout", "content") not in ("content", "dark") or
            any(slide.get(k) for k in ("chart", "diagram", "table", "media", "image", "callout", "hero_quote"))):
        raise ValueError("仅支持拆分独立要点、卡片或指标列表")
    key = keys[0]
    if not 0 < cut < len(slide[key]):
        raise ValueError("拆分后两页均需至少保留一项")
    part = deepcopy(slide)
    part.pop("id", None)
    part.pop("notes", None)
    seconds = _parse_duration(part.pop("time", ""))
    if seconds > 1:
        first = min(seconds - 1, max(1, round(seconds * cut / len(slide[key]))))
        slide["time"] = f"{first} 秒"
        part["time"] = f"{seconds - first} 秒"
    part["title"] = slide.get("title", "") + "（续）"
    slide[key], part[key] = slide[key][:cut], part[key][cut:]
    return part


def save_json(path, data):
    dest = Path(path).expanduser().resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return str(dest)


def changed(a, b):
    return sorted(k for k in a.keys() | b.keys() if k not in a or k not in b or a[k] != b[k])


def operate(name, args):
    validate_input(args, operation_schema(name), "args")
    path = args.get("output_path")
    if path and not args.get("no_date_stamp"):
        path = production_dated_path(path)
    if path and Path(path).suffix.lower() != (".png" if name == "preview_slide" else ".json"):
        raise ValueError("预览请使用 .png，其他页面操作请使用 .json")
    if path and ".showcase" in Path(path).expanduser().resolve().parts:
        raise ValueError("历史版本目录不能作为输出目录")
    if name == "list_versions":
        result = versions({"project_dir": args["project_dir"]})
    elif name == "restore_version":
        result = versions(args)
        if path and Path(path).expanduser().exists():
            raise ValueError("恢复版本请指定未使用的新文件名")
    elif name == "plan_deck":
        result = plan(args["title"], args["outline"], args.get("style", "keynote"),
                      args.get("duration_sec"), args.get("audience", ""), args.get("goal", ""))
    else:
        deck = normalize(args["data"])
        slides = deck["slides"]
        by_id = {s["id"]: s for s in slides}
        key = args.get("id") or args.get("after_id")
        if (key is not None or name in ("update_slide", "preview_slide")) and key not in by_id:
            raise ValueError(f"找不到页面 {key}")
        if name == "save_version":
            result = versions(args, deck)
            if path:
                result["output_path"] = save_json(path, result)
            return result
        if name == "review_deck":
            result = describe(deck)
            if path:
                result["output_path"] = save_json(path, result)
            return {"ok": True, **result}
        if name == "delete_slide":
            if by_id[key].get("layout") == "cover":
                deck["omit_cover"] = True
            slides.pop(list(by_id).index(key))
        elif name == "split_slide":
            slides.insert(list(by_id).index(key) + 1, split_list(by_id[key], args["cut"]))
        elif name == "duplicate_slide":
            part = deepcopy(by_id[key])
            part.update(args.get("patch", {}))
            part.pop("id", None)
            slides.insert(list(by_id).index(key) + 1, part)
        elif name == "update_slide":
            if "id" in args["patch"]:
                raise ValueError("不能修改页面 ID")
            by_id[key].update(args["patch"])
        elif name == "insert_slide":
            pos = list(by_id).index(key) + 1 if key else len(slides)
            slides.insert(pos, args["slide"])
        elif name == "reorder_slides":
            if sorted(args["order"]) != sorted(by_id):
                raise ValueError("order 必须包含所有 ID 且不得重复")
            deck["slides"] = [by_id[k] for k in args["order"]]
        elif name == "preview_slide":
            import tempfile
            from .renderer import render_document
            from .exporter import export_html
            page = list(by_id).index(key) + 1 + cover_offset(deck)
            with tempfile.TemporaryDirectory() as tmp:
                html = str(Path(tmp) / "preview.html")
                saved = deck.get("_showcase", {})
                theme = args.get("theme") or saved.get("theme", "editorial")
                res = render_document("slide-deck", deck, theme, html,
                                      base_dir=args.get("base_dir") or saved.get("base_dir"))
                if not res["ok"]:
                    return res
                return export_html(html, "png", path, page=page)
        elif name == "compare_versions":
            other = normalize(args["other"])
            new = {s["id"]: s for s in other["slides"]}
            diff = {"added": [k for k in new if k not in by_id],
                    "removed": [k for k in by_id if k not in new],
                    "changed": {k: changed(by_id[k], new[k]) for k in by_id if k in new and by_id[k] != new[k]},
                    "reordered": [k for k in by_id if k in new] != [k for k in new if k in by_id],
                    "global_fields": [k for k in changed(deck, other) if k != "slides"]}
            diff["positions"] = {k: [list(by_id).index(k)+1+cover_offset(deck),
                                      list(new).index(k)+1+cover_offset(other)] for k in by_id if k in new}
            if args.get("report_path"):
                from .comparison import write_comparison
                report = args["report_path"]
                if not args.get("no_date_stamp"):
                    report = production_dated_path(report)
                diff["report_path"] = write_comparison(deck, other, diff, report)
            if path:
                diff["output_path"] = save_json(path, diff)
            return {"ok": True, **diff}
        result = {"data": normalize(deck)}
    if path:
        result["output_path"] = save_json(path, result.get("data", result))
    return {"ok": True, **result}
