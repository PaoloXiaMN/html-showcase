"""Shared read-only operations for the CLI and MCP adapters."""
import sys
from pathlib import Path

from . import __version__
from .charts import SUPPORTED_CHART_TYPES
from .designs import DESIGNS
from .exporter import audit_html, chrome_launch_diagnostics, find_chrome
from .renderer import validate_html
from .templates import TEMPLATE_REGISTRY
from .themes import THEMES


def catalog(include_schema, *, include_chrome=False):
    fields = ("title", "description", "schema") if include_schema else ("title", "description")
    return {
        "designs": DESIGNS,
        "chart_types": SUPPORTED_CHART_TYPES,
        "themes": {key: theme["label"] for key, theme in THEMES.items()},
        **({"chrome_binary": find_chrome()} if include_chrome else {}),
        "templates": {
            key: {field: template[field] for field in fields}
            for key, template in TEMPLATE_REGISTRY.items()
        },
    }


def audit_file(path, preset):
    path = Path(path).expanduser().resolve()
    from .preflight import inspect_saved
    source = path.read_text(encoding="utf-8")
    static = validate_html(source)
    preflight = inspect_saved(source)
    visual = audit_html(str(path), preset=preset)
    return {
        "ok": static["ok"] and visual["ok"] and not preflight.get("privacy",{}).get("issues"),
        "preflight": preflight,
        "score": visual.get("score", 100),
        "layout": visual.get("layout"),
        "pages_audited": visual.get("pages_audited"),
        "static_errors": static["errors"],
        "static_warnings": static["warnings"],
        "visual_errors": visual["errors"],
        "visual_warnings": visual["warnings"],
        "metrics": visual.get("metrics", []),
        "consistency": visual.get("consistency", {}),
    }


def doctor():
    chrome = find_chrome()
    diag = chrome_launch_diagnostics(chrome) if chrome else {
        "launch_ok": False, "no_sandbox_fallback": False, "detail": "未检测到本机浏览器"
    }
    return {
        "ok": bool(chrome and diag["launch_ok"]),
        "version": __version__,
        "python": sys.version.split()[0],
        "chrome_detected": bool(chrome),
        "chrome_binary": chrome,
        "chrome_launch_ok": diag["launch_ok"],
        "chrome_no_sandbox_fallback": diag["no_sandbox_fallback"],
        "chrome_error": diag["detail"],
        "templates": list(TEMPLATE_REGISTRY),
        "themes": list(THEMES),
    }
