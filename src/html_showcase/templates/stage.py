"""Slide stage styles, navigation and presenter interaction."""


from ..projection import STAGE_CSS
from ..text_editor import EDITOR
from . import navigator, live
from .stage_styles import stage_css


def render_stage(slide_els, jump_items, notes_json, times_json, presenter_html_json, target_sec, total, start_view="slides", editable=True, notes_allowed=True, positions=""):
    markup = "".join(slide_els)
    return f"""
<style>
{stage_css(markup)}{STAGE_CSS}
{navigator.CSS}
{live.CSS}
</style>
<div class="deck-viewport">
  <div class="deck-stage" id="deckStage">
    {markup}
    <div class="stage-progress no-print" id="stageProgress"></div>
  </div>
</div>
{live.CONTROLS}
<nav class="float-nav no-print">
  <button type="button" onclick="deckGo(-1)" title="上一页 (←)">←</button>
  <button type="button" id="deckPager" onclick="toggleJump()" title="点击或按 G/O 打开目录" style="font-family:var(--font-num);font-weight:700;">01 / {total:02d}</button>
  <button type="button" onclick="deckGo(1)" title="下一页 (→ / Space)">→</button>
  <button type="button" id="readToggle" title="连续阅读 V">阅读 V</button>
  <button type="button" id="inkToggle" title="临时批注 P">画笔 P</button>
  <button type="button" onclick="toggleJump(true)">总览 T</button>
  <button type="button" onclick="toggleJump()">搜索与目录 O</button>
  <button type="button" onclick="window.execReplayMotion && window.execReplayMotion(document.querySelector('.slide.active'))">动效 R</button>
  <button type="button" onclick="document.body.classList.toggle('laser-on')">激光 L</button>
  <button type="button" onclick="togglePresenter()" title="在独立窗口打开演讲者视图 (N)">演讲者视图 N</button>
  <button type="button" onclick="toggleBlackout()" title="一键黑屏控场 (B 或翻页笔 .)">黑屏 B</button>
  <button type="button" onclick="toggleFull()">全屏 F</button>
  <button type="button" id="deckTimer" onclick="toggleTimer()" title="单击计时 · 双击归零" style="font-family:var(--font-mono);">00:00</button>
  <button type="button" onclick="window.print()">PDF</button>
  <button type="button" onclick="toggleHelp()" title="快捷键速查 (?)">?</button>
</nav>
<div class="blackout-curtain no-print" id="deckBlackout" onclick="toggleBlackout()">
  <span class="blackout-hint">STAGE BLACKOUT · 按 B / . 或单击恢复画面</span>
</div>
<div class="help-modal no-print" id="helpModal" onclick="if(event.target===this)toggleHelp()">
  <div class="help-panel">
    <div class="help-head">
      <div>
        <div style="font-family:var(--font-mono);font-size:11.5px;color:#38BDF8;letter-spacing:0.08em;font-weight:700;">KEYNOTE CONTROLS</div>
        <div style="font-size:17px;font-weight:700;margin-top:2px;">现场讲演控场快捷键</div>
      </div>
      <button type="button" onclick="toggleHelp()" style="background:transparent;border:1px solid #2E466D;color:#CBD5E1;border-radius:4px;padding:3px 10px;cursor:pointer;font-size:12.5px;">Esc 关闭</button>
    </div>
    <div class="help-grid">
      <div class="help-row"><span>连续阅读 / 放映</span><span class="help-kbd">V</span></div>
      <div class="help-row"><span>画笔 / 完成批注</span><span class="help-kbd">P</span></div>
      <div class="help-row"><span>下一步 / 下一页</span><span class="help-kbd">→ / Space / PgDn</span></div>
      <div class="help-row"><span>上一步 / 上一页</span><span class="help-kbd">← / PgUp</span></div>
      <div class="help-row"><span>独立演讲者控台</span><span class="help-kbd">N</span></div>
      <div class="help-row"><span>全稿缩略图</span><span class="help-kbd">T</span></div>
      <div class="help-row"><span>搜索正文 / 按页码跳转</span><span class="help-kbd">O · G · /</span></div>
      <div class="help-row"><span>一键黑屏控场（兼容翻页笔）</span><span class="help-kbd">B / .</span></div>
      <div class="help-row"><span>现场红色激光笔</span><span class="help-kbd">L</span></div>
      <div class="help-row"><span>点击模块聚光高亮 / 恢复</span><span class="help-kbd">Click / Esc</span></div>
      <div class="help-row"><span>重播当页入场动效</span><span class="help-kbd">R</span></div>
      <div class="help-row"><span>沉浸式全屏投屏</span><span class="help-kbd">F</span></div>
      <div class="help-row"><span>互动自测勾选 / 重置</span><span class="help-kbd">1–9 / 0</span></div>
    </div>
  </div>
</div>
<div class="jump-modal no-print" id="jumpModal" role="dialog" aria-modal="true" aria-label="搜索与目录" onclick="if(event.target===this)toggleJump()">
  {navigator.PANEL.format(items="".join(jump_items))}
</div>
{positions}{EDITOR if editable else ""}<script>
(function() {{
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var jumpCards = Array.prototype.slice.call(document.querySelectorAll('.jump-card'));
  var notes = {notes_json};/*HS_NOTES*/
  var times = {times_json};
  var cur = 0;
  var stage = document.getElementById('deckStage');
  var pager = document.getElementById('deckPager');
  var prog = document.getElementById('stageProgress');
  var deckCss = Array.prototype.map.call(document.querySelectorAll('style'), function(s) {{ return s.textContent; }}).join('\\n');

  /* Per-tab isolated BroadcastChannel so multiple open decks never cross-talk */
  var sessionId = 'hs-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 8);
  var channelName = 'html-showcase-presenter-' + sessionId;
  var presenterWin = null;
  var presenterHTML = {presenter_html_json};
  var isStaticMode = !!(navigator.webdriver || /[?&](export|static)=1/.test(location.search));
  var bc = null;
  try {{ bc = ('BroadcastChannel' in window) ? new BroadcastChannel(channelName) : null; }} catch (e) {{}}

  /* Progressive Step-Build Registry (active only in live interactive presentation) */
  function collectSlideSteps(sl) {{
    if (isStaticMode || sl.getAttribute('data-step-reveal') !== '1') return [];
    var explicit = Array.prototype.slice.call(sl.querySelectorAll('[data-step]'));
    if (explicit.length > 1) return explicit;
    var body = sl.querySelector('.slide-body, .dh-body');
    if (!body) return [];
    var raw = Array.prototype.slice.call(
      body.querySelectorAll('.kpi-card, .spot-item, .card, .media-frame, .table-wrap, .tldr, .dh-sup-item')
    );
    var filtered = raw.filter(function(el) {{
      if (el.classList.contains('card') && el.querySelector('.card, .spot-item, .media-frame')) return false;
      return true;
    }});
    filtered.forEach(function(el) {{ el.classList.add('step-fragment'); }});
    return filtered.length > 1 ? filtered : [];
  }}
  var slideSteps = slides.map(collectSlideSteps);
  var curStep = 0;

  function applyStepVisibility(slIdx) {{
    var steps = slideSteps[slIdx] || [];
    var sl = slides[slIdx];
    var pgEl = sl ? sl.querySelector('.pg') : null;
    if (!steps.length) {{
      if (pgEl) {{
        var oldP = pgEl.querySelector('.step-pill');
        if (oldP) oldP.remove();
      }}
      return;
    }}
    steps.forEach(function(el, i) {{
      el.classList.toggle('step-hidden', i >= curStep);
    }});
    if (pgEl && !isStaticMode) {{
      var pill = pgEl.querySelector('.step-pill');
      if (!pill) {{
        pill = document.createElement('span');
        pill.className = 'step-pill no-print';
        pgEl.insertBefore(pill, pgEl.firstChild);
      }}
      pill.textContent = curStep + '/' + steps.length;
    }}
  }}

  function slideTitleOf(sl) {{
    if (!sl) return '';
    var t = sl.querySelector('.cover-title, .slide-title, .sec-div-title, .dh-kicker, .dh-claim');
    return t ? t.textContent.trim() : '';
  }}
  var agenda = slides.map(function(sl, i) {{
    var t = slideTitleOf(sl);
    var e = sl.querySelector('.slide-eyebrow, .dh-eyebrow, .sec-div-kicker');
    return {{ idx: i, title: t || ('第 ' + (i + 1) + ' 页'), eyebrow: e ? e.textContent.trim() : '' }};
  }});

  function slidePoints(sl) {{
    var out = [];
    sl.querySelectorAll('.bullet-list li').forEach(function(li) {{
      var t = li.textContent.trim(); if (t) out.push(t);
    }});
    if (!out.length) {{
      sl.querySelectorAll('.card-title, .dh-claim, .sec-div-sub').forEach(function(el) {{
        var t = el.textContent.trim(); if (t) out.push(t);
      }});
    }}
    return out.slice(0, 6);
  }}
  var seenPresenterIds = [];
  function handlePresenterMessage(e) {{
    var d = e && e.data;
    if (!d) return;
    if (d.__hsMsgId) {{
      if (seenPresenterIds.indexOf(d.__hsMsgId) !== -1) return;
      seenPresenterIds.push(d.__hsMsgId);
      if (seenPresenterIds.length > 60) seenPresenterIds.shift();
    }}
    if (d.type === 'presenter-ready') {{ pushPresenter(); return; }}
    if (d.type === 'presenter-closed') {{ presenterWin = null; return; }}
    if (d.type === 'laser' || d.type === 'laser-off') {{
      var lz = document.getElementById('execLaser');
      if (!lz) return;
      if (d.type === 'laser-off') {{ document.body.classList.remove('laser-on'); return; }}
      var lr = stage.getBoundingClientRect();
      document.body.classList.add('laser-on');
      lz.style.left = (lr.left + d.x * lr.width) + 'px';
      lz.style.top = (lr.top + d.y * lr.height) + 'px';
      return;
    }}
    if (d.type === 'spot') {{
      var sr = stage.getBoundingClientRect();
      var hit = document.elementFromPoint(sr.left + d.x * sr.width, sr.top + d.y * sr.height);
      var sp = hit && hit.closest ? hit.closest('[data-spotlight]') : null;
      if (!sp) {{
        document.body.classList.remove('has-spotlight');
        document.querySelectorAll('.is-spotlighted').forEach(function(x) {{ x.classList.remove('is-spotlighted'); }});
        return;
      }}
      var wasOn = sp.classList.contains('is-spotlighted');
      document.querySelectorAll('.is-spotlighted').forEach(function(x) {{ x.classList.remove('is-spotlighted'); }});
      if (wasOn) document.body.classList.remove('has-spotlight');
      else {{ document.body.classList.add('has-spotlight'); sp.classList.add('is-spotlighted'); }}
      return;
    }}
    if (d.type !== 'control') return;
    if (d.action === 'next') window.deckGo(1);
    else if (d.action === 'prev') window.deckGo(-1);
    else if (d.action === 'jump') window.deckJump(d.idx);
    else if (d.action === 'timer') window.toggleTimer();
    else if (d.action === 'blackout') window.toggleBlackout();
    else if (d.action === 'reset') {{ window.resetTimer(); }}
  }}
  window.addEventListener('message', handlePresenterMessage);
  if (bc) bc.onmessage = handlePresenterMessage;

  function presenterPayload() {{
    var sl = slides[cur];
    var tEl = sl.querySelector('.cover-title, .slide-title, .sec-div-title');
    var eEl = sl.querySelector('.slide-eyebrow, .dh-eyebrow, .sec-div-kicker');
    var nx = slides[cur + 1];
    var steps = slideSteps[cur] || [];
    return {{
      type: 'state', cur: cur, total: slides.length, colorMode: sl.dataset.colorMode || '',
      title: slideTitleOf(sl) || (tEl ? tEl.textContent.trim() : ''),
      eyebrow: eEl ? eEl.textContent.trim() : '',
      notes: notes[cur] || '', time: times[cur] || '',
      nextTitle: slideTitleOf(nx),
      hasNext: !!nx,
      nextNotes: nx ? (notes[cur + 1] || '') : '',
      nextSlideHTML: nx ? nx.outerHTML : '',
      points: slidePoints(sl), agenda: agenda,
      sec: sec, running: running,
      slideSec: Math.max(0, sec - slideStartSec),
      targetSec: targetSec,
      stepCur: curStep, stepTotal: steps.length,
      blackout: document.body.classList.contains('blackout-on'),
      slideHTML: sl.outerHTML, css: deckCss
    }};
  }}
  var pushSeq = 0;
  function pushPresenter(payload) {{
    var d = payload || presenterPayload();
    d.__hsMsgId = 'deck:' + (++pushSeq);
    try {{ if (bc) bc.postMessage(d); }} catch (e) {{}}
    try {{ if (presenterWin && !presenterWin.closed) presenterWin.postMessage(d, '*'); }} catch (e) {{}}
  }}
  window.togglePresenter = function() {{
    if (presenterWin && !presenterWin.closed) {{ presenterWin.close(); presenterWin = null; return; }}
    presenterWin = window.open('', channelName, 'width=760,height=900,menubar=no,toolbar=no');
    if (!presenterWin) return;
    try {{
      presenterWin.__HS_CHANNEL_NAME = channelName;
      presenterWin.document.open();
      presenterWin.document.write(presenterHTML);
      presenterWin.document.close();
    }} catch (e) {{}}
    setTimeout(pushPresenter, 260);
  }};

  function fitStage() {{
    var vw = Math.max(window.innerWidth, 320);
    var vh = Math.max(window.innerHeight, 240);
    var scale = Math.min(vw / 1280, vh / 720);
    stage.style.transform = 'scale(' + scale.toFixed(4) + ')';
  }}

  function initStepCountFor(idx, enterFromBack) {{
    var steps = slideSteps[idx] || [];
    if (!steps.length) return 0;
    if (enterFromBack) return steps.length;
    var initAttr = parseInt(slides[idx].getAttribute('data-step-initial') || '1', 10);
    if (isNaN(initAttr)) initAttr = 1;
    return Math.max(0, Math.min(steps.length, initAttr));
  }}

  function render(triggerMotion, enterFromBack) {{
    slides.forEach(function(el, i) {{ el.classList.toggle('active', i === cur); }});
    jumpCards.forEach(function(el, i) {{ el.classList.toggle('active', i === cur); }});
    redrawInk();
    updateReadPage();
    curStep = initStepCountFor(cur, !!enterFromBack);
    applyStepVisibility(cur);
    var p = (cur + 1 < 10 ? '0' : '') + (cur + 1) + ' / ' + (slides.length < 10 ? '0' : '') + slides.length;
    pager.textContent = p;
    prog.style.width = (((cur + 1) / slides.length) * 100).toFixed(1) + '%';
    document.body.classList.remove('has-spotlight');
    slideStartSec = sec;
    if (history.replaceState) history.replaceState(null, '', '#' + (cur + 1));
    if (triggerMotion && window.execReplayMotion) {{
      window.execReplayMotion(slides[cur]);
      applyStepVisibility(cur);
    }}
    pushPresenter();
    window.dispatchEvent(new CustomEvent('hs-slide-change', {{ detail: {{ index: cur }} }}));
  }}
  window.__hsDeck = {{
    cur: function() {{ return cur; }},
    getNote: function(i) {{ return notes[i] || ''; }},
    setNote: function(i, v) {{ notes[i] = String(v || ''); pushPresenter(); }},
    notesAllowed: {"true" if notes_allowed else "false"}
  }};

  var blackoutTimer = null;
  window.toggleBlackout = function(forceState) {{
    var on = (typeof forceState === 'boolean') ? forceState : !document.body.classList.contains('blackout-on');
    document.body.classList.toggle('blackout-on', on);
    document.body.classList.remove('blackout-settled');
    clearTimeout(blackoutTimer);
    if (on) {{
      blackoutTimer = setTimeout(function() {{ document.body.classList.add('blackout-settled'); }}, 1800);
    }}
    pushPresenter();
  }};

  window.toggleHelp = function() {{
    document.body.classList.toggle('help-open');
  }};

  window.deckGo = function(delta) {{
    if (document.body.classList.contains('blackout-on')) {{
      window.toggleBlackout(false);
      return;
    }}
    if (reading) {{ window.deckJump(cur + delta); return; }}
    var steps = slideSteps[cur] || [];
    if (delta > 0 && steps.length && curStep < steps.length) {{
      curStep++;
      applyStepVisibility(cur);
      pushPresenter();
      return;
    }}
    if (delta < 0 && steps.length) {{
      var minStep = Math.max(0, parseInt(slides[cur].getAttribute('data-step-initial') || '1', 10) || 0);
      if (curStep > minStep) {{
        curStep--;
        applyStepVisibility(cur);
        pushPresenter();
        return;
      }}
    }}
    var next = Math.max(0, Math.min(slides.length - 1, cur + delta));
    if (next !== cur) {{ cur = next; render(true, delta < 0); }}
  }};

  window.deckJump = function(idx) {{
    cur = Math.max(0, Math.min(slides.length - 1, idx));
    if (document.body.classList.contains('jump-open')) hideNavigator();
    document.body.classList.remove('blackout-on', 'help-open');
    render(!reading, false);
    alignReader();
  }};

  {navigator.SCRIPT}
  {live.SCRIPT}
  // A local brand stylesheet opts in only when it supplies both palettes.
  (function() {{
    let mode = getComputedStyle(document.documentElement).getPropertyValue('--deck-mode').trim();
    if (!['dark','light'].includes(mode)) return;
    const buttons = ['readToggle','readMore'].map(id => {{
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'color-switch';
      button.addEventListener('keydown', e => {{
        if (e.key === 'Enter' || e.key === ' ') e.stopPropagation();
      }});
      button.onclick = () => {{
        mode = mode === 'dark' ? 'light' : 'dark';
        applyMode();
        pushPresenter();
      }};
      document.getElementById(id).before(button);
      return button;
    }});
    function applyMode() {{
      slides.forEach(slide => slide.dataset.colorMode = mode);
      buttons.forEach(button => {{
        button.textContent = mode === 'dark' ? '☀ 浅色' : '☾ 深色';
        button.title = mode === 'dark' ? '全稿切换到浅色' : '全稿切换到深色';
        button.setAttribute('aria-label', button.title);
      }});
    }}
    applyMode();
  }})();
  window.toggleFull = function() {{
    if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(function(){{}});
    else document.exitFullscreen().catch(function(){{}});
  }};

  var sec = 0, running = false, iv = null;
  var timerBase = 0, secAtStart = 0, slideStartSec = 0;
  var targetSec = {target_sec};
  var timerBtn = document.getElementById('deckTimer');
  function tickPayload() {{ return {{ type: 'tick', sec: sec, running: running, slideSec: Math.max(0, sec - slideStartSec), targetSec: targetSec }}; }}
  function paintTimer() {{
    var m = (Math.floor(sec / 60) < 10 ? '0' : '') + Math.floor(sec / 60);
    var s = (sec % 60 < 10 ? '0' : '') + (sec % 60);
    timerBtn.textContent = m + ':' + s;
    timerBtn.style.color = sec >= targetSec ? '#FBBF24' : '';
    pushPresenter(tickPayload());
  }}
  function tickTimer() {{
    var s = secAtStart + Math.floor((Date.now() - timerBase) / 1000);
    if (s !== sec) {{ sec = s; paintTimer(); }}
  }}
  window.toggleTimer = function() {{
    if (running) {{ clearInterval(iv); iv = null; running = false; }}
    else {{ running = true; secAtStart = sec; timerBase = Date.now(); iv = setInterval(tickTimer, 250); }}
    pushPresenter(tickPayload());
  }};
  window.resetTimer = function() {{
    clearInterval(iv); iv = null; running = false; sec = 0; secAtStart = 0; slideStartSec = 0; paintTimer();
  }};
  if (timerBtn) {{
    timerBtn.addEventListener('dblclick', function() {{ window.resetTimer(); }});
  }}

  window.addEventListener('resize', fitStage);

  /* Floating toolbar: hidden from the audience, wakes on pointer movement */
  var uiTimer = null;
  function wakeUI() {{
    document.body.classList.add('ui-awake');
    clearTimeout(uiTimer);
    uiTimer = setTimeout(function() {{ document.body.classList.remove('ui-awake'); }}, 2200);
  }}
  window.addEventListener('mousemove', wakeUI, {{ passive: true }});
  window.addEventListener('touchstart', wakeUI, {{ passive: true }});

  window.addEventListener('keydown', function(e) {{
    if (e.isComposing || e.keyCode === 229 || e.altKey || e.target.matches?.('input,textarea,select,[contenteditable]')) return;
    if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === 'f') {{
      e.preventDefault(); window.toggleJump(); return;
    }}
    if (e.metaKey || e.ctrlKey) return;
    if (e.key === 'Escape') {{
      document.body.classList.remove('jump-open', 'help-open');
      if (document.body.classList.contains('blackout-on')) window.toggleBlackout(false);
      return;
    }}
    if (e.key === '?' || e.key === 'h' || e.key === 'H') {{ window.toggleHelp(); return; }}
    if (document.body.classList.contains('jump-open') || document.body.classList.contains('help-open')) return;
    if (e.key === 'b' || e.key === 'B' || e.key === '.') {{ window.toggleBlackout(); return; }}
    if (!e.metaKey && !e.ctrlKey && e.key.toLowerCase() === 't') {{ e.preventDefault(); window.toggleJump(true); return; }}
    if (e.key === 'g' || e.key === 'G' || e.key === 'o' || e.key === 'O' || e.key === '/') {{ e.preventDefault(); window.toggleJump(); }}
    else if (e.key === 'f' || e.key === 'F') {{ window.toggleFull(); }}
    else if (e.key === 'Home') {{ window.deckJump(0); }}
    else if (e.key === 'End') {{ window.deckJump(slides.length - 1); }}
    else if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ' || e.key === 'Enter') {{ e.preventDefault(); window.deckGo(1); }}
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{ e.preventDefault(); window.deckGo(-1); }}
    else if (e.key === 'n' || e.key === 'N') {{ window.togglePresenter(); }}
  }});

  var initH = parseInt(location.hash.slice(1), 10);
  if (initH >= 1 && initH <= slides.length) cur = initH - 1;

  fitStage();
  render(false);
  var initialView = new URLSearchParams(location.search).get('view') || '{start_view if start_view in ("scroll","mobile") else "slides"}';
  if (!isStaticMode && (initialView === 'scroll' || (initialView === 'mobile' && innerWidth <= 760))) toggleReading();
}})();
</script>
"""
