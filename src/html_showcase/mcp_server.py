"""Zero-dependency Model Context Protocol (MCP) server over stdio (JSON-RPC 2.0)."""

import json
import sys
from pathlib import Path
from typing import Any, BinaryIO, Dict, Optional

from . import __version__
from .profiles import ACTIONS, apply_settings, load_profile, profile
from .projects import FIELDS as PROJECT_FIELDS, OPS, project
from .checks import audit_file, catalog, doctor
from .exporter import VIEWPORT_PRESETS, extract_brand_theme
from .editor_sync import sync_edited_html
from .renderer import validate_html
from .templates import TEMPLATE_REGISTRY
from .utils import production_dated_path
from .studio import preview_designs
from .designs import DESIGNS
from .themes import THEMES
from .workflow import deliver, export_checked
from .library import brand_kit
from .decks import FIELDS as DECK_FIELDS, OPERATIONS, operate

PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "list_templates",
        "description": "列出所有可用的商务 HTML 模板、主题及各模板的 JSON 数据结构（Schema）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_schema": {
                    "type": "boolean",
                    "description": "是否返回完整 JSON Schema（默认 true）",
                    "default": True,
                }
            },
        },
    },
    {
        "name": "render_html",
        "description": "将结构化商务数据（或自由 HTML 片段）渲染为离线单文件自包含 HTML（零外部 CDN，内置响应式与打印分页保护），可选一站式串联视觉门禁（audit）与 PDF/PNG 导出（export）。",
        "inputSchema": {
            "type": "object",
            "required": ["template", "data", "output_path"],
            "properties": {
                "template": {
                    "type": "string",
                    "enum": list(TEMPLATE_REGISTRY.keys()),
                    "description": "模板名：client-proposal | slide-deck | diagnostic-report | roadmap-blueprint | executive-brief | comparison-matrix | kpi-dashboard | freeform",
                },
                "data": {
                    "type": "object",
                    "description": "符合所选模板 Schema 的 JSON 数据对象",
                },
                "output_path": {
                    "type": "string",
                    "description": "输出的 .html 文件绝对路径或相对路径",
                },
                "theme": {
                    "type": "string",
                    "enum": list(THEMES.keys()),
                    "description": "视觉主题：tech-keynote（科技发布会 · 微网格光晕毛玻璃）| consulting-navy（投行深蓝）| editorial（咨询纸感）| executive-dark（深海暗色）| clean-light（极简打印白）",
                },
                "brand_theme": {
                    "type": "object",
                    "description": "可选客户品牌定制覆盖（如 {\"accent\": \"#006B54\", \"name\": \"客户VI绿\"}，自动合成满足 WCAG 对比度的全套主题与图表色阶）",
                },
                "embed_images": {
                    "type": "boolean",
                    "default": True,
                    "description": "是否自动将本地图片转 base64 内联进 HTML",
                },
                "base_dir": {
                    "type": "string",
                    "description": "本地图片相对路径的解析基准目录；不传时默认取 output_path 所在目录（避免按进程工作目录解析导致裂图）",
                },
                "audit": {
                    "type": "boolean",
                    "default": False,
                    "description": "渲染后是否立即运行 Chrome 视觉与排版门禁",
                },
                "export": {
                    "type": "string",
                    "enum": ["pdf", "png"],
                    "description": "可选：渲染后立即导出为 pdf 或 png",
                },
                "preset": {
                    "type": "string",
                    "enum": list(VIEWPORT_PRESETS.keys()),
                    "default": "desktop",
                    "description": "门禁/导出视口预设",
                },
                "width": {"type": "integer", "description": "自定义 PNG 宽度（px）"},
                "height": {"type": "integer", "description": "自定义 PNG 高度（px）"},
                "scale": {"type": "number", "default": 2.0, "description": "PNG 设备缩放倍率"},
                "page": {"type": "integer", "description": "仅 slide-deck PNG 有效：导出指定页码（从 1 开始）"},
                "all_slides": {"type": "boolean", "default": False, "description": "仅 slide-deck PNG 有效：是否逐页导出全部胶片为 PNG"},
                "no_date_stamp": {"type": "boolean", "default": False, "description": "跳过交付物命名规则的制作日期前缀（YYYY-MM-DD）"},
            },
        },
    },
    {
        "name": "export_asset",
        "description": "使用本机 Chrome/Edge Headless 将 HTML 文件导出为可对外分享的 PDF 或高分 PNG 图片（支持桌面/手机视口及 slide-deck 指定页/逐页 PNG 导出）。",
        "inputSchema": {
            "type": "object",
            "required": ["html_path", "format"],
            "properties": {
                "html_path": {"type": "string", "description": "源 .html 文件路径"},
                "format": {
                    "type": "string",
                    "enum": ["pdf", "png"],
                    "description": "导出格式：pdf 或 png",
                },
                "output_path": {
                    "type": "string",
                    "description": "可选输出文件路径（不传则默认与 HTML 同目录同名）",
                },
                "preset": {
                    "type": "string",
                    "enum": list(VIEWPORT_PRESETS.keys()),
                    "default": "desktop",
                    "description": "PNG 视口预设：desktop(1200x1600) | mobile(520x1800) | slide(1280x720) | card(820x1200)",
                },
                "width": {"type": "integer", "description": "自定义 PNG 宽度（px）"},
                "height": {"type": "integer", "description": "自定义 PNG 高度（px）"},
                "scale": {"type": "number", "default": 2.0, "description": "设备缩放倍率（默认 2.0 高清屏）"},
                "page": {"type": "integer", "description": "仅 slide-deck PNG 有效：指定导出第几页（从 1 开始）"},
                "all_slides": {"type": "boolean", "default": False, "description": "仅 slide-deck PNG 有效：是否逐页导出整套胶片为 PNG"},
                "no_date_stamp": {"type": "boolean", "default": False, "description": "跳过交付物命名规则的制作日期前缀（YYYY-MM-DD）"},
            },
        },
    },
    {
        "name": "validate_html",
        "description": "静态校验指定 HTML 文件是否满足离线交付规范（无外部 CDN 引用、结构完整）。",
        "inputSchema": {
            "type": "object",
            "required": ["html_path"],
            "properties": {
                "html_path": {"type": "string", "description": "待校验的 .html 文件路径"}
            },
        },
    },
    {
        "name": "audit_html",
        "description": "启动本机 Chrome Headless 执行视觉与排版自动门禁（实测 16:9 每页纵向/横向溢出、标题孤字换行、裂图、文字过载与 SVG 字号比例）。",
        "inputSchema": {
            "type": "object",
            "required": ["html_path"],
            "properties": {
                "html_path": {"type": "string", "description": "待巡检的 .html 文件路径"},
                "preset": {
                    "type": "string",
                    "enum": list(VIEWPORT_PRESETS.keys()),
                    "default": "desktop",
                    "description": "文档布局巡检视口（slide-deck 自动锁定 1280x720）",
                },
            },
        },
    },
    {
        "name": "extract_brand_theme",
        "description": "从客户官网 URL、本地 Logo/PPT 截图或主品牌色值一键提取配色，合成满足 WCAG 对比度的定制主题 Token 与 DESIGN.md。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "客户 Logo/PPT 截图路径、本地 HTML 路径或官网 URL"},
                "accent": {"type": "string", "description": "直接指定的客户主品牌色（如 #006B54）"},
                "secondary": {"type": "string", "description": "可选辅助品牌色"},
                "hero_bg": {"type": "string", "description": "可选深色封面背景色"},
                "base_theme": {
                    "type": "string",
                    "enum": list(THEMES.keys()),
                    "default": "consulting-navy",
                    "description": "底层基准主题",
                },
                "name": {"type": "string", "default": "客户定制品牌主题", "description": "定制主题名称"},
            },
        },
    },
    {
        "name": "doctor",
        "description": "诊断当前运行环境：检查 Python 版本、本机 Chrome/Edge 检测与真实无头启动状态、以及可用模板与主题。",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


for tool in TOOLS:
    props = tool["inputSchema"]["properties"]
    if tool["name"] in ("render_html", "export_asset"):
        props["force_export"] = {"type": "boolean", "description": "检查未通过也导出，仍保留失败标记"}
    if tool["name"] == "extract_brand_theme":
        props["logo"] = {"type": "string", "description": "内嵌本地 Logo，返回可复用 brand_kit"}
    if tool["name"] == "render_html":
        props["profile"] = {"type": "string"}
        props["design"] = {"type": "string", "enum": list(DESIGNS)}
        props["brand_kit"] = {"type": "object", "description": "含 brand_theme 与内嵌 logo 的品牌包"}
        props["auto_fix"] = {"type": "boolean", "description": "最多三轮自动拆页或收紧排版，仅限 slide-deck"}
        props["no_notes"] = {"type": "boolean", "description": "演示 HTML 不写入讲者备注。可编辑源稿仍含备注。"}
        props["save_source"] = {"type": "boolean", "description": "保存可编辑 .source.json"}

TOOLS.append({"name": "design_profile", "description": "本机命名偏好和企业品牌。learn 从指定项目统计偏好，inspect 仅读，save 保存新版本，list/show 查询，restore 另存旧版，export 导出独立目录。",
              "inputSchema": {"type": "object", "required": ["action"], "properties": {
                  "action": {"type": "string", "enum": list(ACTIONS)},
                  "projects": {"type": "array", "items": {"type": "string"}}, "inherit": {"type": "string"},
                  "settings": {"type": "object", "description": "design, design_map, theme, visual, editing, outputs, start_view, accent, secondary, hero_bg, bg, font, cover_px, title_px, margin, radius"},
                  "version": {"type": "integer", "minimum": 1},
                  **{k: {"type": "string"} for k in ("name", "source", "project_dir", "logo", "output_dir")}}}})
TOOLS.append({"name": "preview_designs", "description": "生成三种视觉方案或十五款画廊 HTML，默认不含讲稿",
              "inputSchema": {"type": "object", "required": ["data", "output_path"], "properties": {
                  "data": {"type": "object"}, "output_path": {"type": "string"}, "base_dir": {"type": "string"},
                  "profile": {"type": "string"}, "gallery": {"type": "boolean"}, "no_date_stamp": {"type": "boolean"},
                  "designs": {"type": "array", "minItems": 3, "maxItems": 3, "uniqueItems": True,
                              "items": {"type": "string", "enum": list(DESIGNS)}}}}})
TOOLS.append({
    "name": "deck_studio",
    "description": "单稿策划、逐页编辑、拆页、重排、快照版本管理与对照报告（聚合 plan_deck / review_deck / insert_slide / update_slide / duplicate_slide / delete_slide / split_slide / reorder_slides / preview_slide / save_version / list_versions / restore_version / compare_versions）。",
    "inputSchema": {
        "type": "object",
        "required": ["operation"],
        "properties": {
            "operation": {
                "type": "string",
                "enum": list(OPERATIONS),
                "description": "；".join(f"{k}: {v[0]}" for k, v in OPERATIONS.items()),
            },
            **DECK_FIELDS,
        },
    },
})
_PROJECT_EXTRA_STRINGS = ("title", "base_dir", "profile", "cycle_id", "review_id", "candidate_id", "stop_reason")
TOOLS.append({
    "name": "manage_project",
    "description": "演示项目全流程管理：图文导演（visual_director）、需求访谈、叙事分镜、视觉提案、内容锁定、证据账本（update_facts）、七维总监评审、多轮复评（quality_cycle）与客户/内部双版打包交付。",
    "inputSchema": {
        "type": "object",
        "required": ["operation", "project_dir"],
        "properties": {
            "operation": {
                "type": "string",
                "enum": list(OPS),
                "description": "；".join(f"{k}: {v[0]}" for k, v in OPS.items()),
            },
            "project_dir": {"type": "string", "description": "项目目录路径"},
            **{k: {"type": "string"} for k in _PROJECT_EXTRA_STRINGS},
            **PROJECT_FIELDS,
        },
    },
})
TOOLS.append({
    "name": "sync_edited_html",
    "description": "将用户在浏览器中编辑和微调排版后的 HTML 文件（配图与裁切、文字、积木增删、图表改数、截图热点坐标、证据账本、分栏比例、缩放、讲者备注）无损提取并回写至 JSON 源稿或演示项目。",
    "inputSchema": {
        "type": "object",
        "required": ["html_path"],
        "properties": {
            "html_path": {"type": "string", "description": "浏览器另存或修改后的 .html 文件路径"},
            "project_dir": {"type": "string", "description": "可选：目标演示项目目录（自动校验 locks、保存快照并更新 deck.json 与 STORYBOARD.md）"},
            "source_path": {"type": "string", "description": "可选：原 .json / .source.json 路径（用于合并保留 --no-notes 脱敏版未携带的讲稿与证据账本）"},
            "output_path": {"type": "string", "description": "可选：另存结构化 .json 的输出路径"},
            "apply": {"type": "boolean", "default": True, "description": "设为 false 时仅预检差异与锁定冲突，不写入文件"},
            "no_date_stamp": {"type": "boolean", "default": False, "description": "跳过 output_path 的制作日期前缀"},
        },
    },
})


def _call_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    if name == "design_profile":
        return profile(args["action"], args)
    if name == "manage_project":
        op = args.get("operation")
        if op not in OPS:
            raise ValueError(f"未知项目操作 '{op}'，可选：{', '.join(OPS)}")
        return project(op, {k: v for k, v in args.items() if k != "operation"})
    if name in OPS:
        return project(name, args)
    if name == "deck_studio":
        op = args.get("operation")
        if op not in OPERATIONS:
            raise ValueError(f"未知单稿操作 '{op}'，可选：{', '.join(OPERATIONS)}")
        return operate(op, {k: v for k, v in args.items() if k != "operation"})
    if name == "preview_designs":
        path = args["output_path"]
        if not args.get("no_date_stamp"):
            path = production_dated_path(path)
        data=args["data"]
        if args.get("profile"):
            data=apply_settings(data,load_profile(args["profile"])["settings"])
        return preview_designs(data, path, args.get("designs"), args.get("base_dir"),
                               args.get("gallery", False))
    if name == "list_templates":
        return catalog(args.get("include_schema", True), include_chrome=True)

    if name in OPERATIONS:
        return operate(name, args)
    if name == "render_html":
        base = (args.get("base_dir") or args["data"].get("_showcase", {}).get("base_dir")
                or str(Path(args["output_path"]).expanduser().resolve().parent))
        return deliver(dict(args, base_dir=base))
    if name == "export_asset":
        return export_checked(args)

    if name == "validate_html":
        p = Path(args["html_path"]).expanduser().resolve()
        return validate_html(p.read_text(encoding="utf-8"))

    if name == "audit_html":
        return audit_file(args["html_path"], args.get("preset", "desktop"))

    if name == "extract_brand_theme":
        result = extract_brand_theme(
            source=args.get("source"),
            accent=args.get("accent"),
            secondary=args.get("secondary"),
            hero_bg=args.get("hero_bg"),
            base_theme=args.get("base_theme", "consulting-navy"),
            name=args.get("name", "客户定制品牌主题"),
        )

        result["brand_kit"] = brand_kit(result, args.get("logo"))
        return result

    if name == "doctor":
        return doctor()
    if name == "sync_edited_html":
        return sync_edited_html(
            html_path=args["html_path"],
            source_path=args.get("source_path"),
            output_path=args.get("output_path"),
            project_dir=args.get("project_dir"),
            apply=args.get("apply", True),
            no_date_stamp=args.get("no_date_stamp", False),
        )

    raise ValueError(f"Unknown tool: {name}")


def _write_message(msg: Dict[str, Any], use_content_length: bool = False, stdout: Optional[BinaryIO] = None) -> None:
    out = stdout or sys.stdout.buffer
    raw = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    if use_content_length:
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        out.write(header + raw)
    else:
        out.write(raw + b"\n")
    out.flush()


def _handle_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not isinstance(req, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request: expected JSON object"},
        }

    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    # Notifications have no id -> no response
    if req_id is None:
        return None

    try:
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "html-showcase", "version": __version__},
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

        if method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments") or {}
            try:
                result = _call_tool(tool_name, tool_args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}
                        ],
                        "isError": result.get("ok") is False,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)}],
                        "isError": True,
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    except Exception as exc:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32603, "message": str(exc)},
        }


def _parse_error_response(detail: str) -> Dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": -32700, "message": f"Parse error: {detail}"},
    }


def serve_stdio(stdin: Optional[BinaryIO] = None, stdout: Optional[BinaryIO] = None) -> int:
    in_stream = stdin or sys.stdin.buffer
    out_stream = stdout or sys.stdout.buffer

    while True:
        line = in_stream.readline()
        if not line:
            break
        stripped = line.strip()
        if not stripped:
            continue

        # Detect HTTP/LSP-style header framing regardless of header order (e.g. Content-Type before Content-Length)
        is_header = not stripped.startswith((b"{", b"[")) and b":" in stripped
        if is_header:
            headers: Dict[str, str] = {}
            cur_line = stripped
            while cur_line:
                if b":" in cur_line:
                    k, v = cur_line.split(b":", 1)
                    headers[k.decode("ascii", errors="ignore").strip().lower()] = v.decode("ascii", errors="ignore").strip()
                nxt = in_stream.readline()
                if not nxt or nxt in (b"\r\n", b"\n"):
                    break
                cur_line = nxt.strip()

            cl_raw = headers.get("content-length")
            if not cl_raw or not cl_raw.isdigit():
                _write_message(_parse_error_response("missing or invalid Content-Length header"), use_content_length=True, stdout=out_stream)
                continue
            length = int(cl_raw)
            body = in_stream.read(length)
            try:
                req = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                _write_message(_parse_error_response(str(exc)), use_content_length=True, stdout=out_stream)
                continue
            resp = _handle_request(req)
            if resp is not None:
                _write_message(resp, use_content_length=True, stdout=out_stream)
        else:
            try:
                req = json.loads(stripped.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                _write_message(_parse_error_response(str(exc)), use_content_length=False, stdout=out_stream)
                continue
            resp = _handle_request(req)
            if resp is not None:
                _write_message(resp, use_content_length=False, stdout=out_stream)
    return 0


if __name__ == "__main__":
    raise SystemExit(serve_stdio())
