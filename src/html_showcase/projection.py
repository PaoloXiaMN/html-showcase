"""Presentation-only typography. Never interpolate source text as HTML."""
import re
from unicodedata import east_asian_width
from .utils import _esc


def units(text):
    return sum(1 if east_asian_width(c) in "WF" else .56 for c in str(text))


def clauses(value, width, mode="auto"):
    """Prefer one meaningful break. Leave dense paragraphs to the browser."""
    text = str(value if value is not None else "")
    if "\n" in text:
        return "<br>".join(map(_esc, text.split("\n")))
    if mode == "off" or units(text) > 2.5 * width:
        return _esc(text)
    if text.count("；") == 1 and not text.endswith("；"):
        left, right = text.split("；")
        if left and right.strip() and not right.startswith(("」", "”", "）", "》")):
            return _esc(left) + "；<br>" + _esc(right)
    marks = "；" if units(text) <= width and mode != "paired" else "；，、。"
    choices = []
    for m in re.finditer(f"[{marks}]", text):
        left, right = text[:m.end()], text[m.end():]
        a, b = units(left), units(right)
        if min(a, b) < 2 or max(a, b) > width * 1.1:
            continue
        if right.startswith(("」", "”", "）", "》")):
            continue
        choices.append((m.group() != "；", abs(a-b), m.end()))
    if not choices:
        return _esc(text)
    cut = min(choices)[2]
    return _esc(text[:cut]) + "<br>" + _esc(text[cut:])


def signal(card):
    """An explicit signal takes precedence over a label and legacy card tone."""
    name = str(card.get("signal") or "").lower()
    if not name:
        match = re.match(r"^\s*(green|amber|red)(?=\s*[·|｜:：/—-]|\s*$)",
                         str(card.get("eyebrow", "")), re.I)
        name = match.group(1).lower() if match else ""
    return name if name in ("green", "amber", "red") else ""


def layout_advice(page, slide, layout):
    tips = []
    if layout == "cover" and slide.get("subtitle") and slide.get("show_subtitle") is not False:
        sub = str(slide["subtitle"]).strip()
        if sub == slide.get("title") or len(slide.get("pills") or []) >= 3:
            tips.append("核对副标题与标题、议程标签是否重复，确认后可用 show_subtitle=false 隐藏。")
    if layout == "data-hero" and len(slide.get("support") or slide.get("metrics") or []) >= 3:
        tips.append("逐项核对辅助数据是否与主指标同口径，优先保留直接支持结论的对照。")
    chart = slide.get("chart") or slide.get("diagram") or {}
    if chart.get("type") == "flow" and not chart.get("icons") and not any(
            slide.get(k) for k in ("cards", "metrics", "table", "bullets", "media", "callout")):
        tips.append("独立流程页可用 icons=true 增加阶段图标，并用 current 或 forecast 标明当前与预测。")
    return [f"第 {page} 页：{tip}" for tip in tips]

# Fixed SVG paths only. No external icon requests or user-provided markup.
ICONS = {
    "tool": '<rect x="4" y="5" width="40" height="29" rx="4"/><path d="M16 42h16M24 34v8M12 14l6 6-6 6m11 0h11"/>',
    "chat": '<path d="M23 35H16l-10 7V11a5 5 0 015-5h26a5 5 0 015 5v11M14 16h17M14 23h9M35 24q1 9 10 10-9 1-10 10-1-9-10-10 9-1 10-10Z"/>',
    "flow": '<rect x="4" y="4" width="13" height="13" rx="3"/><rect x="31" y="31" width="13" height="13" rx="3"/><path d="M23 10h9q6 0 6 6v8m-5-5 5 5 5-5M25 38h-9q-6 0-6-6v-8m-5 5 5-5 5 5"/>',
    "org": '<path d="M3 43h42M7 43V17h10M17 43V5h23v38M24 13h2m5 0h2m-9 8h2m5 0h2m-9 8h2m5 0h2M26 43v-7h5v7"/>',
}


def phase_icon(step, index, enabled):
    path = ICONS.get(str(step.get("icon", "")))
    if not path and not enabled:
        return ""
    if not path:
        return f'<span class="phase-icon" aria-hidden="true">{index + 1:02d}</span>'
    return ('<svg class="phase-icon" aria-hidden="true" viewBox="0 0 48 48" fill="none" '
            'stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
            + path + '</svg>')

STAGE_CSS = """
/* The fixed canvas scales as a whole, including on phones. */
.slide .grid-2 {grid-template-columns:repeat(2,minmax(0,1fr))}
.slide .grid-3 {grid-template-columns:repeat(3,minmax(0,1fr))}
.slide .grid-4 {grid-template-columns:repeat(4,minmax(0,1fr))}
.slide .slide-body>[data-card-grid]:only-child>.card>.card-title {font-size:17px}
.slide .slide-body>.grid-3[data-card-grid]:only-child:has(>.card:nth-child(3):last-child)>.card {
  min-height:226px;padding:20px}
.slide .slide-body>.grid-3[data-card-grid]:only-child .card-body {font-size:16px;line-height:1.7}
.slide .slide-body>[data-card-grid]:only-child .card-kicker {margin-bottom:10px!important}
.slide .slide-body>.card:has(>.phase-list[data-size=roomy]:only-child) {
  background:transparent;box-shadow:none;border:none;padding:0!important}
.slide .slide-body>.exec-checklist[data-total="5"]:only-child .exec-chk-row {padding-block:15px}
.slide .slide-body>.tldr {background:var(--accent-soft);box-shadow:none}
.slide [data-card-grid]>.card {display:flex;flex-direction:column}
.slide [data-card-grid] :is(.card-body,.bullet-list) {flex-grow:1;text-wrap:pretty}
.slide .phase-list .spot-item>div:first-child>div:first-child {flex-wrap:wrap}
.slide .phase-list[data-size=roomy] {gap:4px!important}
.slide .phase-list[data-size=roomy] .spot-item {padding:20px 12px!important;min-height:286px}
.slide .phase-list[data-size=roomy]:has(.phase-icon) .spot-item {min-height:344px}
.slide .phase-list[data-size=roomy] .phase-title {font-size:21px!important;margin:14px 0 10px!important}
.slide .phase-list[data-size=roomy] .phase-copy {font-size:16px!important;line-height:1.65!important}
.slide .phase-list[data-size=guided] .spot-item {padding:18px 11px!important;min-height:230px}
.slide .phase-list[data-size=guided] .phase-title {font-size:19px!important;margin:14px 0 9px!important}
.slide .phase-list[data-size=guided] .phase-copy {font-size:15.5px!important;line-height:1.65!important}
.slide .phase-list[data-count="5"] {gap:3px!important}
.slide .phase-list[data-count="5"] .spot-item {padding-inline:8px!important}
.slide .phase-list[data-count="5"] .phase-copy {font-size:15px!important}
.phase-copy,.exec-checklist>div:last-child {text-wrap:pretty}
.phase-icon {display:grid;place-items:center;width:54px;height:54px;margin-top:14px;
  padding:10px;border-radius:12px;background:var(--accent-soft);color:var(--accent-ink);
  font:700 21px var(--font-mono)}
[data-phase=current] {border-color:var(--accent)!important;background:var(--accent-soft)!important}
[data-phase=current] .phase-icon {color:var(--accent-ink);background:var(--surface)}
[data-phase=forecast] {border-style:dashed!important}
.slide .exec-checklist {grid-template-columns:minmax(0,1.43fr) minmax(0,1fr)!important}
.slide .exec-chk-row>div {text-wrap:balance}
.slide .dh-support:has(>.dh-sup-item:nth-child(2):last-child) .dh-sup-val {font-size:39px;overflow-wrap:anywhere}
.data-hero:not(.data-hero-light) .dh-main .badge-accent {background:rgba(255,255,255,.12);color:var(--hero-ink)}
.slide .dh-watermark {right:6px}
.slide:is(.slide-dark,.slide-section:not(.slide-section-light),.data-hero:not(.data-hero-light)) {
  --accent-ink:color-mix(in srgb,var(--accent) 36%,white)}
.slide :is(.dh-eyebrow,.sec-div-kicker,.sec-chap-num,.dh-sup-note,.dh-unit) {color:var(--accent-ink)}
.slide .sec-chap-item:not(.active) {opacity:.78}
.slide [data-signal=green] {--lamp:#16a36b;--label:#006945}
.slide [data-signal=amber] {--lamp:#efa900;--label:#925500}
.slide [data-signal=red] {--lamp:#e03b40;--label:#b02028}
.slide [data-signal] {border:1px solid var(--border);border-top:4px solid var(--lamp)!important}
.slide [data-signal] {--label:color-mix(in srgb,var(--lamp) 47%,var(--ink))}
.slide.slide-dark :is(.slide-eyebrow,.card-kicker,.card-end) {color:var(--accent-ink)!important}
.slide [data-signal] .card-kicker {display:flex;align-items:center;gap:9px;color:var(--label)!important}
.slide [data-signal] .card-kicker:before {content:"";width:12px;height:12px;border-radius:50%;background:var(--lamp)}
.slide [data-signal] .card-end {color:var(--label)!important}
.slide [data-signal] .bullet-list li:before {background:var(--lamp)}
"""
