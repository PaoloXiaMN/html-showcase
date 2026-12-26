"""Business slide compositions. All chart values come from the supplied deck."""
import math
from .utils import _esc as esc

LAYOUTS = ("hero-stage","thesis","impact","product-focus","workspace","stack",
           "process","value-chain","comparison","insight","milestones","decision")

CSS = """
.slide.biz{padding:44px 65px 26px;gap:24px;line-height:1.4;--signal:var(--accent)}
.biz .biz-head{flex:none}
.biz .biz-title{font-size:43px;line-height:1.25;margin:0;font-weight:700}
.biz .biz-tag{font:600 16px var(--font-mono);letter-spacing:.11em;color:var(--signal);margin:0 0 12px}
.biz .biz-main{display:flex;align-items:center;flex:1;min-height:0;gap:52px;zoom:var(--stage-zoom,1)}
.biz .biz-main>*{min-width:0;flex:1}
.biz .biz-main[data-hs-swap="1"]{flex-direction:row-reverse}
.biz .biz-main[style*="--hs-flex-a"]>:first-child{flex:var(--hs-flex-a)!important}
.biz .biz-main[style*="--hs-flex-b"]>:last-child{flex:var(--hs-flex-b)!important;order:0}
.slide.biz.slide-compact{padding:28px 52px 18px;gap:14px}
.slide.biz.slide-compact .biz-copy{font-size:21px;line-height:1.52}
.slide.biz.slide-compact .biz-entry{padding-top:10px;font-size:19px}
.slide.biz.slide-compact .biz-entry strong{font-size:23px;margin-bottom:4px}
.slide.biz.slide-compact .biz-layer{padding:13px 18px;font-size:19px}
.slide.biz.slide-compact .biz-row{padding:10px 8px;font-size:18px}
.biz.biz-light{background-color:var(--bg)!important;color:var(--ink)!important;--signal:var(--accent-ink)!important;--ink-soft:var(--ink-soft)!important;--border-strong:var(--border-strong)!important}
.biz.biz-light .slide-foot,.biz.biz-light .pg{color:var(--ink-soft)!important;border-color:var(--border)!important}
.biz .biz-copy{font-size:25px;line-height:1.7;max-width:820px}
.biz .biz-sub{font-size:21px;color:var(--ink-soft);line-height:1.6}
.biz .biz-num{font:650 118px/1.14 var(--font-num);letter-spacing:-.05em;color:var(--signal)}
.biz .biz-list{display:grid;gap:16px}
.biz .biz-entry{border-top:1px solid var(--border-strong);padding-top:15px;font-size:22px}
.biz .biz-entry strong{display:block;font-size:28px;margin-bottom:6px}
.biz .biz-id{font:600 18px var(--font-mono);color:var(--signal);margin-bottom:12px}
.biz.biz-hero,.biz.biz-decision{background-color:var(--hero-bg);color:var(--hero-ink);--signal:#76def5;--ink-soft:var(--hero-muted);--border-strong:#97bde455}
.biz.biz-hero .slide-foot,.biz.biz-hero .pg,.biz.biz-decision .slide-foot,.biz.biz-decision .pg{color:var(--hero-muted);border-color:#ffffff38}
.biz.biz-hero .biz-title,.biz.biz-thesis .biz-title{font-size:66px;line-height:1.29;white-space:pre-line;margin:24px 0}
.biz.biz-hero .biz-main>svg{max-width:490px}
.biz.biz-thesis .biz-main{justify-content:center;text-align:center}
.biz.biz-thesis .biz-main>div{max-width:1050px}
.biz.biz-thesis .biz-copy{margin:auto;color:var(--ink-soft)}
.biz.biz-product-focus .biz-main>:first-child{flex:.58}
.biz .biz-screen{border:1px solid var(--border-strong);background:var(--surface);padding:30px;border-radius:14px;box-shadow:0 17px 46px #00163814}
.biz .biz-screen img{width:100%;max-height:365px;object-fit:contain;display:block}
.biz .biz-screen h3{margin:0 0 20px;font-size:25px}
.biz .biz-row{display:grid;grid-template-columns:32% 1fr;gap:18px;padding:16px 10px;border-top:1px solid var(--border);font-size:21px}
.biz .biz-row b{color:var(--signal)}
.biz .biz-steps{display:flex;gap:18px}
.biz .biz-steps>div{flex:1;position:relative}
.biz .biz-steps .biz-entry{border-top:3px solid var(--signal)}
.biz-process .biz-entry:not(:last-child):after{content:"→";position:absolute;right:5px;top:9px;color:var(--signal)}
.biz-value-chain .biz-entry{background:var(--surface-alt);padding:28px 18px;border:0}
.biz-value-chain .biz-entry:last-child{background:var(--hero-bg);color:var(--hero-ink);--signal:#75e3ff}
.biz-milestones .biz-entry:before{content:"";position:absolute;top:-9px;width:16px;height:16px;border-radius:50%;background:var(--signal)}
.biz-milestones .biz-entry:nth-child(even){margin-top:54px}
.biz .biz-stack{display:grid;gap:16px}
.biz .biz-layer{background:var(--surface);border:1px solid var(--border-strong);border-left:6px solid var(--signal);padding:19px 24px;display:flex;align-items:center;gap:32px;font-size:22px;box-shadow:8px 6px var(--surface-alt)}
.biz .biz-layer b{min-width:170px;color:var(--signal)}
.biz .biz-bars{display:grid;gap:25px}
.biz .biz-bar{font-size:22px;display:flex;justify-content:space-between;gap:12px}
.biz .biz-track{margin-top:9px;background:var(--surface-alt);height:19px}
.biz .biz-track div{height:100%;background:var(--signal)}
.biz .biz-bars>div:first-child .biz-track div{background:var(--muted)}
.biz-comparison .biz-main>.biz-bars{flex:1.6}
.biz-insight .biz-main>.biz-bars{order:-1;flex:1.45}
.biz-decision .biz-list{counter-reset:action}
.biz-decision .biz-title{font-size:52px}
"""


def sculpture():
    """An isometric stack of cut glass wafers, drawn without external images."""
    paths = []
    for n in range(25):
        y = 310 - n*8
        paths.append(f'<path d="M35 {y} l195 -91 195 91 -195 91Z" fill="#082441" stroke="currentColor" stroke-opacity="{.25+n*.03}"/>')
    return ('<svg viewBox="0 0 460 430" style="color:var(--signal)" aria-hidden="true">'+
            ''.join(paths)+''.join(f'<path d="M{230-x} 118 l{x} {-x*.46} {x} {x*.46} {-x} {x*.46}Z" fill="none" stroke="currentColor"/>' for x in range(20,160,14))+'</svg>')


def entries(items):
    return ''.join(f'<div class="biz-entry"><div class="biz-id">{esc(it.get("label") or f"{i:02}")}</div>'
                   f'<strong>{esc(it["title"])}</strong>{esc(it.get("desc"))}</div>'
                   for i,it in enumerate(items,1))


def screen(s, items):
    if s.get("image"):
        body = f'<img src="{esc(s["image"])}" alt="{esc(s.get("alt") or s["title"])}">'
    else:
        body = ''.join(f'<div class="biz-row"><b>{esc(it["title"])}</b><span>{esc(it.get("desc"))}</span></div>' for it in items)
    return f'<div class="biz-screen"><h3>{esc(s.get("screen_title"))}</h3>{body}</div>'


def bars(s, items):
    values = [it.get("value") for it in items]
    if not all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in values):
        raise ValueError("条形图需要非负有限数值")
    top = max(values) or 1
    rows = ''.join(f'<div><div class="biz-bar">{esc(it["title"])}<b>{v:,}{esc(s.get("unit"))}</b></div>'
                   f'<div class="biz-track"><div style="width:{100*v/top:.4f}%"></div></div></div>'
                   for it,v in zip(items,values))
    return f'<div class="biz-bars">{rows}</div>'


def metric(s, items):
    mode = s.get("calculate")
    if not mode:
        return s.get("value")
    if mode == "roi" and s["layout"] == "impact":
        base, end = s.get("cost"), s.get("benefit")
    elif mode == "change" and s["layout"] == "comparison" and len(items)==2:
        base, end = (it.get("value") for it in items)
    else:
        raise ValueError("仅 impact 支持 roi，双项 comparison 支持 change")
    if not all(type(x) in (int,float) and math.isfinite(x) for x in (base,end)) or base<=0:
        raise ValueError("成本或基线必须为正数，收益或目标必须为数值")
    return f"{(end-base)/base:+.1%}"


def _split_attrs(s):
    attrs = []
    if s.get("swap_cols"):
        attrs.append(' data-hs-swap="1"')
    ratio = str(s.get("split_ratio") or "")
    if ":" in ratio:
        parts = ratio.split(":", 1)
        try:
            a, b = float(parts[0]), float(parts[1])
            if a > 0 and b > 0:
                attrs.append(f' data-hs-split="{esc(ratio)}" style="--hs-flex-a:{a:g};--hs-flex-b:{b:g};"')
        except ValueError:
            pass
    return "".join(attrs)


def compose(s, idx, active, page, confidentiality, step_attr=""):
    layout = s["layout"]
    items = s.get("items", [])
    if layout not in ("hero-stage","thesis","impact") and not (layout in ("workspace","product-focus") and s.get("image")):
        if not isinstance(items,list) or not 1 <= len(items) <= 5 or not all(isinstance(it,dict) and it.get("title") for it in items):
            raise ValueError(f"{layout} 需要 1–5 个带 title 的 items")
    tag = f'<div class="biz-tag">{esc(s.get("eyebrow") or layout.upper())}</div>'
    pre_t = ' data-hs-preline=""' if "\n" in str(s.get("title") or "") else ""
    pre_c = ' data-hs-preline=""' if "\n" in str(s.get("subtitle") or "") else ""
    title = f'<h2 class="biz-title"{pre_t}>{esc(s.get("title"))}</h2>'
    head = f'<div class="biz-head">{tag}{title}</div>'
    copy = f'<div class="biz-copy"{pre_c}>{esc(s.get("subtitle"))}</div>'
    value = metric(s, items)
    number = f'<div class="biz-num">{esc(value)}</div>' if value is not None else ""
    detail = f'<div>{number}{copy}</div>'
    two_col = False
    if s.get("walkthrough"):
        from .walkthrough import render
        body = render(s,items)
    elif layout in ("hero-stage","thesis"):
        head = ""
        two_col = layout == "hero-stage"
        body = f'<div>{tag}{title}{copy}</div>' + (sculpture() if layout=="hero-stage" else "")
    elif layout=="impact":
        two_col = True
        body = f'<div>{number}<div class="biz-sub">{esc(s.get("caption"))}</div></div>'+copy
    elif layout in ("product-focus","workspace"):
        two_col = layout == "product-focus"
        body = (detail if layout=="product-focus" else "")+screen(s,items)
    elif layout=="stack":
        body = '<div class="biz-stack">'+''.join(f'<div class="biz-layer"><b>{esc(it["title"])}</b>{esc(it.get("desc"))}</div>' for it in items)+'</div>'
    elif layout in ("comparison","insight"):
        two_col = True
        body = detail + bars(s,items)
    elif layout=="decision":
        two_col = True
        body = detail + '<div class="biz-list">'+entries(items)+'</div>'
    else:
        body = '<div class="biz-steps">'+entries(items)+'</div>'
    foot = esc(s.get("source") or s.get("foot_point")) or ("来源待补充" if layout in ("impact","comparison","insight") else "")
    kind = "hero" if layout=="hero-stage" else layout
    extra_cls = (
        (" slide-compact" if s.get("compact") else "")
        + (" slide-dark" if s.get("dark") and layout not in ("hero-stage", "decision") else "")
        + (" biz-light" if s.get("light") and layout in ("hero-stage", "decision") else "")
    )
    id_attr = f' data-slide-id="{esc(s["id"])}"' if s.get("id") else ""
    styles = []
    if s.get("zoom") is not None:
        styles.append(f"--stage-zoom:{float(s['zoom']):.3g};")
    elif s.get("compact"):
        styles.append("--stage-zoom:0.94;")
    if s.get("title_px") is not None:
        styles.append(f"--slide-title-px:{int(s['title_px'])}px;")
    style_attr = f' style="{"".join(styles)}"' if styles else ""
    zoom_attr = f' data-hs-zoom="{float(s["zoom"]):.3g}"' if s.get("zoom") is not None else ""
    tpx_attr = f' data-hs-title-px="{int(s["title_px"])}"' if s.get("title_px") is not None else ""
    cmp_attr = ' data-hs-compact="1"' if s.get("compact") else ""
    main_attrs = (' data-split-grid="flex"' + _split_attrs(s)) if two_col else ""
    return (f'<section class="slide biz biz-{kind}{extra_cls}{active}" data-index="{idx}" data-layout="{esc(layout)}"{id_attr}{step_attr}{zoom_attr}{tpx_attr}{cmp_attr}{style_attr}>{head}'
            f'<div class="biz-main"{main_attrs}>{body}</div><div class="slide-foot"><span>{foot}</span>'
            f'<span>{confidentiality}　<span class="pg">{page}</span></span></div></section>')
