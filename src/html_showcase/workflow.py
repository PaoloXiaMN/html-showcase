"""Shared CLI/MCP delivery policy. Keep the original outline untouched."""
from copy import deepcopy
from pathlib import Path

from .designs import DESIGNS
from .business import LAYOUTS as BUSINESS_LAYOUTS
from .decks import normalize, cover_offset, save_json, split_list
from .exporter import audit_html, export_html
from .renderer import render_document, validate_html
from .utils import production_dated_path


def repair(deck, audit):
    """Only compact or split independent lists. Never summarize chart values."""
    offset = cover_offset(deck)
    changes = []
    pages = {e["page"] for e in audit["errors"] + audit["warnings"]
             if e["type"] in ("vertical-overflow", "horizontal-overflow", "high-density", "tiny-text")
             and e.get("page")}
    slides = deck["slides"]
    for page in sorted(pages, reverse=True):
        i = page - 1 - offset
        if not 0 <= i < len(slides):
            continue
        slide = slides[i]
        layout = slide.get("layout", "content")
        if layout not in ("content", "dark", "media-split") + BUSINESS_LAYOUTS:
            continue
        fields = [k for k in ("bullets", "cards", "metrics") if slide.get(k)]
        if layout in ("content", "dark") and len(fields) == 1 and len(slide[fields[0]]) > 1 and not any(
                slide.get(k) for k in ("chart", "diagram", "table", "media", "image", "callout", "hero_quote")):
            field = fields[0]
            items = slide[field]
            cut = (len(items) + 1) // 2
            slides.insert(i + 1, split_list(slide, cut))
            action = "split:" + field
        elif not slide.get("compact") and any(e.get("page") == page and
                e["type"].endswith("overflow") for e in audit["errors"]):
            slide["compact"] = True
            action = "compact"
        else:
            continue
        changes.append({"page": page, "id": slide["id"], "action": action})
    return changes


def _name(path, args):
    return path if args.get("no_date_stamp") else production_dated_path(path)


def _export(path, fmt, args, output=None):
    return export_html(path, fmt, output_path=output, preset=args.get("preset", "desktop"),
                       width=args.get("width"), height=args.get("height"), scale=args.get("scale", 2.0),
                       page=args.get("page"), all_slides=args.get("all_slides", False))


def export_checked(args):
    path = Path(args["html_path"]).expanduser().resolve()
    fmt = args["format"]
    output = _name(args.get("output_path") or str(path.with_suffix("." + fmt)), args)
    from .preflight import inspect_saved
    source = path.read_text(encoding="utf-8")
    result = validate_html(source)
    result["preflight"] = inspect_saved(source)
    if result["preflight"].get("blocked_images"):
        result["errors"].append("请补齐客户版图片并核实真实案例与实机证据")
        return dict(result, ok=False, export_blocked=True)
    if result["preflight"].get("privacy", {}).get("issues"):
        return dict(result, ok=False, export_blocked=True)
    if result["ok"]:
        result["audit"] = audit_html(str(path), preset=args.get("preset", "desktop"))
        result["ok"] = result["audit"]["ok"]
    if not result["ok"] and not args.get("force_export"):
        return dict(result, export_blocked=True)
    exported = _export(str(path), fmt, args, output)
    return {**exported, **result, "forced": not result["ok"]}


def deliver(args):
    path = _name(args["output_path"], args)
    template = args["template"]
    is_deck = template == "slide-deck"
    data = normalize(args["data"]) if is_deck else args["data"]
    if args.get("profile"):
        from .profiles import load_profile, apply_settings
        settings=load_profile(args["profile"])["settings"]
        if args.get("brand_kit") or args.get("brand_theme"):
            settings={k:v for k,v in settings.items() if k not in ("theme","accent","bg","secondary","logo","hero_bg")}
        data=apply_settings(data,settings)
        if args.get("theme") and data.get("brand_theme"):
            data["brand_theme"]["base"]=args["theme"]
    if args.get("design"):
        if not is_deck or args["design"] not in DESIGNS:
            raise ValueError("design 仅支持 slide-deck 和已注册的视觉风格")
        data["design"] = args["design"]
    if args.get("no_notes"):
        if not is_deck:
            raise ValueError("no_notes 仅支持 slide-deck")
        data["include_notes"] = False
    saved = data.get("_showcase", {}) if isinstance(data, dict) else {}
    if is_deck and not any(args.get(k) for k in ("theme","profile","brand_theme","brand_kit")):
        from .advisor import business_default
        data=business_default(data)
    theme = args.get("theme") or saved.get("theme", "editorial")
    if is_deck and data.get("design") and not args.get("theme") and (args.get("design") or not saved.get("theme")):
        theme = DESIGNS[data["design"]][1]
    base_dir = args.get("base_dir") or saved.get("base_dir")
    auto = args.get("auto_fix", False)
    changes = []
    if auto and not is_deck:
        raise ValueError("auto_fix 仅支持 slide-deck")
    if auto and args.get("page") is not None:
        raise ValueError("自动拆页会改变页码，请先修复再按页导出")
    if args.get("brand_kit"):
        kit = args["brand_kit"]
        if not isinstance(kit.get("brand_theme"), dict):
            raise ValueError("品牌文件缺少 brand_theme")
        data = dict(data, brand_theme=kit["brand_theme"])
        if kit.get("logo") and not any(data.get(k) for k in ("logo", "client_logo", "cover_logo")):
            data["logo"] = kit["logo"]
        if not args.get("theme"):
            theme = kit["brand_theme"].get("base", theme)
    if args.get("brand_theme"):
        data = dict(data, brand_theme=args["brand_theme"])
    if not args.get("theme") and data.get("brand_theme"):
        theme=data["brand_theme"].get("base",theme)
    for attempt in range(4):
        result = render_document(template, data, theme, path,
                                 args.get("embed_images", True), base_dir)
        if not result["ok"] or not (args.get("audit") or args.get("export") or auto):
            break
        audit = audit_html(result["output_path"], preset=args.get("preset", "desktop"))
        result["audit"] = audit
        result["ok"] = audit["ok"]
        if not auto or attempt == 3:
            break
        candidate = deepcopy(data)
        actions = repair(candidate, audit)
        if not actions:
            break
        changes.extend(dict(action, round=attempt+1) for action in actions)
        data = normalize(candidate)
    if is_deck and result.get("audit"):
        result["preflight"]["visual"] = result["audit"].get("consistency", {})
    if result.get("preflight", {}).get("blocked_images") or result.get("preflight", {}).get("privacy", {}).get("issues"):
        return dict(result, export_blocked=True)
    if auto:
        result["changes"] = changes
    if args.get("save_source") or changes:
        source = Path(result["output_path"]).with_suffix(".source.json")
        if source.exists():
            from uuid import uuid4
            source = source.with_name(source.stem + "-" + uuid4().hex[:8] + ".json")
        meta = {"template": template, "theme": theme, "base_dir": str(Path(base_dir or ".").resolve())}
        result["source_path"] = save_json(source, dict(data, _showcase=meta))
    if is_deck:
        result["design"] = data.get("design")
        result["notes_included"] = data.get("include_notes") is not False and bool(
            data.get("cover_notes") or any(s.get("notes") for s in data["slides"]))
        if data.get("include_notes") is False and result.get("source_path"):
            result["warnings"].append("仅演示 HTML 已排除讲者备注。源 JSON 可能含备注，请单独保管。")
    if args.get("export"):
        if result["ok"] or args.get("force_export"):
            result["export"] = _export(result["output_path"], args["export"], args)
            result["forced"] = not result["ok"]
        else:
            result["export_blocked"] = True
    return result
