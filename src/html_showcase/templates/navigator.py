"""Self-contained navigation for the live stage. No dependencies or network access."""

PANEL = """
<div class="jump-panel">
  <div class="jump-tools">
    <input id="jumpQuery" type="search" aria-label="搜索幻灯片" placeholder="搜索标题、正文，或输入页码" autocomplete="off" spellcheck="false">
    <span id="jumpCount" role="status"></span>
    <button id="jumpMode" type="button" aria-pressed="false">总览</button>
    <button id="jumpClose" type="button" onclick="toggleJump()" aria-label="关闭目录">×</button>
  </div>
  <div class="jump-split">
    <div id="jumpList" class="jump-grid" role="listbox" aria-label="匹配页面">{items}</div>
    <div class="jump-side">
      <div id="jumpPreview" aria-hidden="true" inert></div>
      <div id="jumpCaption"></div>
      <div class="jump-hint">↑ ↓ 选择　 Enter 跳转　 Esc 返回　 #12 定位页码</div>
    </div>
  </div>
</div>"""

CSS = """
#jumpMode {width:62px;font-size:15px;flex-shrink:0}
.jump-panel.overview {width:min(1500px,100%)}
.overview .jump-side {display:none}
.overview .jump-split {grid-template-columns:minmax(0,1fr)}
.overview .jump-grid {max-width:none;height:74dvh;grid-template-columns:repeat(auto-fill,minmax(min(260px,100%),1fr));gap:14px}
.overview .jump-card {padding:8px;align-self:start}
.overview .jump-title {white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.thumb {display:block;aspect-ratio:16/9;overflow:hidden;margin-bottom:8px;background:#102138;pointer-events:none}
.jump-modal {padding:clamp(10px,3vw,40px);background:rgba(5,13,27,.93)}
.jump-panel {width:min(1120px,100%);max-height:90dvh;display:flex;flex-direction:column;
  gap:16px;color:#eaf2ff;font:15px/1.45 var(--font-sans)}
.jump-tools {display:flex;align-items:center;gap:14px}
.jump-tools input {flex:1;min-width:0;background:#11233b;color:#fff;border:1px solid #6584a4;
  border-radius:9px;padding:12px 16px;font:inherit;font-size:16px;outline-color:#81c5ff;color-scheme:dark}
.jump-tools input::placeholder {color:#b9c9de}
.jump-tools button {font-size:26px;line-height:1;color:#fff;background:#203552;
  border:none;border-radius:9px;cursor:pointer;width:44px;height:44px}
.jump-split {display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:24px;min-height:0}
.jump-grid {grid-template-columns:1fr;align-content:start;height:min(65dvh,600px);gap:7px;
  overflow:auto;padding:4px;overscroll-behavior:contain;scrollbar-color:#536887 transparent}
.jump-card {min-width:0;overflow-wrap:anywhere;transition:background .12s}
.jump-card[hidden] {display:none}
.jump-card.active,.jump-card:hover {transform:none;background:#192e47;border-color:#426387}
.jump-card.active .jump-num:after {content:"  ·  当前页";color:#88dcfb}
.jump-card[aria-selected=true] {background:#193c63;border-color:#84c7ff;box-shadow:inset 3px 0 #84c7ff}
.jump-num {color:#b9cbe2}
.jump-side {min-width:0;align-self:start}
#jumpPreview {width:min(100%,88dvh);aspect-ratio:16/9;overflow:hidden;border-radius:7px;background:#142439}
#jumpCaption {margin:14px 0 8px;font-size:17px;font-weight:600;overflow-wrap:anywhere;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.jump-hint,#jumpCount {font-size:13px;color:#b5c9e0}
.float-nav {max-width:96vw;white-space:nowrap;overflow-x:auto;scrollbar-width:none}
body.jump-open .float-nav {visibility:hidden}
@media screen and (max-width:760px), screen and (max-height:450px) {
  .jump-side {display:none}
  .jump-split {grid-template-columns:minmax(0,1fr)}
  .jump-tools {gap:7px}
  .jump-panel {gap:8px}
  .jump-grid {height:calc(90dvh - 60px)}
  .jump-tools input {padding:11px 8px}
}
"""

SCRIPT = r"""
  const query = document.getElementById('jumpQuery');
  const count = document.getElementById('jumpCount');
  const preview = document.getElementById('jumpPreview');
  const caption = document.getElementById('jumpCaption');
  const closeJump = document.getElementById('jumpClose');
  const normalize = text => text.normalize('NFKC').toLowerCase().replace(/\s+/g,'');
  let matches = [], selected = -1, lastFocus = null, previewStage;
  jumpCards.forEach((card,i) => {
    card.id = 'jumpResult' + i;
    card.setAttribute('role','option');
    card.tabIndex = -1;
    card.addEventListener('mousemove', () => {
      if (selected !== i && !card.hidden && matchMedia('(hover:hover)').matches) choose(i, false);
    });
  });
  const mode = document.getElementById('jumpMode');
  const panel = mode.closest('.jump-panel');
  let overview = false;
  function miniature(host, index) {
    const shadow = host.shadowRoot || host.attachShadow({mode:'open'});
    if (!shadow.firstChild) {
      const style = document.createElement('style');
      style.textContent = deckCss + `
        .deck-stage {transform-origin:top left!important;pointer-events:none}
        *,*::before,*::after {animation:none!important;transition:none!important}
        .step-pill,.no-print,canvas {display:none!important}
        .slide,.step-hidden,.reveal-item {opacity:1!important;transform:none!important}
      `;
      const frame = document.createElement('div');
      frame.className = 'deck-stage';
      shadow.append(style,frame);
    }
    const frame = shadow.lastChild;
    const copy = slides[index].cloneNode(true);
    copy.classList.add('active');
    copy.querySelectorAll('.kpi-value[data-raw]').forEach(el => el.textContent = el.dataset.raw);
    copy.querySelectorAll('.step-hidden,.is-spotlighted').forEach(el => el.classList.remove('step-hidden','is-spotlighted'));
    frame.replaceChildren(copy);
    frame.style.transform = 'scale(' + host.clientWidth / 1280 + ')';
    return frame;
  }
  function showPreview() {
    if (!overview && selected >= 0 && preview.clientWidth) previewStage = miniature(preview,selected);
  }
  const sizes = new ResizeObserver(entries => entries.forEach(({target,contentRect}) => {
    if (target.shadowRoot) target.shadowRoot.lastChild.style.transform = 'scale(' + contentRect.width / 1280 + ')';
  }));
  function setOverview(on) {
    overview = on;
    mode.textContent = on ? '列表' : '总览';
    mode.setAttribute('aria-pressed',String(on));
    panel.classList.toggle('overview',on);
    sizes.disconnect();
    jumpCards.forEach((card,i) => {
      card.querySelector('.thumb')?.remove();
      if (!on) return;
      const host = document.createElement('span');
      host.className = 'thumb';
      host.setAttribute('aria-hidden','true');
      host.inert = true;
      card.prepend(host);
      miniature(host,i);
      sizes.observe(host);
    });
  }
  mode.onclick = () => {
    setOverview(!overview);
    choose(selected,true);
    query.focus({preventScroll:true});
  };
  function choose(i, scroll) {
    if (selected >= 0) jumpCards[selected].setAttribute('aria-selected','false');
    selected = i;
    if (i < 0) {
      query.removeAttribute('aria-activedescendant');
      caption.textContent = '没有匹配页面，请换个关键词。';
      if (previewStage) previewStage.replaceChildren();
      return;
    }
    const card = jumpCards[i];
    card.setAttribute('aria-selected','true');
    query.setAttribute('aria-activedescendant',card.id);
    caption.textContent = (i + 1) + ' / ' + slides.length + '　' + card.querySelector('.jump-title').textContent;
    if (scroll) card.scrollIntoView({block:'nearest'});
    showPreview();
  }
  function filterSlides() {
    const term = query.value.normalize('NFKC').trim().toLowerCase();
    const number = /^#?\d+$/.test(term) ? Number(term.replace('#','')) : -1;
    const exact = /^#\d+$/.test(term) || (number > 0 && number <= slides.length);
    const words = term.split(/\s+/);
    matches = [];
    jumpCards.forEach((card,i) => {
      const title = card.querySelector('.jump-title').textContent;
      const body = Array.from(slides[i].children)
          .filter(el => !el.matches('.slide-foot,.no-print'))
          .map(el => el.textContent).join(' ');
      const values = Array.from(slides[i].querySelectorAll('.kpi-value[data-raw]'), el => el.dataset.raw);
      const content = normalize([title,body,...values].join(' '));
      card.hidden = exact ? number !== i+1 : !words.every(word => content.includes(word));
      if (!card.hidden) matches.push(i);
    });
    count.textContent = matches.length ? matches.length + ' / ' + slides.length : '无结果';
    choose(matches.length ? (!term ? cur : matches[0]) : -1,true);
  }
  function hideNavigator() {
    if (document.activeElement.closest('#jumpModal')) document.activeElement.blur();
    document.body.classList.remove('jump-open');
    if (overview) setOverview(false);
    if (previewStage) previewStage.replaceChildren();
    if (lastFocus && lastFocus.isConnected) lastFocus.focus({preventScroll:true});
    lastFocus = null;
  }
  window.toggleJump = function(grid=false) {
    if (document.body.classList.contains('jump-open')) return hideNavigator();
    if (document.body.matches('.blackout-on,.help-open')) return;
    lastFocus = document.activeElement;
    document.body.classList.add('jump-open');
    if (grid === true) setOverview(true);
    query.value = '';
    filterSlides();
    query.focus({preventScroll:true});
  };
  query.setAttribute('role','combobox');
  query.setAttribute('aria-controls','jumpList');
  query.setAttribute('aria-expanded','true');
  query.addEventListener('input', filterSlides);
  window.addEventListener('resize', () => {
    if (document.body.classList.contains('jump-open')) showPreview();
  });
  window.addEventListener('keydown', e => {
    if (!document.body.classList.contains('jump-open')) return;
    e.stopImmediatePropagation();
    if (e.isComposing || e.keyCode === 229 || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'Escape') hideNavigator();
    else if (e.key === 'Tab') {
      const controls=[query,mode,closeJump];
      controls[(controls.indexOf(document.activeElement)+(e.shiftKey?2:1))%3].focus();
    }
    else if (e.key === 'Enter' && e.target === query) {
      if (selected >= 0) window.deckJump(selected);
    } else if (matches.length && ['ArrowUp','ArrowDown'].includes(e.key)) {
      const cols = overview ? getComputedStyle(document.getElementById('jumpList')).gridTemplateColumns.split(' ').length : 1;
      const next = matches.indexOf(selected) + (e.key === 'ArrowDown' ? cols : -cols);
      choose(matches[((next % matches.length) + matches.length) % matches.length],true);
    } else return;
    e.preventDefault();
  },true);

  let swipe = null;
  stage.addEventListener('touchstart', e => {
    swipe = null;
    if (e.touches.length !== 1 || document.body.matches('.jump-open,.blackout-on,.help-open,.reading,.inking') ||
        e.target.closest('button,a,input,textarea,select,video,audio,.exec-checklist,[data-prevent-swipe]') ||
        (window.visualViewport && window.visualViewport.scale > 1.01)) return;
    swipe = e.touches[0];
  }, {passive:true});
  stage.addEventListener('touchcancel', () => { swipe = null; }, {passive:true});
  stage.addEventListener('touchend', e => {
    const start = swipe, end = e.changedTouches[0];
    swipe = null;
    if (!start || !end || e.touches.length || start.identifier !== end.identifier) return;
    const dx = end.clientX - start.clientX, dy = end.clientY - start.clientY;
    if (Math.abs(dx) > 50 && Math.abs(dx) > 1.6*Math.abs(dy)) window.deckGo(dx < 0 ? 1 : -1);
  }, {passive:true});
"""
