"""Position selected slide components in stage coordinates, including static exports."""
import json
import math

# Ordinals are per selector, so stage controls and animation elements don't shift them.
MOVABLE = [
    ".ph-title", ".ph-lead", ".ph-stat", ".cover-title", ".cover-sub", ".slide-title", ".slide-lead", ".biz-title",
    ".sec-div-title", ".dh-main", ".dh-claim", ".biz-copy", ".biz-bars", ".biz-num",
    ".kpi-card", ".card", ".slide-body .bullet-list > li", ".biz-entry", ".biz-layer",
    ".dh-sup-item", ".slide-body table", ".slide-body figure", ".slide-body > .grid"
]


def position_script(slides):
    moves = []
    for page, slide in enumerate(slides):
        for item in slide.get("block_offsets", []):
            if not isinstance(item,dict) or item.get("selector") not in MOVABLE:
                raise ValueError("block_offsets 仅支持允许拖动的模块")
            i, x, y = (item.get(k) for k in ("index","x","y"))
            if type(i) is not int or i < 0 or not all(
                    type(n) in (float,int) and math.isfinite(n) and abs(n)<=4096 for n in (x,y)):
                raise ValueError("无效的模块序号或偏移量")
            moves.append([page,item["selector"],i,x,y])
    if not moves:
        return ""
    return """<script>(() => {
      const pages=document.querySelectorAll('.slide');
      for (const [p,selector,i,x,y] of %s) {
        const el=pages[p]?.querySelectorAll(selector)[i];
        if (!el) continue;
        el.style.translate=x+'px '+y+'px';
        el.dataset.hsPosition=x+','+y;
      }
      document.currentScript.remove();
    })();</script>""" % json.dumps(moves)


POSITION_EDITOR = r"""
  const movable = %s;
  function offsets(sl) {
    const out=[];
    for (const el of sl.querySelectorAll('[data-hs-position]')) {
      const selector=movable.find(sel=>el.matches(sel));
      if (!selector) continue;
      const index=Array.from(sl.querySelectorAll(selector)).indexOf(el);
      const [x,y]=el.dataset.hsPosition.split(',').map(Number);
      if (x || y) out.push({selector,index,x,y});
    }
    return out;
  }

  function position(el,x,y) {
    if (!x && !y) {
      el.style.removeProperty('translate');
      delete el.dataset.hsPosition;
    } else {
      el.style.translate=x+'px '+y+'px';
      el.dataset.hsPosition=x+','+y;
    }
  }
  function guide(axis,point) {
    const line=$('#guide'+axis);
    line.hidden=point==null;
    if (!line.hidden) line.style[axis==='X'?'left':'top']=point+'px';
  }
  function snap(points, targets, axis, disabled) {
    let shift=0, best=6, target=null;
    if (!disabled) for (const p of points) for (const t of targets) {
      if (Math.abs(t-p)<best) {best=Math.abs(t-p); shift=t-p; target=t;}
    }
    guide(axis,target);
    return shift;
  }
  let drag=null, suppressClick=false;
  function endDrag(cancel) {
    if (!drag) return;
    const {el,id,old,x,y,moved}=drag;
    drag=null;
    guide('X'); guide('Y');
    if (el.hasPointerCapture(id)) el.releasePointerCapture(id);
    if (!moved) return;
    suppressClick=true;
    setTimeout(()=>{suppressClick=false;},0);
    position(el,...old);
    if (cancel || (x===old[0] && y===old[1])) return;
    const run=forward=>[el,peers.get(el)].forEach(n=>position(n,...(forward?[x,y]:old)));
    run(true); pushRecord({run});
    mark(el); updateBlockToolbar(el);
  }
  window.addEventListener('pointerdown', e=>{
    if (!deck || panel.hidden || e.button!==0 || drag || e.target===host || !$('#dragMode').checked) return;
    const el=e.target.closest?.(movable.join(','));
    const sl=el?.closest('.slide');
    if (!sl || !peers.has(el) || e.target.closest('button,a,input,textarea,.walk-photo')) return;
    finish();
    const frame=sl.getBoundingClientRect(), box=el.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const xs=[frame.left+frame.width/2], ys=[frame.top+frame.height/2];
    for (const other of sl.querySelectorAll(movable.join(','))) {
      if (other.contains(el) || el.contains(other)) continue;
      const b=other.getBoundingClientRect();
      if (b.width && b.height) {
        xs.push(b.left,b.right,b.left+b.width/2); ys.push(b.top,b.bottom,b.top+b.height/2);
      }
    }
    const old=(el.dataset.hsPosition || '0,0').split(',').map(Number);
    drag={id:e.pointerId,el,box,frame,xs,ys,old,px:e.clientX,py:e.clientY,
          sx:box.width/(el.offsetWidth || box.width),sy:box.height/(el.offsetHeight || box.height)};
  },true);
  window.addEventListener('pointermove',e=>{
    const d=drag;
    if (!d || d.id!==e.pointerId) return;
    const {el,frame,box,old,xs,ys}=d;
    let dx=e.clientX-d.px,dy=e.clientY-d.py;
    if (!d.moved && Math.hypot(dx,dy)<4) return;
    if (!d.moved && el.isConnected) {
      try {el.setPointerCapture(d.id);} catch (_) {}
      getSelection()?.removeAllRanges();
    }
    d.moved=true;
    e.preventDefault(); e.stopImmediatePropagation();
    dx+=snap([box.left+dx,box.right+dx,box.left+dx+box.width/2],xs,'X',e.altKey);
    dy+=snap([box.top+dy,box.bottom+dy,box.top+dy+box.height/2],ys,'Y',e.altKey);
    dx=Math.max(frame.left-box.left,Math.min(frame.right-box.right,dx));
    dy=Math.max(frame.top-box.top,Math.min(frame.bottom-box.bottom,dy));
    d.x=Math.round(old[0]+dx/d.sx); d.y=Math.round(old[1]+dy/d.sy);
    position(el,d.x,d.y);
  },true);
  window.addEventListener('pointerup',e=>{if (drag?.id===e.pointerId) endDrag(false);},true);
  window.addEventListener('pointercancel',()=>endDrag(true),true);
  window.addEventListener('blur',()=>endDrag(true));
  $('#dragMode').onchange=()=>document.body.toggleAttribute('data-hs-drag', $('#dragMode').checked);
  $('#resetMoves').onclick=()=>{
    const targets=Array.from(activeSlide()?.querySelectorAll('[data-hs-position]') || []);
    if (!targets.length) return;
    const prev=targets.map(el=>el.dataset.hsPosition.split(',').map(Number));
    const run=fwd=>targets.forEach((el,i)=>[el,peers.get(el)].forEach(n=>position(n,...(fwd?[0,0]:prev[i]))));
    run(true); pushRecord({run});
  };
""" % json.dumps(MOVABLE)
