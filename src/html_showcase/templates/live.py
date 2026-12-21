"""Reading and temporary slide ink. The original slide DOM stays printable."""

CONTROLS = """
<nav class="reader-tools no-print" aria-label="连续阅读">
  <button id="readBack" type="button">‹ 放映</button>
  <button id="readPage" type="button" title="搜索与目录" onclick="toggleJump()"></button>
  <button type="button" id="readLess" aria-label="缩小">−</button>
  <button type="button" id="readReset" title="适合宽度"></button>
  <button type="button" id="readMore" aria-label="放大">＋</button>
</nav>
<nav class="ink-tools no-print" aria-label="临时批注">
  <button type="button" data-ink="#f23f53" aria-label="红笔" aria-pressed="true"></button>
  <button type="button" data-ink="#177cf5" aria-label="蓝笔" aria-pressed="false"></button>
  <button type="button" data-ink="#ffc32e" aria-label="黄笔" aria-pressed="false"></button>
  <button type="button" id="inkUndo" title="撤销上一笔">撤销</button>
  <button type="button" id="inkClear" title="清空本页">清页</button>
  <button type="button" id="inkDone">完成</button>
</nav>
"""

CSS = """
.reader-tools,.ink-tools,#slideInk {display:none}
@media screen {
  .help-panel {max-height:90dvh;overflow:auto}
  .reader-tools,.ink-tools {align-items:center;justify-content:center;gap:5px;
    background:#101d30;color:#eef6ff;position:fixed;z-index:55}
  .reader-tools {top:0;left:0;right:0;height:50px;border-bottom:1px solid #314258}
  .ink-tools {top:10px;left:50%;transform:translateX(-50%);padding:5px 9px;
    box-shadow:0 3px 16px #0a162332;border-radius:24px;border:1px solid #54647a}
  :is(.reader-tools,.ink-tools) button {font:600 14px var(--font-sans);border:none;
    color:inherit;background:transparent;padding:7px 10px;white-space:nowrap;cursor:pointer;border-radius:14px}
  :is(.reader-tools,.ink-tools) button:hover {background:#29476a}
  #readPage {color:#9cd2ff;min-width:85px}
  #readReset {min-width:65px}
  .ink-tools button[data-ink] {width:22px;height:22px;border-radius:50%;margin:3px}
  .ink-tools [aria-pressed=true] {outline:2px solid white;outline-offset:2px}
  .ink-tools #inkDone {color:#99dbff}
  body.reading .reader-tools,body.inking .ink-tools {display:flex}
  body:is(.reading,.inking) .float-nav {display:none}
  body.reading .deck-viewport {display:block;height:calc(100dvh - 50px);margin-top:50px;
    overflow:auto;overflow-anchor:none;overscroll-behavior:contain;scrollbar-color:#475b74 #0b1421;
    padding:12px 0 0;background:#101722}
  body.reading .deck-stage {display:flex;flex-direction:column;gap:24px;height:auto;
    transform:none!important;zoom:var(--reader-fit);background:none;box-shadow:none;margin:0 auto}
  body.reading .deck-stage .slide {position:relative;width:1280px;height:720px;flex:none;
    opacity:1;transform:none;transition:none;pointer-events:auto;box-shadow:0 2px 14px #0005}
  body.reading.has-spotlight .deck-stage [data-spotlight] {opacity:1!important;filter:none!important;transform:none!important}
  body.reading :is(.stage-progress,.step-pill) {display:none}
  html body.reading .slide :is(.step-fragment,.reveal-item,.anim-bar-x,.anim-bar-y,.anim-line-path,
    .anim-donut-seg,.anim-pulse,.anim-flow-edge,.anim-sweep,.anim-arrow-nudge,.anim-score-pop) {
    opacity:1!important;animation:none!important;transition:none!important;transform:none!important;
    stroke-dashoffset:0!important;pointer-events:auto!important}
  #slideInk {position:absolute;inset:0;width:1280px;height:720px;z-index:32;pointer-events:none}
  body:not(.reading) #slideInk {display:block}
  body.inking #slideInk {pointer-events:auto;touch-action:none;cursor:crosshair}
}
@media screen and (max-width:600px) {
  .help-grid {grid-template-columns:1fr}
  .float-nav button {padding:7px}
  .ink-tools {gap:2px}
  .ink-tools button,.reader-tools button {padding:7px}
}
"""

SCRIPT = r"""
  const byId = id => document.getElementById(id);
  const viewport = stage.parentElement;
  let reading = false, magnification = 1, readerFrame = 0;
  function updateReadPage() {
    byId('readPage').textContent = '目录 ' + (cur+1) + ' / ' + slides.length;
  }
  function alignReader() {
    if (!reading) return;
    const rect = slides[cur].getBoundingClientRect();
    viewport.scrollTop += rect.top - viewport.getBoundingClientRect().top - 12;
    updateReadPage();
  }
  function sizeReader() {
    if (!reading) return;
    const fit = Math.min(1,(viewport.clientWidth - 16)/1280) * magnification;
    stage.style.setProperty('--reader-fit',fit);
    const h = slides[0].getBoundingClientRect().height;
    viewport.style.paddingBottom = Math.max(12,viewport.clientHeight - h - 12) + 'px';
    byId('readReset').textContent = Math.round(magnification*100) + '%';
    viewport.scrollLeft = 0;
    alignReader();
  }
  function readPosition() {
    readerFrame = 0;
    if (!reading || slides.length < 2) return;
    const first = slides[0].getBoundingClientRect();
    const pitch = slides[1].getBoundingClientRect().top - first.top;
    if (!pitch) return;
    const y = viewport.getBoundingClientRect().top + 12 - first.top;
    const next = Math.min(slides.length-1,Math.max(0,Math.floor((y+Math.min(pitch*.45,viewport.clientHeight*.45))/pitch)));
    if (cur !== next) {
      cur = next;
      render(false);
    }
  }
  viewport.addEventListener('scroll', () => {
    if (reading && !readerFrame) readerFrame = requestAnimationFrame(readPosition);
  },{passive:true});
  function toggleReading() {
    if (document.body.matches('.jump-open,.blackout-on,.help-open')) return;
    if (reading) { cancelAnimationFrame(readerFrame); readPosition(); }
    setPen(false);
    reading = !reading;
    document.body.classList.remove('has-spotlight','laser-on');
    document.body.classList.toggle('reading',reading);
    if (reading) {
      stage.querySelectorAll('.kpi-value[data-raw]').forEach(el => el.textContent = el.dataset.raw);
      magnification = 1;
      sizeReader();
    } else {
      viewport.style.paddingBottom = '';
      stage.style.removeProperty('--reader-fit');
      viewport.scrollTop = viewport.scrollLeft = 0;
      fitStage();
      render(true);
    }
  }
  function zoomReader(delta) {
    magnification = delta ? Math.max(1,Math.min(4,magnification+delta)) : 1;
    sizeReader();
  }
  byId('readMore').onclick = () => zoomReader(.5);
  byId('readLess').onclick = () => zoomReader(-.5);
  byId('readReset').onclick = () => zoomReader(0);
  byId('readToggle').onclick = byId('readBack').onclick = toggleReading;
  window.addEventListener('resize',sizeReader);

  // Strokes use slide coordinates and live only for this window's lifetime.
  const ink = document.createElement('canvas');
  ink.id = 'slideInk';
  ink.className = 'no-print';
  ink.dataset.preventSwipe = '';
  ink.width = 2560; ink.height = 1440;
  ink.setAttribute('aria-hidden','true');
  stage.append(ink);
  const strokes = slides.map(() => []);
  let pen = false, color = '#f23f53', path = null, pointer = null, ctx;
  function paint(points, shade) {
    ctx.strokeStyle = shade;
    ctx.beginPath();
    ctx.moveTo(points[0].x,points[0].y);
    for (const pt of points) ctx.lineTo(pt.x,pt.y);
    ctx.stroke();
  }
  function releasePen() {
    if (pointer !== null && ink.hasPointerCapture(pointer)) ink.releasePointerCapture(pointer);
    path = pointer = null;
  }
  function redrawInk() {
    releasePen();
    if (!ctx) return;
    ctx.clearRect(0,0,1280,720);
    for (const line of strokes[cur]) paint(line.points,line.color);
  }
  function setPen(on) {
    pen = on && !reading;
    if (pen) {
      document.body.classList.remove('laser-on','has-spotlight');
      if (!ctx) {
        ctx = ink.getContext('2d');
        ctx.scale(2,2);
        ctx.lineCap = ctx.lineJoin = 'round';
        ctx.lineWidth = 4;
      }
    }
    document.body.classList.toggle('inking',pen);
    redrawInk();
  }
  const colors = document.querySelectorAll('.ink-tools [data-ink]');
  colors.forEach(btn => {
    btn.style.background = btn.dataset.ink;
    btn.onclick = () => {
      color = btn.dataset.ink;
      colors.forEach(item => item.setAttribute('aria-pressed',String(item===btn)));
    };
  });
  byId('inkToggle').onclick = () => setPen(true);
  byId('inkDone').onclick = () => setPen(false);
  byId('inkUndo').onclick = () => { strokes[cur].pop(); redrawInk(); };
  byId('inkClear').onclick = () => { strokes[cur].length = 0; redrawInk(); };
  function toSlide(e) {
    const r = ink.getBoundingClientRect();
    return {x:(e.clientX-r.left)*1280/r.width,y:(e.clientY-r.top)*720/r.height};
  }
  ink.onpointerdown = e => {
    if (!pen || pointer !== null || e.button !== 0) return;
    pointer = e.pointerId;
    ink.setPointerCapture(pointer);
    const pt = toSlide(e);
    path = {color,points:[pt,{x:pt.x+.01,y:pt.y}]};
    strokes[cur].push(path);
    paint(path.points,color);
  };
  ink.onpointermove = e => {
    if (!path || e.pointerId !== pointer) return;
    const pt = toSlide(e);
    paint([path.points[path.points.length-1],pt],path.color);
    path.points.push(pt);
  };
  ink.onpointerup = ink.onpointercancel = ink.onlostpointercapture = e => {
    if (pointer===e.pointerId) releasePen();
  };
  window.addEventListener('keydown',e => {
    if (document.body.matches('.jump-open,.help-open,.blackout-on') || e.isComposing ||
        e.altKey || e.target.matches?.('input,textarea,select,[contenteditable]')) return;
    const k = e.key.toLowerCase();
    if (pen && (e.ctrlKey || e.metaKey) && k==='z') byId('inkUndo').click();
    else if (e.ctrlKey || e.metaKey) return;
    else if (k==='v' && !e.repeat) toggleReading();
    else if (k==='p' && !e.repeat && !reading) setPen(!pen);
    else if (k==='escape' && pen) setPen(false);
    else if (k==='escape' && reading) toggleReading();
    else if (reading && ['+','=','-'].includes(k)) zoomReader(k==='-'?-.5:.5);
    else if (reading && ['home','end'].includes(k)) window.deckJump(k==='home'?0:slides.length-1);
    else if (reading && ['arrowup','arrowdown','pageup','pagedown',' '].includes(k)) {
      e.stopImmediatePropagation(); return;
    } else if ((reading || pen) && (k==='l' || k==='r')) { e.stopImmediatePropagation(); return; }
    else return;
    e.stopImmediatePropagation(); e.preventDefault();
  },true);
"""
