"""Photo compositions shared by live, print and static slide exports."""
import math
from .utils import _esc as esc

COMPOSITIONS = ("immersive","split","asymmetric","ambient","banner","storyboard","compare","metric")
ORIGINS = {"real":"实拍", "product":"产品截图", "ai":"AI 概念图", "illustration":"插画", "unknown":"来源待核"}
CSS = """
.slide.ph {padding:0;display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:1fr;background:var(--bg);isolation:isolate;gap:0}
.ph .ph-gallery {display:grid;grid-template-columns:repeat(var(--count),minmax(0,1fr));min-height:0;grid-template-rows:minmax(0,1fr);gap:14px}
.ph figure {margin:0;position:relative;overflow:hidden;background:#122332;min-width:0;min-height:0}
.ph figure img[hidden] {display:none}
.ph figure img {position:absolute;inset:0;display:block;width:100%;height:100%;max-width:none;max-height:none;object-fit:cover;
 object-position:var(--x) var(--y);transform-origin:var(--x) var(--y);transform:scale(var(--magnify));opacity:var(--alpha)}
.ph figure::after {content:"";position:absolute;inset:0;background:linear-gradient(90deg,#050e1bf5,rgba(5,14,27,.7) 39%,rgba(5,14,27,.03));opacity:var(--mask);pointer-events:none}
.ph figcaption {position:absolute;bottom:16px;right:18px;max-width:88%;z-index:1;color:white;text-align:right;
 font-size:14px;line-height:1.5;text-shadow:0 1px 5px #000;padding:4px 9px;background:#09121ca6;border-radius:4px}
.ph .ph-copy {position:relative;align-self:center;min-width:0;padding:60px;z-index:2;overflow-wrap:anywhere;pointer-events:none}
.ph .ph-copy>* {pointer-events:auto}
.ph .ph-eye {font:600 16px/1.4 var(--font-mono,monospace);letter-spacing:.12em;opacity:.82;margin-bottom:22px}
.ph .ph-title {color:inherit;font-size:var(--slide-title-px,54px);line-height:1.16;font-weight:720;letter-spacing:-.032em;margin:0;white-space:pre-line}
.ph .ph-lead,.ph .ph-bullets {font-size:23px;line-height:1.55;margin:22px 0 0;opacity:.92;white-space:pre-line}
.ph .ph-bullets {padding-left:1.25em}
.ph .ph-meta {position:absolute;bottom:22px;left:60px;z-index:2;font-size:14px;max-width:45%;opacity:.88}
.ph .ph-page {position:absolute;right:32px;top:26px;z-index:2;padding:4px 9px;font:14px/1.4 var(--font-mono,monospace);color:#fff;background:#09121c96}
.slide.ph:is(.ph-immersive,.ph-ambient,.ph-metric) {color:white;background:#071523}
.ph:is(.ph-immersive,.ph-ambient,.ph-metric) .ph-gallery {position:absolute;inset:0;display:block}
.ph:is(.ph-immersive,.ph-ambient,.ph-metric) figure {width:100%;height:100%}
.ph:is(.ph-immersive,.ph-ambient,.ph-metric) .ph-copy {max-width:64%;padding:80px;text-shadow:0 2px 14px #07152355}
.ph-immersive .ph-copy {align-self:end;margin-bottom:56px}
.ph-immersive .ph-title {font-size:var(--slide-title-px,76px)}
.ph-ambient .ph-copy {margin:auto;text-align:center;max-width:88%!important}
.ph-ambient figure::after {background:radial-gradient(ellipse at center,#03111dee,#07172888)}
.ph .ph-stat {font:700 116px/1.05 var(--font-num,sans-serif);letter-spacing:-.055em;margin:18px 0 4px}
.ph .ph-unit {font-size:.45em;margin-left:.14em}
.ph .ph-label {font-size:21px}
.slide.ph-split {grid-template-columns:1fr 1fr}
.slide.ph-asymmetric {grid-template-columns:35% 65%}
.ph-asymmetric .ph-copy {padding:45px}
.ph-asymmetric .ph-title {font-size:var(--slide-title-px,46px)}
.ph.ph-left .ph-gallery {order:-1}
.slide.ph-asymmetric.ph-left {grid-template-columns:65% 35%}
.ph.ph-left .ph-meta {left:55%;max-width:39%}
.ph.ph-asymmetric.ph-left .ph-meta {left:68.5%;max-width:28%}
.ph.ph-asymmetric:not(.ph-left) .ph-meta {left:45px;max-width:29%}
.slide.ph-banner {grid-template-rows:58% 42%}
.ph-banner .ph-gallery {order:-1}
.ph:is(.ph-banner,.ph-storyboard,.ph-compare) .ph-title {font-size:var(--slide-title-px,42px)}
.ph:is(.ph-banner,.ph-storyboard,.ph-compare) .ph-eye {margin-bottom:10px}
.ph:is(.ph-banner,.ph-storyboard,.ph-compare) .ph-lead {margin-top:10px;font-size:20px}
.slide.ph:is(.ph-storyboard,.ph-compare) {grid-template-rows:auto minmax(0,1fr);padding:44px 60px 62px}
.ph:is(.ph-storyboard,.ph-compare) .ph-copy {padding:0 0 25px}
.ph:is(.ph-storyboard,.ph-compare) figcaption {left:10px;right:auto;text-align:left}
.ph .ph-missing {position:absolute;inset:0;display:grid;place-items:center;color:white;letter-spacing:.15em}
.ph .ph-missing[hidden] {display:none}
.ph .ph-conf {position:absolute;left:30px;top:26px;color:white;font-size:14px;z-index:2;background:#09121c96;padding:4px 9px}
"""

CSS = CSS.replace(".ph figure",".ph-gallery figure").replace(".ph figcaption",".ph-gallery figcaption").replace(".ph .ph-missing",":is(.ph,.ph-side) .ph-missing")
CSS += """
.slide.ph-side {padding-right:46%!important}
.slide.ph-side .ph-gallery {position:absolute;right:0;top:0;width:42%;height:100%}
.slide.ph-side .ph-gallery figure {width:100%;height:100%}
"""


def checked(value, low, high, key):
    if type(value) not in (int,float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"photos.{key} 应在 {low}–{high} 之间")
    return value


def frame(item, page, slot, mode):
    if not isinstance(item,dict):
        raise ValueError("每张图片须为含 src 的对象")
    origin=item.get("origin","unknown")
    if origin not in ORIGINS:
        raise ValueError("无效图片来源类型")
    src=item.get("src","")
    if not isinstance(src,str) or src.lower().startswith(("http:", "https:", "//", "javascript:")):
        raise ValueError("图片须为本地路径或 data:image")
    if src and not src.lower().startswith("data:image/") and not src.lower().endswith((".png",".jpg",".jpeg",".webp",".gif",".avif",".svg",".bmp")):
        raise ValueError("不支持的图片格式")
    mask=88 if mode in ("immersive","ambient","metric") else 0
    x,y,zoom,alpha,shade=[checked(item.get(k,d),a,b,k) for k,d,a,b in (
        ("x",50,0,100),("y",50,0,100),("zoom",1,1,4),("opacity",100,0,100),("mask",mask,0,100))]
    style=f"--x:{x}%;--y:{y}%;--magnify:{zoom};--alpha:{alpha/100};--mask:{shade/100}"
    credit=esc(item.get("credit",""))
    caption=esc(item.get("caption",""))
    badge=ORIGINS[origin] if src else "待补图"
    image=f'src="{esc(src)}"' if src else "hidden"
    return (f'<figure style="{style}" data-photo-slot="{slot}" data-origin="{origin}">'
            f'<img data-hs-photo="{page}-{slot}" {image} alt="{esc(item.get("alt",""))}" />'
            f'<span class="ph-missing" {"hidden" if src else ""}>待补图片</span>'
            f'<figcaption><span class="ph-caption">{caption}</span>'
            f'<span class="ph-attrib" data-credit="{credit}">{" · " if caption else ""}{badge}{" / "+credit if credit else ""}</span></figcaption></figure>')


def compose(slide, idx, active, page, attrs, privacy):
    mode=slide.get("composition","immersive")
    if mode not in COMPOSITIONS:
        raise ValueError("无效图片版式")
    pics=slide.get("photos") or [{}]
    counts={"storyboard":(2,3,4),"compare":(2,)}.get(mode,(1,))
    if not isinstance(pics,list) or len(pics) not in counts:
        raise ValueError(f"{mode} 页需 {counts} 张图片")
    frames="".join(frame(p,idx,n,mode) for n,p in enumerate(pics))
    meta,style,compact=attrs
    left=" ph-left" if slide.get("media_position")=="left" and mode in ("split","asymmetric") else ""
    eye=esc(slide.get("eyebrow",""))
    title=esc(slide.get("title",""))
    lead=esc(slide.get("lead") or slide.get("subtitle") or slide.get("claim") or "")
    metric=slide.get("metric") or {}
    stat=""
    if mode=="metric":
        if "value" not in metric:
            raise ValueError("图片指标页需要 metric.value")
        stat=(f'<div class="ph-stat"><span class="ph-value">{esc(metric["value"])}</span>'
              f'<span class="ph-unit">{esc(metric.get("unit",""))}</span></div>'
              f'<div class="ph-label">{esc(metric.get("label",""))}</div>')
    points="".join(f'<li>{esc(t)}</li>' for t in slide.get("bullets",[]))
    copy=(f'<div class="ph-eye">{eye}</div>' if eye else "")+f'<h2 class="ph-title">{title}</h2>'+stat
    if lead: copy+=f'<p class="ph-lead">{lead}</p>'
    if points: copy+=f'<ul class="ph-bullets">{points}</ul>'
    label=f'<div class="ph-conf">{privacy}</div>' if privacy and mode in ("immersive","ambient","metric") else ""
    return (f'<section class="slide ph ph-{mode}{left}{compact}{active}" data-index="{idx}"{meta}{style}>'
            f'<div class="ph-copy">{copy}</div><div class="ph-gallery" style="--count:{len(pics)}">{frames}</div>'
            f'<div class="ph-meta">{esc(slide.get("source") or slide.get("foot_point") or "")}</div>'
            f'{label}<span class="ph-page pg">{page}</span></section>')
