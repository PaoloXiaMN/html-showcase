"""Offline slide-by-slide visual review aligned by ID."""
import re
from html import escape
from pathlib import Path
from .renderer import render_document
from .decks import cover_offset


LABELS = dict(title="标题", subtitle="副标题", bullets="要点", cards="卡片", layout="版式",
              time="时长", notes="备注", lead="导语", media="媒体", chart="图表", diagram="图示",
              metric="关键指标", metrics="指标", source="来源", brand_theme="品牌配色", logo="标志",
              _showcase="主题或素材目录", style="风格", duration="总时长", audience="受众", goal="目标")


def frame(deck, label):
    saved = deck.get("_showcase", {})
    res = render_document("slide-deck", deck, saved.get("theme", "editorial"),
                          base_dir=saved.get("base_dir"))
    if not res["ok"]:
        raise ValueError("；".join(res["errors"]))
    markup = re.sub(r"<script\b[^>]*>.*?</script>", "", res["html"], flags=re.S | re.I)
    markup = markup.replace("<html ", '<html class="static-export" ', 1)
    pages = [{"time": deck.get("cover_time"), "notes": deck.get("cover_notes")}] if cover_offset(deck) else []
    pages.extend(deck["slides"])
    notes = "".join(f'<p hidden>{escape(str(page.get("time") or "未计时"))}　'
                    f'{escape(str(page.get("notes") or "无备注"))}</p>' for page in pages)
    return (f'<section><h3>{label} <span></span></h3><div>'
            f'<iframe title="{label}" sandbox="allow-same-origin" srcdoc="{escape(markup)}"></iframe>'
            f'<b>此版本无该页</b></div><details><summary>时长和讲者备注</summary>{notes}</details></section>')


def index(deck):
    rows = {None: deck["title"]} if cover_offset(deck) else {}
    rows.update({s["id"]: s.get("title") or s["id"] for s in deck["slides"]})
    return {k: (i, title) for i, (k, title) in enumerate(rows.items(), 1)}


def write_comparison(a, b, diff, path):
    dest = Path(path).expanduser().resolve()
    if dest.suffix.lower() != ".html":
        raise ValueError("report_path 应为 HTML 文件")
    left, right = index(a), index(b)
    buttons = []
    for key in dict.fromkeys([*right, *left]):
        i, old = left.get(key, (0, ""))
        j, title = right.get(key, (0, ""))
        tags = [LABELS.get(k, k) for k in diff["changed"].get(key, [])]
        if not i or not j:
            tags.append("新增" if j else "删除")
        elif i != j:
            tags.append("页码变化")
        if key is None and diff["global_fields"]:
            tags.append("全局设置")
        desc = " · ".join(tags) or "内容未变"
        buttons.append(f'<button data-left="{i}" data-right="{j}" data-change="{int(bool(tags))}">'
                       f'<small>{i or "–"} → {j or "–"}　{escape(desc)}</small>{escape(title or old)}</button>')
    summary = f'新增 {len(diff["added"])}　删除 {len(diff["removed"])}　修改 {len(diff["changed"])}'
    fields = "、".join(LABELS.get(k, k) for k in diff["global_fields"]) or "无"
    report = '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>演示稿版本对比</title>
<style>
*{box-sizing:border-box}body{font:15px/1.6 system-ui,sans-serif;background:#f3f5f6;color:#142c39;margin:4vw}
header,main{display:flex;gap:2vw;justify-content:space-between;align-items:center}
h1{font-size:clamp(20px,3vw,36px);margin:4px 0}small{display:block;color:#377067;font:600 12px/2 system-ui}
main{align-items:flex-start}details{margin-top:10px;color:#456070;overflow-wrap:anywhere}summary{cursor:pointer}section{flex:1;min-width:0}h3{font-size:14px}span{float:right;font-weight:400}
section div{position:relative;aspect-ratio:16/9;overflow:hidden;background:#dae3e7;border-radius:6px;display:grid;place-items:center}
iframe{width:1280px;height:720px;border:0;position:absolute;top:0;left:0;transform-origin:0 0;pointer-events:none}
nav{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));margin:18px 0}
button{background:white;border:1px solid #d6e2e6;color:inherit;text-align:left;border-radius:8px;padding:14px;cursor:pointer;font:inherit;overflow-wrap:anywhere}
button[aria-pressed=true]{background:#133649;color:white}button[aria-pressed=true] small{color:#8fe9d4}
button:hover{border-color:#167f73}p{color:#52646c}label{cursor:pointer}
@media(max-width:760px){main,header{display:block}}
</style></head><body>'''
    report += (f'<header><article><small>版本对比</small><h1>{escape(b["title"])}</h1></article><strong>{summary}</strong></header>'
               f'<main>{frame(a,"修改前")}{frame(b,"修改后")}</main>'
               f'<p>全局字段变化　{escape(fields)}</p><label><input type="checkbox"> 只看页面变化</label>'
               f'<nav>{"".join(buttons)}</nav>')
    report += '''<script>
const buttons=[...document.querySelectorAll('button')], panes=[...document.querySelectorAll('iframe')];
let current=buttons.find(b=>b.dataset.change==='1')||buttons[0];
function fit(){panes.forEach(f=>f.style.transform='scale('+f.parentElement.clientWidth/1280+')')}
function show(btn){
 current=btn;
 buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
 panes.forEach((f,i)=>{
   const n=Number(btn.dataset[i?'right':'left']);
   const detail=f.closest('section').querySelector('details');
   detail.hidden=!n;
   detail.querySelectorAll('p').forEach((p,k)=>p.hidden=k!==n-1);
   f.style.visibility=n?'visible':'hidden';
   f.nextElementSibling.hidden=!!n;
   f.closest('section').querySelector('span').textContent=n?'第 '+n+' 页':'—';
   f.contentDocument.querySelectorAll('.slide').forEach((s,k)=>s.classList.toggle('active',k===n-1));
 });
 fit();
}
buttons.forEach(b=>b.onclick=()=>show(b));
panes.forEach(f=>f.onload=()=>show(current));
window.addEventListener('resize',fit);
document.querySelector('input').disabled=!buttons.some(b=>b.dataset.change==='1');
document.querySelector('input').onchange=e=>{
 buttons.forEach(b=>b.hidden=e.target.checked&&b.dataset.change==='0');
 if(current.hidden)show(buttons.find(b=>!b.hidden)||current);
};
show(current);
</script></body></html>'''
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(report, encoding="utf-8")
    return str(dest)
