"""Standalone CLI for html-showcase (works with any shell-capable agent)."""

import argparse
from .charts import SUPPORTED_CHART_TYPES
import json
import sys
from pathlib import Path

from . import __version__
from .projects import OPS, project
from .guide import guide
from .profiles import ACTIONS, apply_settings, load_profile, profile
from .advisor import MODES
from .studio import preview_designs
from .designs import DESIGNS
from .exporter import VIEWPORT_PRESETS, audit_html, chrome_launch_diagnostics, extract_brand_theme, find_chrome
from .renderer import validate_html
from .workflow import deliver, export_checked
from .decks import operate, OPERATIONS
from .library import brand_kit, read_json
from .templates import TEMPLATE_REGISTRY
from .themes import THEMES
from .utils import production_dated_path


def cmd_templates(args: argparse.Namespace) -> int:
    payload = {
        "designs": DESIGNS,
        "chart_types": SUPPORTED_CHART_TYPES,
        "themes": {k: v["label"] for k, v in THEMES.items()},
        "templates": {
            k: {
                "title": v["title"],
                "description": v["description"],
                "schema": v["schema"] if args.schema else None,
            }
            for k, v in TEMPLATE_REGISTRY.items()
        },
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_profile(args):
    params=vars(args).copy()
    if args.settings:
        params["settings"]=json.load(sys.stdin) if args.settings=="-" else read_json(args.settings)
    else:
        params.pop("settings")
    result=profile(args.action,params)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0


def cmd_project(args):
    params = {} if not args.data else (json.load(sys.stdin) if args.data=="-" else read_json(args.data))
    if args.deck:
        params["data"] = read_json(args.deck)
        if args.operation=="start_project":
            params.setdefault("title",params["data"]["title"])
        params.setdefault("base_dir", str(Path(args.deck).expanduser().resolve().parent))
    if args.profile:
        params["profile"]=args.profile
    params["project_dir"] = args.project_dir
    result = project(args.operation, params)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0


def cmd_studio(args):
    source = Path(args.data).expanduser()
    data = read_json(source)
    if getattr(args,"profile",None):
        data=apply_settings(data,load_profile(args.profile)["settings"])
    if args.command == "review":
        result = operate("review_deck", {"data": data})
        result = {"ok": result["ok"], **result["visual_review"]}
    else:
        result = preview_designs(data, production_dated_path(args.output) if not args.no_date_stamp else args.output,
                                 args.designs, data.get("_showcase", {}).get("base_dir") or str(source.parent),
                                 args.command == "gallery")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    if args.data == "-":
        raw = sys.stdin.read()
    else:
        raw = Path(args.data).read_text(encoding="utf-8")
    data = json.loads(raw)

    if not isinstance(data, dict):
        raise ValueError("data 必须是 JSON 对象")
    kit = theme_overrides = None
    if args.brand_file:
        bf = json.loads(Path(args.brand_file).read_text(encoding="utf-8"))
        if "brand_theme" in bf:
            kit = bf
        else:
            theme_overrides = bf
    elif args.brand_color:
        theme_overrides = {"accent": args.brand_color, "base": args.theme or data.get("_showcase", {}).get("theme", "editorial")}

    res = deliver(dict(vars(args), data=data, output_path=args.output,
                       embed_images=not args.no_embed_images, brand_theme=theme_overrides, brand_kit=kit,
                       base_dir=args.base_dir or data.get("_showcase", {}).get("base_dir") or
                       (str(Path(args.data).parent) if args.data != "-" else None)))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def cmd_audit(args: argparse.Namespace) -> int:
    text = Path(args.input).read_text(encoding="utf-8")
    static_res = validate_html(text)
    vis_res = audit_html(args.input, preset=args.preset)
    combined = {
        "ok": static_res["ok"] and vis_res["ok"],
        "score": vis_res.get("score", 100),
        "layout": vis_res.get("layout"),
        "pages_audited": vis_res.get("pages_audited"),
        "static_errors": static_res["errors"],
        "static_warnings": static_res["warnings"],
        "visual_errors": vis_res["errors"],
        "visual_warnings": vis_res["warnings"],
        "metrics": vis_res.get("metrics", []),
    }
    print(json.dumps(combined, ensure_ascii=False, indent=2))
    return 0 if combined["ok"] else 1


def cmd_brand(args: argparse.Namespace) -> int:
    res = extract_brand_theme(
        source=args.source,
        accent=args.accent,
        secondary=args.secondary,
        hero_bg=args.hero_bg,
        base_theme=args.base,
        name=args.name,
    )
    stamp = str if args.no_date_stamp else production_dated_path
    if args.output:
        out = Path(stamp(args.output)).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(brand_kit(res, args.logo) if args.logo else res["brand_theme"], ensure_ascii=False, indent=2), encoding="utf-8")
        res["saved_brand_json"] = str(out)
    if args.design_md:
        md = Path(stamp(args.design_md)).expanduser().resolve()
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(res["design_md"], encoding="utf-8")
        res["saved_design_md"] = str(md)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    res = export_checked(dict(vars(args), html_path=args.input, output_path=args.output))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def cmd_deck(args):
    raw = sys.stdin.read() if args.data == "-" else Path(args.data).read_text(encoding="utf-8")
    params = json.loads(raw)
    for field in ("data", "other"):
        ref = params.pop(field + "_path", None)
        if ref:
            if field in params:
                raise ValueError(f"请只指定 {field} 或 {field}_path")
            params[field] = read_json(ref)
    if args.output:
        params["output_path"] = args.output
    if args.no_date_stamp:
        params["no_date_stamp"] = True
    res = operate(args.operation, params)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def cmd_validate(args: argparse.Namespace) -> int:
    text = Path(args.input).read_text(encoding="utf-8")
    res = validate_html(text)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def cmd_doctor(_args: argparse.Namespace) -> int:
    chrome = find_chrome()
    diag = (
        chrome_launch_diagnostics(chrome)
        if chrome
        else {"launch_ok": False, "no_sandbox_fallback": False, "detail": "未检测到本机浏览器"}
    )
    res = {
        "version": __version__,
        "python": sys.version.split()[0],
        "chrome_detected": bool(chrome),
        "chrome_binary": chrome,
        "chrome_launch_ok": diag["launch_ok"],
        "chrome_no_sandbox_fallback": diag["no_sandbox_fallback"],
        "chrome_error": diag["detail"],
        "hint": (
            "受限环境下已自动启用 --no-sandbox 回退，导出与门禁可正常使用。"
            if diag["no_sandbox_fallback"]
            else "如需在服务器/容器运行，可用 HTML_SHOWCASE_CHROME 指定浏览器可执行文件。"
        ),
        "templates": list(TEMPLATE_REGISTRY.keys()),
        "themes": list(THEMES.keys()),
    }
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if chrome and diag["launch_ok"] else 2


def cmd_init_mcp(args: argparse.Namespace) -> int:
    plugin_root = Path(__file__).resolve().parent.parent.parent
    template_path = plugin_root / "mcp_config.template.json"
    if template_path.exists():
        cfg = json.loads(template_path.read_text(encoding="utf-8"))
        cfg["mcpServers"]["html-showcase"]["args"] = [str(plugin_root / "bin" / "html-showcase-mcp")]
    else:
        cfg = {
            "mcpServers": {
                "html-showcase": {
                    "command": args.python or "python3",
                    "args": [str(plugin_root / "bin" / "html-showcase-mcp")],
                }
            }
        }
    if args.python:
        cfg["mcpServers"]["html-showcase"]["command"] = args.python

    out = Path(args.output).expanduser().resolve() if args.output else (plugin_root / "mcp_config.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "output_path": str(out), "config": cfg}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="html-showcase",
        description="Cross-agent business HTML showcase renderer & Chrome exporter",
    )
    sub = p.add_subparsers(dest="command", required=True)

    guided = sub.add_parser("guide", help="Interactive presentation interview and resumable delivery")
    profiles=sub.add_parser("profile",help="Inspect references and manage named design preferences")
    profiles.add_argument("action",choices=ACTIONS)
    profiles.add_argument("name",nargs="?")
    profiles.add_argument("--projects",nargs="+")
    profiles.add_argument("--inherit")
    profiles.add_argument("--source")
    profiles.add_argument("--project-dir")
    profiles.add_argument("--logo")
    profiles.add_argument("--settings",help="JSON file or - for stdin")
    profiles.add_argument("--version",type=int)
    profiles.add_argument("-o","--output-dir")
    profiles.set_defaults(func=cmd_profile)
    guided.add_argument("--profile")
    guided.add_argument("project_dir")
    guided.add_argument("--mode", choices=MODES, default="consultant")
    guided.add_argument("--deck",help="Import an existing slide deck into a new project")
    guided.set_defaults(func=guide)
    projects = sub.add_parser("project", help="Guided presentation project")
    projects.add_argument("operation", choices=list(OPS))
    projects.add_argument("project_dir")
    projects.add_argument("--profile")
    projects.add_argument("-d","--data",help="JSON arguments or - for stdin")
    projects.add_argument("--deck",help="Existing slide-deck JSON")
    projects.set_defaults(func=cmd_project)
    p_tpl = sub.add_parser("templates", help="List available templates and themes")
    p_tpl.add_argument("--schema", action="store_true", help="Include full JSON schemas")
    p_tpl.set_defaults(func=cmd_templates)

    p_ren = sub.add_parser("render", help="Render JSON data into a self-contained HTML file")
    p_ren.add_argument("-t", "--template", required=True, choices=list(TEMPLATE_REGISTRY.keys()))
    p_ren.add_argument("-d", "--data", required=True, help="JSON file path or '-' for stdin")
    p_ren.add_argument("-o", "--output", required=True, help="Output .html file path")
    for name in ("preview", "gallery", "review"):
        studio = sub.add_parser(name, help={"preview": "Compare three slide designs", "gallery": "Browse all ten designs",
                                             "review": "Check slide repetition and text density"}[name])
        studio.add_argument("-d", "--data", required=True)
        if name != "review":
            studio.add_argument("--profile")
            studio.add_argument("-o", "--output", required=True)
            studio.add_argument("--no-date-stamp", action="store_true")
            studio.set_defaults(designs=None)
        if name == "preview":
            studio.add_argument("--designs", nargs=3, choices=list(DESIGNS), default=None)
        studio.set_defaults(func=cmd_studio)
    p_ren.add_argument("--design", choices=list(DESIGNS))
    p_ren.add_argument("--profile")
    p_ren.add_argument("--theme", choices=list(THEMES.keys()))
    p_ren.add_argument("--brand-color", help="Client primary brand hex color (e.g. #006B54) to auto-synthesize custom theme")
    p_ren.add_argument("--base-dir", help="Override directory for relative assets")
    p_ren.add_argument("--brand-file", help="Path to brand theme JSON generated by 'brand' subcommand")
    p_ren.add_argument("--audit", action="store_true", help="Run Chrome headless visual & layout audit gate after render")
    p_ren.add_argument("--no-embed-images", action="store_true")
    p_ren.add_argument("--export", choices=["pdf", "png"], help="Also export PDF or PNG right away")
    p_ren.add_argument("--preset", default="desktop", choices=list(VIEWPORT_PRESETS.keys()))
    p_ren.add_argument("--width", type=int)
    p_ren.add_argument("--height", type=int)
    p_ren.add_argument("--page", type=int, help="Slide page number (1-indexed) for slide-deck PNG export")
    p_ren.add_argument("--all-slides", action="store_true", help="Export every slide of a slide-deck as numbered PNG files")
    p_ren.add_argument("--no-date-stamp", action="store_true", help="Skip the production-date (YYYY-MM-DD) filename prefix")
    p_ren.set_defaults(func=cmd_render)

    p_aud = sub.add_parser("audit", help="Run Chrome headless visual & layout audit gate (overflow, orphan titles, SVG scale)")
    p_aud.add_argument("input", help="HTML file path")
    p_aud.add_argument("--preset", default="desktop", choices=list(VIEWPORT_PRESETS.keys()))
    p_aud.set_defaults(func=cmd_audit)

    p_brd = sub.add_parser("brand", help="Extract client brand palette from image/HTML/URL or hex and emit custom theme JSON + DESIGN.md")
    p_brd.add_argument("--source", help="Local image (PNG/JPG/SVG), local HTML, or website URL")
    p_brd.add_argument("--accent", help="Explicit primary brand hex color (e.g. #006B54)")
    p_brd.add_argument("--secondary", help="Optional secondary brand hex color")
    p_brd.add_argument("--hero-bg", help="Optional dark hero background hex color")
    p_brd.add_argument("--base", default="consulting-navy", choices=list(THEMES.keys()))
    p_brd.add_argument("--name", default="客户定制品牌主题")
    p_brd.add_argument("-o", "--output", help="Save reusable brand theme JSON to path")
    p_brd.add_argument("--logo", help="Embed local logo in the brand JSON")
    p_brd.add_argument("--design-md", help="Save DESIGN.md documentation to path")
    p_brd.set_defaults(func=cmd_brand)

    p_exp = sub.add_parser("export", help="Export an HTML file to PDF or PNG via local Chrome")
    p_exp.add_argument("input", help="Source .html file")
    p_exp.add_argument("-f", "--format", default="pdf", choices=["pdf", "png"])
    p_exp.add_argument("-o", "--output", help="Output .pdf or .png path")
    p_exp.add_argument("--preset", default="desktop", choices=list(VIEWPORT_PRESETS.keys()))
    p_exp.add_argument("--width", type=int)
    p_exp.add_argument("--height", type=int)
    p_exp.add_argument("--scale", type=float, default=2.0)
    p_exp.add_argument("--page", type=int, help="Slide page number (1-indexed) for slide-deck PNG export")
    p_exp.add_argument("--all-slides", action="store_true", help="Export every slide of a slide-deck as numbered PNG files")
    p_exp.add_argument("--no-date-stamp", action="store_true", help="Skip the production-date (YYYY-MM-DD) filename prefix")
    p_exp.set_defaults(func=cmd_export)

    p_val = sub.add_parser("validate", help="Validate an HTML file for self-contained compliance")
    p_val.add_argument("input", help="HTML file path")
    p_val.set_defaults(func=cmd_validate)

    p_doc = sub.add_parser("doctor", help="Check runtime & Chrome availability")
    p_doc.set_defaults(func=cmd_doctor)

    p_mcp = sub.add_parser("init-mcp", help="Generate portable mcp_config.json for the current installation path")
    p_mcp.add_argument("-o", "--output", help="Target mcp_config.json path (defaults to plugin root)")
    p_mcp.add_argument("--python", help="Optional explicit python3 binary path")
    p_mcp.set_defaults(func=cmd_init_mcp)

    p_deck = sub.add_parser("deck", help="Plan, edit, compare or preview slides using JSON arguments")
    p_deck.add_argument("operation", choices=list(OPERATIONS))
    p_deck.add_argument("-d", "--data", required=True, help="JSON arguments file or - for stdin")
    p_deck.add_argument("-o", "--output")
    p_deck.set_defaults(func=cmd_deck)
    for cmd in (p_brd, p_deck):
        cmd.add_argument("--no-date-stamp", action="store_true")
    for cmd in (p_ren, p_exp):
        cmd.add_argument("--force-export", action="store_true", help="Export despite a failed audit, retaining error status")
    p_ren.add_argument("--auto-fix", action="store_true", help="Audit and repair simple slides up to three times")
    p_ren.add_argument("--no-notes", action="store_true", help="Omit speaker notes from slide HTML only. Editable sources still contain them.")
    p_ren.add_argument("--save-source", action="store_true", help="Save editable .source.json alongside HTML")
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
