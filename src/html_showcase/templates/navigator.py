"""Self-contained navigation for the live stage. No dependencies or network access."""

PANEL = """
<div class="jump-panel">
  <div class="jump-tools">
    <input id="jumpQuery" type="search" aria-label="搜索幻灯片" placeholder="搜索标题、正文，或输入页码" autocomplete="off" spellcheck="false">
    <span id="jumpCount" role="status"></span>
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
  function showPreview() {
    if (selected < 0 || !preview.clientWidth || !preview.attachShadow) return;
    if (!previewStage) {
      const shadow = preview.attachShadow({mode:'open'});
      const style = document.createElement('style');
      style.textContent = deckCss + `
        .deck-stage {transform-origin:top left!important;pointer-events:none}
        *,*::before,*::after {animation:none!important;transition:none!important}
        .step-pill,.no-print {display:none!important}
        .slide,.step-hidden,.reveal-item {opacity:1!important;transform:none!important}
      `;
      previewStage = document.createElement('div');
      previewStage.className = 'deck-stage';
      shadow.append(style,previewStage);
    }
    const copy = slides[selected].cloneNode(true);
    copy.classList.add('active');
    copy.querySelectorAll('.kpi-value[data-raw]').forEach(el => el.textContent = el.dataset.raw);
    copy.querySelectorAll('.step-hidden,.is-spotlighted').forEach(el => el.classList.remove('step-hidden','is-spotlighted'));
    previewStage.replaceChildren(copy);
    previewStage.style.transform = 'scale(' + preview.clientWidth / 1280 + ')';
  }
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
    if (previewStage) previewStage.replaceChildren();
    if (lastFocus && lastFocus.isConnected) lastFocus.focus({preventScroll:true});
    lastFocus = null;
  }
  window.toggleJump = function() {
    if (document.body.classList.contains('jump-open')) return hideNavigator();
    if (document.body.matches('.blackout-on,.help-open')) return;
    lastFocus = document.activeElement;
    document.body.classList.add('jump-open');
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
    else if (e.key === 'Tab') (document.activeElement === query ? closeJump : query).focus();
    else if (e.key === 'Enter' && e.target === query) {
      if (selected >= 0) window.deckJump(selected);
    } else if (matches.length && ['ArrowUp','ArrowDown'].includes(e.key)) {
      const next = matches.indexOf(selected) + (e.key === 'ArrowDown' ? 1 : -1);
      choose(matches[(next + matches.length) % matches.length],true);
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
