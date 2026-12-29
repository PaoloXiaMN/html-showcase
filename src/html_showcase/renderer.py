"""Self-contained single-file HTML builder with Executive Motion Engine & static validator."""

import base64
import hashlib
import html
import mimetypes
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .motion import motion_assets
from .templates import TEMPLATE_REGISTRY
from .templates.schemas import validate_input
from .designs import design_css, mixed_css
from .themes import THEMES, css_for_theme, resolve_theme

LARGE_IMAGE_WARN_BYTES = int(1.5 * 1024 * 1024)
LARGE_HTML_WARN_BYTES = 8 * 1024 * 1024

EXTERNAL_ASSET_RE = re.compile(
    r"""(?:
        <(?:script|img|source|iframe|video|audio|embed|track)\b[^>]+(?:src|srcset|poster)\s*=\s*["'](?:https?:)?//
      | <image\b[^>]+(?:xlink:)?href\s*=\s*["'](?:https?:)?//
      | <link\b[^>]+href\s*=\s*["'](?:https?:)?//
      | <object\b[^>]+data\s*=\s*["'](?:https?:)?//
      | @import\s+(?:url\()?["'](?:https?:)?//
      | url\(\s*["']?(?:https?:)?//
    )""",
    re.IGNORECASE | re.VERBOSE,
)
LOCAL_IMG_RE = re.compile(r"""(<img\b[^>]*?\bsrc\s*=\s*)(["'])([^"']+)\2""", re.IGNORECASE)
LOCAL_SVG_IMG_RE = re.compile(
    r"""(<image\b[^>]*?\b(?:xlink:)?href\s*=\s*)(["'])([^"']+)\2""",
    re.IGNORECASE,
)
LOCAL_CSS_URL_RE = re.compile(r"""(\burl\(\s*)(["']?)([^)"']+)\2(\s*\))""", re.IGNORECASE)
CLOSE_STYLE_RE = re.compile(r"</\s*style", re.IGNORECASE)


def embed_local_images(html_text: str, base_dir: Optional[str] = None) -> Dict[str, Any]:
    embedded = 0
    warnings: List[str] = []
    root = Path(base_dir) if base_dir else Path.cwd()

    def _to_data_uri(src: str) -> Optional[str]:
        nonlocal embedded
        cleaned = html.unescape(src.strip())
        lower = cleaned.lower()
        if not cleaned or lower.startswith(("data:", "http://", "https://", "//", "#", "about:", "blob:")):
            return None
        p = Path(cleaned)
        if not p.is_absolute():
            p = (root / p).resolve()
        try:
            exists = p.exists() and p.is_file()
        except OSError:
            exists = False
        if not exists:
            warnings.append(f"本地图片未找到，未内联：{src}")
            return None
        raw = p.read_bytes()
        if len(raw) > LARGE_IMAGE_WARN_BYTES:
            mb = len(raw) / (1024 * 1024)
            warnings.append(
                f"内联图片体积较大（{p.name}: {mb:.1f} MB > 1.5 MB），建议压缩后再嵌入以避免单文件 HTML 过大。"
            )
        mime, _ = mimetypes.guess_type(str(p))
        mime = mime or "application/octet-stream"
        b64 = base64.b64encode(raw).decode("ascii")
        embedded += 1
        return f"data:{mime};base64,{b64}"

    def _replace_attr(match: re.Match) -> str:
        prefix, quote, src = match.group(1), match.group(2), match.group(3)
        data_uri = _to_data_uri(src)
        return f"{prefix}{quote}{data_uri}{quote}" if data_uri else match.group(0)

    def _replace_css_url(match: re.Match) -> str:
        prefix, quote, src, suffix = match.group(1), match.group(2), match.group(3), match.group(4)
        data_uri = _to_data_uri(src)
        if not data_uri:
            return match.group(0)
        q = quote or '"'
        return f"{prefix}{q}{data_uri}{q}{suffix}"

    result = LOCAL_IMG_RE.sub(_replace_attr, html_text)
    result = LOCAL_SVG_IMG_RE.sub(_replace_attr, result)
    result = LOCAL_CSS_URL_RE.sub(_replace_css_url, result)
    return {"html": result, "embedded_count": embedded, "warnings": warnings}


def validate_html(html_text: str) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    if not html_text or not html_text.strip():
        errors.append("HTML 内容为空。")
        return {"ok": False, "errors": errors, "warnings": warnings}

    cdn_matches = EXTERNAL_ASSET_RE.findall(html_text)
    if cdn_matches:
        errors.append(
            f"检测到 {len(cdn_matches)} 处外部资源引用（脚本/样式/图片/字体，可能导致离线或内网打开白屏、裂图），"
            "请改为本地图片（渲染时自动内联 base64）、内联样式或 SVG。"
        )

    if "<title>" not in html_text.lower():
        warnings.append("缺少 <title> 标签。")
    if "<body" not in html_text.lower():
        errors.append("缺少 <body> 标签。")

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings}


def _sanitize_extra_css(raw_css: Any) -> str:
    if not raw_css:
        return ""
    return CLOSE_STYLE_RE.sub(r"<\\/style", str(raw_css))


def _local_brand_css(data):
    """Match a trusted local stylesheet to an embedded logo, never a deck-supplied path."""
    logo = data.get("logo")
    if not isinstance(logo, str) or not logo.startswith("data:image/"):
        return ""
    from .profiles import _home
    key = hashlib.sha256(logo.encode()).hexdigest()
    path = _home().parent / "brand-styles" / (key + ".css")
    if path.is_symlink() or not path.is_file():
        return ""
    return _sanitize_extra_css(path.read_text(encoding="utf-8"))


def render_document(
    template: str,
    data: Dict[str, Any],
    theme: Optional[str] = None,
    output_path: Optional[str] = None,
    embed_images: bool = True,
    base_dir: Optional[str] = None,
    theme_overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if template not in TEMPLATE_REGISTRY:
        raise ValueError(
            f"未知模板 '{template}'，可用模板：{', '.join(TEMPLATE_REGISTRY.keys())}"
        )
    if theme is None:
        theme="editorial"
        if template=="slide-deck" and isinstance(data,dict) and not theme_overrides:
            from .advisor import business_default
            from .designs import DESIGNS
            data=business_default(data)
            theme=(data.get("brand_theme") or {}).get("base") or (data.get("_showcase") or {}).get("theme")
            if not theme:
                theme=DESIGNS[data["design"]][1] if data.get("design") in DESIGNS else "editorial"
    if theme not in THEMES:
        raise ValueError(f"未知主题 '{theme}'，可用主题：{', '.join(THEMES.keys())}")

    raw_data = data
    from .facts import resolve_facts
    data, ledger = resolve_facts(raw_data)
    validate_input(data, TEMPLATE_REGISTRY[template]["schema"])
    effective_overrides = theme_overrides or data.get("brand_theme") or data.get("theme_overrides")
    is_deck = template == "slide-deck"
    brand_css = _local_brand_css(data) if is_deck else ""
    # SVG charts resolve their colors before the browser applies CSS.
    palette = re.search(r"--chart-palette:\s*(#[0-9A-Fa-f]{6}(?:,#[0-9A-Fa-f]{6}){1,11});", brand_css)
    if palette and not (effective_overrides or {}).get("chart_palette"):
        effective_overrides = dict(effective_overrides or {}, chart_palette=palette[1])
    tokens = resolve_theme(theme, effective_overrides)
    entry = TEMPLATE_REGISTRY[template]
    render_data = data
    templates, bindings = [], []
    if ledger["total"] and data.get("editable", True) and data.get("include_notes") is not False:
        from .editor_sync import mark_text_bindings, attach_text_bindings
        render_data = mark_text_bindings(raw_data, data, templates)
    body_html = entry["renderer"](render_data, theme, palette=tokens["chart_palette"].split(","))
    if templates:
        body_html, bindings = attach_text_bindings(body_html, templates)
    base_css = css_for_theme(tokens, is_deck)
    if is_deck and data.get("design_map"):
        base_css += mixed_css(data)
    elif is_deck and data.get("design"):
        base_css += design_css(data["design"])
    if is_deck and data.get("typography"):
        from .profiles import typography_css
        base_css += typography_css(data["typography"])
    if is_deck:
        from .photos import CSS as photo_css
        if data.get("editable",True) or data.get("cover_inset") or any(
                s.get("layout")=="photo" or s.get("photos") or s.get("inset_photo") for s in data["slides"]):
            base_css += photo_css
        from .business import LAYOUTS, CSS
        if any(s.get("layout") in LAYOUTS for s in data.get("slides", [])):
            base_css += CSS
    motion_css, motion_js = motion_assets(body_html, freeform=template == "freeform")
    if is_deck and any(s.get("walkthrough") for s in data.get("slides", [])):
        from .walkthrough import CSS as walk_css, SCRIPT
        base_css += walk_css
        motion_js += SCRIPT
    base_css += brand_css
    extra_css = _sanitize_extra_css(data.get("extra_css"))
    page_title = html.escape(str(data.get("title") or entry["title"]))
    layout_attr = ' data-layout="slide-deck"' if is_deck else ' data-layout="document"'

    if not is_deck and data.get("editable", True):
        from .text_editor import EDITOR
        body_html += EDITOR

    height_probe_js = (
        ""
        if is_deck
        else """<script>
(function(){
  function m(){
    var h = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
    document.documentElement.setAttribute('data-doc-height', String(h));
  }
  m(); window.addEventListener('load', m);
})();
</script>"""
    )

    full_html = f"""<!DOCTYPE html>
<html lang="zh-CN"{layout_attr}>
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{page_title}</title>
<style>
{base_css}
{motion_css}
{extra_css}
</style>
</head>
<body>
{body_html}
{motion_js}
{height_probe_js}
</body>
</html>
"""

    if is_deck and (data.get("typography") or (data.get("design") and effective_overrides)):
        import json
        hints=dict(data.get("typography") or {})
        hints["theme"]=(effective_overrides or {}).get("base") or theme
        if data.get("design_map"):
            hints["map"]=json.dumps(data["design_map"])
        if data.get("design"):
            hints["design"]=data["design"]
        metadata="".join(f'<meta name="hs-{k}" content="{html.escape(str(v), quote=True)}">' for k,v in hints.items())
        full_html=full_html.replace("</head>",metadata+"</head>",1)
    if raw_data.get("editable", True):
        from .editor_sync import pack_editable_source
        source_tag = pack_editable_source(template, raw_data, theme, bindings)
        full_html = full_html.replace("</head>", source_tag + "</head>", 1)
    img_warnings: List[str] = []
    embedded_images = 0
    if embed_images:
        img_res = embed_local_images(full_html, base_dir=base_dir)
        full_html = img_res["html"]
        embedded_images = img_res["embedded_count"]
        img_warnings = img_res["warnings"]

    validation = validate_html(full_html)
    if ledger["needs_review"]:
        validation["warnings"].append("数据变更后需复核出处：" + "、".join(ledger["needs_review"]))
    if ledger["pending"]:
        validation["warnings"].append(
            f"证据账本含 {len(ledger['pending'])} 项待核实数据（{', '.join(ledger['pending'])}），对外定稿前请核实。"
        )
    for warning in img_warnings:
        if warning.startswith("本地图片未找到"):
            validation["errors"].append(warning)
            validation["ok"] = False
        else:
            validation["warnings"].append(warning)

    html_bytes = len(full_html.encode("utf-8"))
    if html_bytes > LARGE_HTML_WARN_BYTES:
        mb = html_bytes / (1024 * 1024)
        validation["warnings"].append(
            f"生成的单文件 HTML 体积较大（{mb:.1f} MB > 8 MB），建议压缩内联图片以提升打开速度。"
        )

    preflight = {}
    if is_deck:
        from .preflight import evidence, privacy
        preflight["evidence"] = evidence(raw_data)
        from .visual_director import review
        from .editorial import review_copy
        preflight["copy"] = review_copy(data)
        preflight["images"] = review(data)
        if data.get("include_notes") is False and any(
                f["type"] in ("missing-photo","ai-evidence") for f in preflight["images"]["findings"]):
            preflight["blocked_images"] = True
            validation["ok"] = False
            validation["errors"].append("请补齐客户版图片，真实案例或实机证据不得使用 AI 概念图")
        if data.get("include_notes") is False:
            check = privacy(full_html, raw_data)
            preflight["privacy"] = check
            if preflight.get("blocked_images"):
                full_html = None
                output_path = None
            if check["issues"]:
                validation["ok"] = False
                validation["errors"].append("客户版隐私检查未通过：" + ", ".join(check["issues"]))
                full_html = None
                output_path = None
    written_path = None
    if output_path:
        out = Path(output_path).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(full_html, encoding="utf-8")
        written_path = str(out)

    return {
        "ok": validation["ok"],
        "template": template,
        "theme": theme,
        "output_path": written_path,
        "bytes": html_bytes,
        "embedded_images": embedded_images,
        "preflight": preflight,
        "errors": validation["errors"],
        "warnings": validation["warnings"],
        "html": full_html if not output_path else None,
    }
