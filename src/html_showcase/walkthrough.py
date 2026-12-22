"""Progressive enhancement of business diagrams and annotated product screenshots."""
from .utils import _esc as esc

MODES = ("stack","process","value-chain","workspace","product-focus")

CSS = """
.slide.biz-stack:has(.walk){background:linear-gradient(90deg,#5498b311 1px,transparent 1px),linear-gradient(#5498b311 1px,transparent 1px),var(--hero-bg);background-size:36px 36px;color:var(--hero-ink);--surface:#102c49;--surface-alt:#19456a;--ink-soft:#bdd6ef;--signal:#63dfe7;--border-strong:#396281;--border:#375873}
.biz-stack:has(.walk) .slide-foot,.biz-stack:has(.walk) .pg{color:var(--hero-muted)}
.biz .walk{width:100%;display:grid;grid-template-columns:1.35fr 1fr;gap:34px;align-items:center}
.walk button{font:inherit;color:inherit;border:none;padding:0;background:none;text-align:left}
.walk .walk-node{display:flex;width:100%;gap:18px;align-items:center;position:relative;
  background:var(--surface);padding:14px 19px;border:1px solid var(--border-strong);border-radius:6px}
.walk .walk-node b{color:var(--signal);font:600 18px var(--font-mono)}
.walk .walk-node strong{font-size:22px;white-space:nowrap}
.walk .walk-node span{font-size:18px;color:var(--ink-soft)}
.walk .walk-edge{height:24px;display:block;width:100%;color:var(--signal)}
.walk .walk-context{border-top:3px solid var(--signal);padding-top:12px}
.walk .walk-fact{font-size:18px;padding:9px 0;line-height:1.42;border-bottom:1px solid var(--border)}
.walk .walk-fact strong{display:block;margin-bottom:5px}
.walk .walk-controls,.walk .walk-hint{display:none}
.walk .walk-screen{border-radius:12px;background:var(--surface);border:1px solid var(--border-strong);padding:22px;box-shadow:0 16px 40px #122d5515}
.walk .walk-screen h3{font-size:22px;margin:0 0 16px}
.walk .walk-screen .walk-node{border-width:1px 0 0;border-radius:0;padding:18px 6px}
.walk .walk-photo{overflow:hidden;position:relative;max-width:100%;width:fit-content;margin:auto}
.walk .walk-photo img{display:block;max-width:100%;max-height:394px}
.walk .walk-pin{position:absolute;left:var(--x);top:var(--y);transform:translate(-50%,-50%);
 width:34px;height:34px;border-radius:50%;border:2px solid white;background:#052447;color:white;text-align:center;font:bold 17px system-ui}
.walk .walk-bounds{font-size:16px;color:var(--ink-soft);margin-bottom:12px}
@media screen {
 .walk.live-walk .walk-pin:hover{box-shadow:0 0 0 5px #4ee6fb99}
 .walk.live-walk button{cursor:pointer}
 .walk.live-walk button:focus-visible{outline:3px solid var(--signal);outline-offset:2px}
 .walk.live-walk .walk-node[aria-pressed=true]{box-shadow:inset 4px 0 var(--signal);background:var(--surface-alt)}
 .walk.live-walk .walk-pin[aria-pressed=true]{background:#04233f;box-shadow:0 0 0 5px #4ee6fb99}
 .walk.live-walk .walk-fact{display:none;border:none;font-size:23px;min-height:195px;line-height:1.55}
 .walk.live-walk .walk-fact.current{display:block}
 .walk.live-walk .walk-fact strong{font-size:32px;margin:16px 0}
 .walk.live-walk .walk-controls{display:flex;gap:12px;align-items:center;margin-top:16px}
 .walk.live-walk .walk-controls button{font-size:17px;padding:10px 16px;border:1px solid var(--border-strong);border-radius:5px;background:var(--surface)}
 .walk.live-walk .walk-controls button:disabled{opacity:.48;cursor:default}
 .walk.live-walk .walk-controls button:last-child{margin-left:auto}
 .walk.live-walk .walk-hint{display:block;font:600 16px var(--font-mono);color:var(--signal)}
 .walk.live-walk.zoomed img{transform:scale(1.8);transform-origin:var(--origin)}
 .walk.live-walk.zoomed .walk-pin{visibility:hidden}
}
@media screen and (prefers-reduced-motion:no-preference){
 .walk.live-walk img{transition:transform .35s}
 .walk.live-walk .walk-edge.current path:first-child{stroke-dasharray:5 4;animation:walkFlow .6s linear 3}
 .walk.live-walk .walk-fact.current{animation:walkIn .27s ease-out}
 @keyframes walkFlow{to{stroke-dashoffset:-18}}
 @keyframes walkIn{from{opacity:.35;transform:translateY(9px)}}
}
"""

SCRIPT = """
<script>
(() => {
 if (/[?&](export|static)=1/.test(location.search) || document.documentElement.classList.contains('static-export')) return;
 document.querySelectorAll('.deck-stage .walk').forEach(root=>{
   const nodes=[...root.querySelectorAll('[data-node]')], facts=[...root.querySelectorAll('.walk-fact')];
   const photo=root.querySelector('.walk-photo'), slide=root.closest('.slide');
   let step=0;
   const pick=key=>root.querySelector('[data-walk="'+key+'"]');
   function zoom(on){
     root.classList.toggle('zoomed',on);
     if(photo) pick('zoom').textContent=on?'还原':'放大';
   }
   function show(i){
     step=Math.max(0,Math.min(i,nodes.length-1));
     nodes.forEach((n,j)=>{
       n.setAttribute('aria-pressed',String(step===j));
       facts[j].classList.toggle('current',step===j);
     });
     root.querySelectorAll('.walk-edge').forEach((n,j)=>n.classList.toggle('current',step===j+1));
     root.querySelector('.walk-hint').textContent='STEP  0'+(step+1)+' / 0'+nodes.length;
     pick('prev').disabled=step===0;
     pick('next').disabled=step===nodes.length-1;
     if(photo) photo.style.setProperty('--origin',nodes[step].style.getPropertyValue('--x')+' '+nodes[step].style.getPropertyValue('--y'));
   }
   nodes.forEach((n,i)=>n.onclick=()=>show(i));
   pick('prev').onclick=()=>show(step-1);
   pick('next').onclick=()=>show(step+1);
   pick('reset').onclick=()=>{zoom(false);show(0)};
   if(photo) pick('zoom').onclick=()=>zoom(!root.classList.contains('zoomed'));
   root.addEventListener('keydown',e=>{
     if([' ','Enter'].includes(e.key)) e.stopPropagation();
     if(['ArrowUp','ArrowDown'].includes(e.key)){
       e.preventDefault();e.stopPropagation();show(step+(e.key==='ArrowDown'?1:-1));
     }
   });
   function focusState(){
     root.inert=!slide.classList.contains('active')&&!document.body.classList.contains('reading');
   }
   const observer=new MutationObserver(focusState);
   [slide,document.body].forEach(el=>observer.observe(el,{attributes:true,attributeFilter:['class']}));
   root.classList.add('live-walk'); show(0); focusState();
 });
})();
</script>
"""


def render(s, items):
    if s["layout"] not in MODES or not isinstance(items,list) or not 2<=len(items)<=5:
        raise ValueError("walkthrough 需要 2–5 个步骤和流程、架构或产品版式")
    product = s["layout"] in ("workspace","product-focus")
    photo = s.get("image")
    if photo and not product:
        raise ValueError("仅产品演示支持截图")
    nodes, facts = [], []
    edge = ('<svg aria-hidden="true" class="walk-edge" viewBox="0 0 240 24" fill="none" stroke="currentColor" stroke-width="2">'
            '<path d="M120 0V21"/><path d="M115 15L120 21L125 15"/></svg>')
    for i,it in enumerate(items,1):
        if not isinstance(it,dict) or not it.get("title") or not it.get("detail"):
            raise ValueError("每个交互步骤需要 title 和 detail")
        title, desc = esc(it["title"]), esc(it.get("desc"))
        facts.append(f'<div class="walk-fact"><strong>{i:02}　{title}</strong>{esc(it["detail"])}</div>')
        if photo:
            x,y = it.get("x"),it.get("y")
            if not all(type(v) in (int,float) and 0<=v<=100 for v in (x,y)):
                raise ValueError("图片热点 x、y 使用 0–100 百分比")
            nodes.append(f'<button type="button" data-node class="walk-pin" aria-label="{title}" style="--x:{x}%;--y:{y}%">{i}</button>')
        else:
            nodes.append(f'<button type="button" data-node class="walk-node"><b>{i:02}</b><strong>{title}</strong><span>{desc}</span></button>')
    panel = ("" if product else edge).join(nodes)
    if photo:
        panel = f'<div class="walk-photo"><img src="{esc(photo)}" alt="{esc(s.get("alt") or s["title"])}">{panel}</div>'
    elif product:
        panel = f'<div class="walk-screen"><h3>{esc(s.get("screen_title"))}</h3>{panel}</div>'
    actions = [("prev","上一步"),("next","下一步")]
    if photo:
        actions.append(("zoom","放大"))
    actions.append(("reset","重置"))
    controls = ''.join(f'<button type="button" data-walk="{key}">{label}</button>' for key,label in actions)
    bounds = esc(s.get("boundary") or s.get("subtitle"))
    return (f'<div class="walk"><div><div class="walk-bounds">{bounds}</div>{panel}</div>'
            f'<div class="walk-context"><div class="walk-hint"></div><div aria-live="polite">{"".join(facts)}</div>'
            f'<div class="walk-controls">{controls}</div></div></div>')
