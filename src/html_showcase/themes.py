"""Consulting-grade CSS themes, brand token synthesis, financial typography, responsive & print engineering."""

import colorsys
import re
from typing import Any, Dict, Optional, Tuple

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _normalize_hex(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = str(val).strip()
    m = _HEX_RE.match(s)
    if not m:
        return None
    raw = m.group(1)
    if len(raw) == 3:
        raw = "".join(c * 2 for c in raw)
    return f"#{raw.upper()}"


def _hex_to_rgb(hx: str) -> Tuple[int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _mix_hex(c1: str, c2: str, ratio_c2: float) -> str:
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    t = max(0.0, min(1.0, ratio_c2))
    return _rgb_to_hex((r1 * (1 - t) + r2 * t, g1 * (1 - t) + g2 * t, b1 * (1 - t) + b2 * t))


def _rel_luminance(hx: str) -> float:
    def _lin(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = _hex_to_rgb(hx)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    la = _rel_luminance(hex_a)
    lb = _rel_luminance(hex_b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def _darken_until_contrast(hx: str, against: str = "#FFFFFF", min_ratio: float = 4.6) -> str:
    if contrast_ratio(hx, against) >= min_ratio:
        return hx
    r, g, b = (c / 255.0 for c in _hex_to_rgb(hx))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    for step in range(1, 40):
        nl = max(0.10, l * (1.0 - step * 0.035))
        nr, ng, nb = colorsys.hls_to_rgb(h, nl, min(0.88, s * 1.05))
        cand = _rgb_to_hex((nr * 255, ng * 255, nb * 255))
        if contrast_ratio(cand, against) >= min_ratio:
            return cand
    return _mix_hex(hx, "#0B1524", 0.55)


def _lighten_until_contrast(hx: str, against: str = "#0E1729", min_ratio: float = 4.6) -> str:
    if contrast_ratio(hx, against) >= min_ratio:
        return hx
    r, g, b = (c / 255.0 for c in _hex_to_rgb(hx))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    for step in range(1, 40):
        nl = min(0.86, l + step * 0.025)
        nr, ng, nb = colorsys.hls_to_rgb(h, nl, min(0.92, max(0.35, s * 1.08)))
        cand = _rgb_to_hex((nr * 255, ng * 255, nb * 255))
        if contrast_ratio(cand, against) >= min_ratio:
            return cand
    return _mix_hex(hx, "#FFFFFF", 0.55)


def _safe_rgb_triplet(val: str, fallback: str = "56, 189, 248") -> str:
    hx = _normalize_hex(val)
    if not hx:
        return fallback
    r, g, b = _hex_to_rgb(hx)
    return f"{r}, {g}, {b}"


def _harmonize_dark_hero(accent: str) -> str:
    r, g, b = (c / 255.0 for c in _hex_to_rgb(accent))
    h, _l, s = colorsys.rgb_to_hls(r, g, b)
    # Deep executive background infused with the brand's hue (low luminance, restrained saturation)
    nr, ng, nb = colorsys.hls_to_rgb(h, 0.115, min(0.42, max(0.18, s * 0.55)))
    return _rgb_to_hex((nr * 255, ng * 255, nb * 255))

THEMES: Dict[str, Dict[str, str]] = {
    "editorial": {
        "label": "咨询纸感（默认 · 暖白深海蓝）",
        "bg": "#F4F3EE",
        "surface": "#FFFFFF",
        "surface_alt": "#ECEAE2",
        "hero_bg": "#0B1524",
        "hero_ink": "#F4F7FB",
        "hero_muted": "#9FB2C7",
        "ink": "#0F1D2D",
        "ink_soft": "#33475B",
        "muted": "#647687",
        "border": "#D8DEE4",
        "border_strong": "#B8C3CE",
        "accent": "#0F766E",
        "accent_soft": "#E6F4F1",
        "accent_ink": "#0B5C56",
        "bar_muted": "#94A7B8",
        "secondary": "#1E4E8C",
        "warn": "#B45309",
        "warn_soft": "#FEF3C7",
        "danger": "#B91C1C",
        "danger_soft": "#FEE2E2",
        "success": "#0F766E",
        "success_soft": "#E6F4F1",
        "shadow": "0 1px 3px rgba(11, 21, 36, 0.05)",
        # Cohesive consulting palette (deep navy -> slate blue -> teal -> steel -> warm ochre)
        "chart_palette": "#0F2942,#1E4E8C,#0F766E,#5B7691,#B45309,#64748B",
    },
    "consulting-navy": {
        "label": "投行深蓝（麦肯锡/投研风）",
        "bg": "#F7F8FA",
        "surface": "#FFFFFF",
        "surface_alt": "#EEF1F6",
        "hero_bg": "#0F213A",
        "hero_ink": "#FFFFFF",
        "hero_muted": "#A8BCD4",
        "ink": "#111827",
        "ink_soft": "#374151",
        "muted": "#6B7280",
        "border": "#DFE3EA",
        "border_strong": "#BAC3D0",
        "accent": "#1D4ED8",
        "accent_soft": "#EFF6FF",
        "accent_ink": "#1E40AF",
        "bar_muted": "#9CA9BC",
        "secondary": "#0F213A",
        "warn": "#B45309",
        "warn_soft": "#FFFBEB",
        "danger": "#B91C1C",
        "danger_soft": "#FEF2F2",
        "success": "#047857",
        "success_soft": "#ECFDF5",
        "shadow": "0 1px 2px rgba(15, 33, 58, 0.04)",
        "chart_palette": "#0F213A,#1D4ED8,#3B71CA,#64748B,#0F766E,#B45309",
    },
    "executive-dark": {
        "label": "深海暗色（大屏/投屏看板）",
        "bg": "#0A121E",
        "surface": "#101D2E",
        "surface_alt": "#16263B",
        "hero_bg": "#060B13",
        "hero_ink": "#F1F6FC",
        "hero_muted": "#8FA6BF",
        "ink": "#ECF3FA",
        "ink_soft": "#C0D0E0",
        "muted": "#8298B0",
        "border": "#1F3248",
        "border_strong": "#2E4865",
        "accent": "#4FD1C5",
        "accent_soft": "rgba(79, 209, 197, 0.12)",
        "accent_ink": "#5EEAD4",
        "bar_muted": "#36506C",
        "secondary": "#60A5FA",
        "warn": "#F59E0B",
        "warn_soft": "rgba(245, 158, 11, 0.14)",
        "danger": "#F87171",
        "danger_soft": "rgba(248, 113, 113, 0.14)",
        "success": "#4FD1C5",
        "success_soft": "rgba(79, 209, 197, 0.12)",
        "shadow": "0 4px 18px rgba(0, 0, 0, 0.28)",
        "chart_palette": "#4FD1C5,#60A5FA,#38BDF8,#818CF8,#F59E0B,#64748B",
        "is_dark": "1",
    },
    "tech-keynote": {
        "label": "科技发布会（微网格光晕 · 精密毛玻璃）",
        "bg": "#070B14",
        "surface": "#0E1729",
        "surface_alt": "#142038",
        "hero_bg": "#04070F",
        "hero_ink": "#F8FAFC",
        "hero_muted": "#94A3B8",
        "ink": "#F1F5F9",
        "ink_soft": "#CBD5E1",
        "muted": "#8B9DB5",
        "border": "#1E2E4A",
        "border_strong": "#2E466D",
        "accent": "#38BDF8",
        "accent_soft": "rgba(56, 189, 248, 0.14)",
        "accent_ink": "#7DD3FC",
        "bar_muted": "#334B6E",
        "secondary": "#6366F1",
        "warn": "#FBBF24",
        "warn_soft": "rgba(251, 191, 36, 0.15)",
        "danger": "#F87171",
        "danger_soft": "rgba(248, 113, 113, 0.15)",
        "success": "#2DD4BF",
        "success_soft": "rgba(45, 212, 191, 0.14)",
        "shadow": "inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 10px 30px rgba(0, 0, 0, 0.36)",
        "chart_palette": "#38BDF8,#6366F1,#2DD4BF,#818CF8,#FBBF24,#64748B",
        "is_dark": "1",
        "tech_mesh": "1",
    },
    "clean-light": {
        "label": "极简纯白（黑白打印/正式公文）",
        "bg": "#FFFFFF",
        "surface": "#FFFFFF",
        "surface_alt": "#F5F6F8",
        "hero_bg": "#18181B",
        "hero_ink": "#FAFAFA",
        "hero_muted": "#A1A1AA",
        "ink": "#18181B",
        "ink_soft": "#3F3F46",
        "muted": "#71717A",
        "border": "#E4E4E7",
        "border_strong": "#A1A1AA",
        "accent": "#18181B",
        "accent_soft": "#F4F4F5",
        "accent_ink": "#18181B",
        "bar_muted": "#A1A1AA",
        "secondary": "#3F3F46",
        "warn": "#B45309",
        "warn_soft": "#FEF3C7",
        "danger": "#B91C1C",
        "danger_soft": "#FEE2E2",
        "success": "#047857",
        "success_soft": "#ECFDF5",
        "shadow": "none",
        "chart_palette": "#18181B,#3F3F46,#52525B,#71717A,#A1A1AA,#B45309",
    },
}


def get_theme(name: str) -> Dict[str, str]:
    if name not in THEMES:
        return THEMES["editorial"]
    return THEMES[name]


def synthesize_brand_theme(
    accent: str,
    secondary: Optional[str] = None,
    hero_bg: Optional[str] = None,
    bg: Optional[str] = None,
    base_theme: str = "consulting-navy",
    name: str = "客户定制品牌主题",
) -> Dict[str, str]:
    """Generate a WCAG AA contrast-safe consulting theme from 1-3 client brand hex colors."""
    base = dict(get_theme(base_theme))
    acc = _normalize_hex(accent)
    if not acc:
        return base

    is_dark_base = base_theme in ("executive-dark", "tech-keynote") or base.get("is_dark") == "1"
    sec = _normalize_hex(secondary)
    h_bg = _normalize_hex(hero_bg)
    page_bg = _normalize_hex(bg)

    if is_dark_base:
        surface_ref = base.get("surface", "#0E1729")
        safe_acc = _lighten_until_contrast(acc, surface_ref, 4.6)
        safe_acc_ink = _lighten_until_contrast(safe_acc, surface_ref, 6.2)
        base["accent"] = safe_acc
        base["accent_ink"] = safe_acc_ink
        r, g, b = _hex_to_rgb(safe_acc)
        base["accent_soft"] = f"rgba({r}, {g}, {b}, 0.15)"
        safe_sec = _lighten_until_contrast(sec, surface_ref, 4.2) if sec else _mix_hex(safe_acc, "#818CF8", 0.45)
        base["secondary"] = safe_sec
        if h_bg:
            base["hero_bg"] = _darken_until_contrast(h_bg, "#FFFFFF", 10.5)
        mid_tone = _mix_hex(safe_acc, safe_sec, 0.5)
        base["chart_palette"] = f"{safe_acc},{safe_sec},{mid_tone},#2DD4BF,#FBBF24,#64748B"
    else:
        safe_acc = _darken_until_contrast(acc, "#FFFFFF", 3.6)
        safe_acc_ink = _darken_until_contrast(acc, "#FFFFFF", 5.0)
        safe_hero = _darken_until_contrast(h_bg, "#FFFFFF", 9.5) if h_bg else _harmonize_dark_hero(safe_acc)
        safe_sec = _darken_until_contrast(sec, "#FFFFFF", 4.5) if sec else safe_hero

        base["accent"] = safe_acc
        base["accent_ink"] = safe_acc_ink
        base["accent_soft"] = _mix_hex(safe_acc, "#FFFFFF", 0.91)
        base["hero_bg"] = safe_hero
        base["hero_muted"] = _mix_hex(safe_hero, "#FFFFFF", 0.68)
        base["secondary"] = safe_sec
        if page_bg and contrast_ratio(page_bg, "#111827") >= 10.0:
            base["bg"] = page_bg
            base["surface_alt"] = _mix_hex(page_bg, safe_hero, 0.05)

        mid_tone = _mix_hex(safe_acc, "#64748B", 0.35)
        base["chart_palette"] = f"{safe_hero},{safe_acc},{mid_tone},#64748B,#0F766E,#B45309"

    base["label"] = name
    return base


def resolve_theme(theme_name: str = "editorial", theme_overrides: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """Resolve a built-in theme plus optional client brand overrides (accent / secondary / hero_bg / raw tokens)."""
    if not theme_overrides or not isinstance(theme_overrides, dict):
        return get_theme(theme_name)

    base_name = str(theme_overrides.get("base") or theme_overrides.get("base_theme") or theme_name)
    if theme_overrides.get("accent") or theme_overrides.get("primary"):
        merged = synthesize_brand_theme(
            accent=str(theme_overrides.get("accent") or theme_overrides.get("primary")),
            secondary=theme_overrides.get("secondary"),
            hero_bg=theme_overrides.get("hero_bg"),
            bg=theme_overrides.get("bg"),
            base_theme=base_name,
            name=str(theme_overrides.get("name") or theme_overrides.get("label") or "客户定制品牌主题"),
        )
    else:
        merged = dict(get_theme(base_name))

    # Allow fine-grained direct token overrides if explicitly supplied
    for k in (
        "bg", "surface", "surface_alt", "hero_bg", "hero_ink", "hero_muted",
        "ink", "ink_soft", "muted", "border", "border_strong",
        "accent", "accent_soft", "accent_ink", "bar_muted", "secondary",
        "warn", "danger", "success", "chart_palette",
    ):
        if k in theme_overrides and theme_overrides[k] and k not in ("accent", "secondary", "hero_bg", "bg"):
            merged[k] = str(theme_overrides[k])
    return merged


def format_design_md(brand_theme: Dict[str, str], source: str = "") -> str:
    """Emit a concise DESIGN.md specification (inspired by create-design-md) for persistent agent context."""
    acc = brand_theme.get("accent", "#1D4ED8")
    acc_ink = brand_theme.get("accent_ink", acc)
    hero = brand_theme.get("hero_bg", "#0F213A")
    bg = brand_theme.get("bg", "#F7F8FA")
    cr_acc = contrast_ratio(acc_ink, "#FFFFFF") if _normalize_hex(acc_ink) else 0.0
    cr_hero = contrast_ratio(hero, "#FFFFFF") if _normalize_hex(hero) else 0.0
    return (
        f"# {brand_theme.get('label', '客户定制品牌主题')} — Design Tokens\n\n"
        f"- **来源**：`{source or '手动品牌色合成'}`\n"
        f"- **主品牌强调色 (`accent`)**：`{acc}`（文字安全色 `{acc_ink}`，白底对比度 `{cr_acc:.1f}:1`）\n"
        f"- **深色封面/页眉 (`hero_bg`)**：`{hero}`（白字对比度 `{cr_hero:.1f}:1`）\n"
        f"- **页面底色 (`bg`)**：`{bg}` ｜ **卡片面 (`surface`)**：`{brand_theme.get('surface', '#FFFFFF')}`\n"
        f"- **图表专属色阶 (`chart_palette`)**：`{brand_theme.get('chart_palette', '')}`\n\n"
        "## 使用方式\n"
        "在任意模板 JSON 顶层加入 `\"brand_theme\"` 字段，或通过 CLI `--brand-color` / `--brand-file` 传入，即可自动应用到全局样式与全部 20 类 SVG 图表。\n"
    )


def build_base_css(
    theme_name: str = "editorial",
    is_slide_deck: bool = False,
    theme_overrides: Optional[Dict[str, Any]] = None,
) -> str:
    t = resolve_theme(theme_name, theme_overrides)
    acc_rgb = _safe_rgb_triplet(t.get("accent", ""), "29, 78, 216")
    sec_rgb = _safe_rgb_triplet(t.get("secondary", ""), "99, 102, 241")
    is_dark_theme = t.get("is_dark") == "1"
    is_tech_mesh = t.get("tech_mesh") == "1"
    page_rule = (
        "@page { size: 1280px 720px; margin: 0; }"
        if is_slide_deck
        else "@page { size: A4 portrait; margin: 11mm 13mm; }"
    )
    tech_canvas_css = (
        """
html, body {
  background-image:
    radial-gradient(860px 440px at 84% 6%, rgba(var(--accent-rgb), 0.12), transparent 64%),
    radial-gradient(640px 380px at 10% 92%, rgba(var(--secondary-rgb), 0.10), transparent 64%),
    radial-gradient(rgba(148, 163, 184, 0.10) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 24px 24px;
  background-attachment: fixed;
}
.card, .kpi-card {
  background: linear-gradient(180deg, rgba(20, 32, 56, 0.82) 0%, rgba(14, 23, 41, 0.94) 100%);
  backdrop-filter: blur(10px);
}
.card-highlight {
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 0 26px rgba(var(--accent-rgb), 0.12), 0 10px 28px rgba(0, 0, 0, 0.36);
}
"""
        if is_tech_mesh
        else ""
    )
    dark_table_css = (
        """
.table-wrap { border-top-color: var(--accent); }
tbody tr:nth-child(even) td { background: rgba(255, 255, 255, 0.025); }
"""
        if is_dark_theme
        else ""
    )
    return f"""
{page_rule}

:root {{
  --bg: {t["bg"]};
  --surface: {t["surface"]};
  --surface-alt: {t["surface_alt"]};
  --hero-bg: {t["hero_bg"]};
  --hero-ink: {t["hero_ink"]};
  --hero-muted: {t["hero_muted"]};
  --ink: {t["ink"]};
  --ink-soft: {t["ink_soft"]};
  --muted: {t["muted"]};
  --border: {t["border"]};
  --border-strong: {t["border_strong"]};
  --accent: {t["accent"]};
  --accent-rgb: {acc_rgb};
  --accent-soft: {t["accent_soft"]};
  --accent-ink: {t["accent_ink"]};
  --bar-muted: {t["bar_muted"]};
  --secondary: {t["secondary"]};
  --secondary-rgb: {sec_rgb};
  --warn: {t["warn"]};
  --warn-soft: {t["warn_soft"]};
  --danger: {t["danger"]};
  --danger-soft: {t["danger_soft"]};
  --success: {t["success"]};
  --success-soft: {t["success_soft"]};
  --shadow: {t["shadow"]};
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  --font-num: "Inter", "SF Pro Display", "DIN Alternate", "Bahnschrift", "Helvetica Neue", "Arial", "PingFang SC", sans-serif;
  --font-mono: "JetBrains Mono", "SF Mono", "Menlo", "Consolas", "Liberation Mono", monospace;
}}

* {{ box-sizing: border-box; margin: 0; padding: 0; }}

html, body {{
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size:14.5px;
  line-height: 1.62;
  font-variant-numeric: tabular-nums;
  -webkit-font-smoothing: antialiased;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}

.page {{
  max-width: 1040px;
  margin: 0 auto;
  padding: 28px 28px 48px;
}}

/* Executive Masthead */
.hero {{
  background-color: var(--hero-bg);
  background-image:
    radial-gradient(620px 260px at 88% -8%, rgba(var(--accent-rgb), 0.18), transparent 68%),
    radial-gradient(420px 220px at 8% 108%, rgba(var(--secondary-rgb), 0.14), transparent 68%),
    radial-gradient(rgba(255, 255, 255, 0.065) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 22px 22px;
  color: var(--hero-ink);
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 10px 28px rgba(7, 11, 20, 0.16);
  padding: 28px 32px 26px;
  margin-bottom: 20px;
  position: relative;
  overflow: hidden;
}}
.hero::before {{
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, var(--accent) 0%, var(--secondary) 100%);
}}
.hero-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  font-size:13px;
  color: var(--hero-muted);
}}
.hero-meta {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
}}
.hero-logo {{
  height: 26px;
  width: auto;
  max-width: 150px;
  object-fit: contain;
  flex-shrink: 0;
}}
.hero-tag {{
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.12);
  color: var(--hero-ink);
  font-weight: 600;
  font-size:12.5px;
  letter-spacing: 0.05em;
}}
.hero-confidential {{
  font-family: var(--font-mono);
  font-size:12.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--hero-muted);
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: rgba(255, 255, 255, 0.04);
  padding: 1.5px 9px;
  border-radius: 3px;
}}
.hero h1 {{
  font-size:25px;
  line-height: 1.28;
  font-weight: 700;
  letter-spacing: -0.015em;
  margin-bottom: 6px;
}}
.hero-sub {{
  font-size:14px;
  color: var(--hero-muted);
  max-width: 820px;
  line-height: 1.5;
}}

/* Executive Summary / Governing Thought */
.tldr {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-left: 3.5px solid var(--accent);
  border-radius: 6px;
  padding: 15px 20px;
  margin-bottom: 20px;
  box-shadow: var(--shadow);
}}
.tldr-label {{
  font-size:12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--accent-ink);
  margin-bottom: 4px;
}}
.tldr-body {{
  font-size:15px;
  font-weight: 600;
  line-height: 1.55;
  color: var(--ink);
}}

/* Section Architecture */
.section {{
  margin-bottom: 22px;
}}
.section-header {{
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  padding-bottom: 7px;
  border-bottom: 1.5px solid var(--border-strong);
  break-after: avoid;
  page-break-after: avoid;
}}
.section-title-wrap {{
  display: flex;
  align-items: baseline;
  gap: 10px;
}}
.section-index {{
  font-family: var(--font-mono);
  font-size:13px;
  font-weight: 700;
  color: var(--accent-ink);
  letter-spacing: 0.06em;
}}
.section-title {{
  font-size:16.5px;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.01em;
}}
.section-sub {{
  font-size:13.5px;
  color: var(--muted);
}}

/* Grids & Consulting Cards */
.grid {{
  display: grid;
  gap: 14px;
}}
.grid-2 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
.grid-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
.grid-4 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}

.card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 16px 18px;
  box-shadow: var(--shadow);
  break-inside: avoid;
}}
.card-highlight {{
  border-color: var(--accent);
  border-top: 3px solid var(--accent);
}}
.card-title {{
  font-size:14.5px;
  font-weight: 700;
  color: var(--ink);
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}}
.card-body {{
  font-size:14.5px;
  color: var(--ink-soft);
  line-height: 1.58;
}}

/* KPI Strip / Financial Typography */
.kpi-card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 2.5px solid var(--border-strong);
  border-radius: 6px;
  padding: 14px 16px;
  box-shadow: var(--shadow);
  break-inside: avoid;
}}
.kpi-card.kpi-accent {{ border-top-color: var(--accent); }}
.kpi-card.kpi-success {{ border-top-color: var(--success); }}
.kpi-card.kpi-warn {{ border-top-color: var(--warn); }}
.kpi-card.kpi-danger {{ border-top-color: var(--danger); }}

.kpi-label {{
  font-size:13px;
  color: var(--muted);
  font-weight: 500;
  margin-bottom: 6px;
}}
.kpi-value {{
  font-family: var(--font-num);
  font-size:26px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.025em;
  color: var(--ink);
  line-height: 1.15;
}}
.kpi-footer {{
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size:13px;
  color: var(--muted);
}}

/* Refined Status Pills */
.badge {{
  display: inline-flex;
  align-items: center;
  padding: 1.5px 7px;
  border-radius: 4px;
  font-size:12.5px;
  font-weight: 600;
  font-family: var(--font-num);
  white-space: nowrap;
}}
.badge-accent {{ background: var(--accent-soft); color: var(--accent-ink); }}
.badge-success {{ background: var(--success-soft); color: var(--success); }}
.badge-warn {{ background: var(--warn-soft); color: var(--warn); }}
.badge-danger {{ background: var(--danger-soft); color: var(--danger); }}
.badge-neutral {{ background: var(--surface-alt); color: var(--ink-soft); }}

/* Lists */
.bullet-list {{
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
}}
.bullet-list li {{
  position: relative;
  padding-left: 14px;
  font-size:14.5px;
  line-height: 1.55;
  color: var(--ink-soft);
}}
.bullet-list li::before {{
  content: "";
  position: absolute;
  left: 0;
  top: 8px;
  width: 5px;
  height: 5px;
  border-radius: 1px;
  background: var(--accent);
}}

/* Consulting Data Table */
.table-wrap {{
  width: 100%;
  overflow-x: auto;
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 2px solid var(--ink);
  border-radius: 4px;
  box-shadow: var(--shadow);
  break-inside: avoid;
}}
table {{
  width: 100%;
  border-collapse: collapse;
  font-size:14.5px;
  font-variant-numeric: tabular-nums;
}}
th, td {{
  padding: 10px 14px;
  text-align: left;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}}
thead th {{
  background: var(--surface-alt);
  color: var(--ink);
  font-weight: 700;
  font-size:13.5px;
  letter-spacing: 0.02em;
  border-bottom: 1.5px solid var(--border-strong);
  white-space: nowrap;
}}
tbody tr:nth-child(even) td {{
  background: rgba(128, 128, 128, 0.025);
}}
tbody tr:last-child td {{ border-bottom: none; }}
th.num, td.num {{
  text-align: right;
  font-family: var(--font-num);
  white-space: nowrap;
}}
td.col-highlight, th.col-highlight {{
  background: var(--accent-soft) !important;
}}

/* Document Footer */
.doc-footer {{
  margin-top: 26px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  font-size:12.5px;
  color: var(--muted);
}}

/* IMPORTANT: screen-only mobile breakpoint so A4 PDF print (~718px) NEVER collapses grids! */
@media screen and (max-width: 640px) {{
  .page {{ padding: 14px 14px 32px; }}
  .hero {{ padding: 20px 18px; }}
  .hero h1 {{ font-size:21px; }}
  .grid-2, .grid-3, .grid-4 {{ grid-template-columns: 1fr; }}
}}

{tech_canvas_css}
{dark_table_css}

/* Print Engineering */
@media print {{
  html, body {{ font-size:13.5px; background-color: var(--bg); background-attachment: scroll; }}
  .page {{ max-width: 100%; padding: 0; }}
  .hero {{ padding: 20px 24px 18px; margin-bottom: 14px; box-shadow: none; }}
  .hero h1 {{ font-size:21px; }}
  .tldr {{ padding: 11px 16px; margin-bottom: 14px; }}
  .section {{ margin-bottom: 15px; }}
  .grid {{ gap: 10px; }}
  .card, .kpi-card {{ padding: 11px 13px; box-shadow: none !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }}
  .kpi-value {{ font-size:21px; }}
  th, td {{ padding: 7px 10px; font-size:13px; }}
  .card, .kpi-card, .tldr, .table-wrap {{ break-inside: avoid; page-break-inside: avoid; }}
  .no-print {{ display: none !important; }}
}}
"""
