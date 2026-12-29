"""Offline visual layout studio, block editor, chart & hotspot tuner, facts ledger, and HTML/JSON exporter.
Install after content, before stage/motion initialization.
"""

from .editor_blocks_js import BLOCKS_EDITOR
from .editor_charts_js import CHARTS_EDITOR
from .editor_layout_js import LAYOUT_EDITOR
from .editor_sync_js import SYNC_EDITOR
from .editor_gate_js import GATE_EDITOR
from .ledger_editor import LEDGER_EDITOR
from .editor_drafts import DRAFT_EDITOR
from .editor_position import POSITION_EDITOR
from .editor_photos import PHOTO_UI, PHOTO_EDITOR

EDITOR = r"""<script id="hs-text-editor">
(() => {
  const script = document.currentScript;
  const query = new URLSearchParams(location.search);
  if (self !== top || query.get('static') === '1' || query.get('export') === '1' ||
      ((navigator.webdriver || /HeadlessChrome/.test(navigator.userAgent)) && !query.has('edit'))) return;

  // Keep a detached, inert copy before the presentation adds UI, animations and ink.
  const inert = document.createElement('template').content.ownerDocument;
  const source = inert.importNode(document.documentElement, true);
  const originals = source.querySelectorAll('body *');
  const peers = new WeakMap();
  peers.set(document.body, source.querySelector('body'));
  document.querySelectorAll('body *').forEach((el, i) => peers.set(el, originals[i]));
  function bindTree(liveEl, peerEl) {
    if (!liveEl || !peerEl) return;
    peers.set(liveEl, peerEl);
    const a = liveEl.querySelectorAll('*'), b = peerEl.querySelectorAll('*');
    a.forEach((n, i) => { if (b[i]) peers.set(n, b[i]); });
  }

  const TRANSIENT_ATTRS = new Set([
    'data-hs-picked', 'data-hs-overflow', 'data-hs-block', 'data-hs-edited', 'data-hs-struct-edited'
  ]);
  const deck = document.documentElement.dataset.layout === 'slide-deck';
  const srcTagInit = source.querySelector('#hs-source-data');
  const hasSourceData = Boolean(srcTagInit);
  let initialPayload = null;
  try { if (srcTagInit) initialPayload = JSON.parse(srcTagInit.textContent); } catch (e) {}

  // Working copies of structured chart specs & facts ledger for lossless round-trip
  const chartDrafts = new Map();
  let factsDraft = initialPayload?.data?.facts ? JSON.parse(JSON.stringify(initialPayload.data.facts)) : null;
  let ledgerMeta = Array.isArray(initialPayload?.ledger) ? initialPayload.ledger : [];

  const host = document.createElement('div');
  host.id = 'hs-editor';
  host.className = 'no-print';
  const root = host.attachShadow({mode: 'open'});
  root.innerHTML = `
    <style>
      :host{all:initial;position:fixed;right:12px;top:12px;z-index:2147483646;
        max-width:calc(100vw - 24px);font:12.5px/1.45 system-ui,-apple-system,sans-serif;color:#192739}
      :host(.low){top:auto;bottom:68px}
      [hidden]{display:none!important}
      button,textarea,input{font:inherit;box-sizing:border-box}
      button{border:1px solid #d5dfec;border-radius:7px;padding:5px 9px;background:#f4f7fb;color:#192739;cursor:pointer;white-space:nowrap}
      button:hover:not(:disabled){background:#e2ecf8;border-color:#b6c9e4}
      button[aria-pressed="true"],button.active{background:#1756c3;color:#fff;border-color:#1756c3}
      button:disabled{opacity:.42;cursor:default}
      section,#open{background:#fff;box-shadow:0 6px 26px #0f25442b;border:1px solid #cbd5e1;border-radius:13px}
      #open{opacity:.82;font-weight:600;padding:7px 12px;border-radius:11px}
      #open:hover,#open:focus{opacity:1}
      section{width:336px;max-width:100%;box-sizing:border-box;padding:11px 12px;max-height:calc(100dvh - 84px);overflow-y:auto}
      header,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:5px}
      .wrap{flex-wrap:wrap;justify-content:flex-start}
      small{color:#536681;font-size:11.5px}
      p{margin:8px 0;color:#52647a;font-size:12px}
      textarea{padding:7px 8px;width:100%;height:76px;resize:vertical;display:block;margin:7px 0;
        border-radius:7px;border:1px solid #9baec3;outline-color:#2467dc;color:#102744;background:#fff;font-size:14px;line-height:1.45}
      #noteField{height:60px;font-size:12.5px;margin:6px 0 2px}
      .gate{margin:7px 0;padding:5px 8px;border-radius:7px;font-size:11.5px;font-weight:600;border:1px solid transparent}
      .gate.ok{background:#ecfdf5;color:#065f46;border-color:#a7f3d0}
      .gate.warn{background:#fffbeb;color:#92400e;border-color:#fde68a}
      .gate.err{background:#fef2f2;color:#b91c1c;border-color:#fecaca}
      .box{margin:7px 0;padding:8px;border:1px solid #e2e8f0;border-radius:9px;background:#f8fafc}
      .box-title{font-size:11.5px;font-weight:700;color:#334155;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center}
      .ctrl{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:6px}
      .ctrl:first-of-type{margin-top:0}
      .ctrl label{color:#475569;font-size:11.5px;flex-shrink:0}
      input[type="range"]{flex:1;min-width:0;accent-color:#1756c3}
      .in{border:1px solid #cbd5e1;border-radius:6px;padding:3px 6px;background:#fff;color:#0f172a;font-size:12px;min-width:0}
      .in-num{width:68px;text-align:right;font-variant-numeric:tabular-nums}
      .grid-row{display:flex;align-items:center;gap:5px;margin-top:5px}
      .fact-card{padding:6px;border:1px solid #e2e8f0;border-radius:7px;background:#fff;margin-top:6px}
      .tag{display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:700}
      .tag.measured{background:#dcfce7;color:#166534}
      .tag.derived,.tag.target,.tag.estimated{background:#dbeafe;color:#1e40af}
      .tag.pending{background:#fef3c7;color:#92400e}
      .mini{padding:3px 7px;font-size:11.5px;border-radius:6px}
      .danger{color:#b91c1c}
      details{margin:7px 0;border:1px solid #e2e8f0;border-radius:9px;padding:6px 8px;background:#f8fafc}
      summary{cursor:pointer;font-size:11.5px;font-weight:700;color:#334155;user-select:none}
      footer{margin-top:8px;padding-top:8px;border-top:1px solid #e2e8f0}
      #save{background:#1756c3;color:#fff;border-color:#1756c3;font-weight:600}
      #save:hover{background:#103e90}
      #exportJson{background:#eef4ff;color:#1756c3;border-color:#bfd3f8;font-weight:600}
      #textField.inline{position:fixed;z-index:4;margin:0;padding:2px 4px;resize:none;border:2px solid #2563eb;box-shadow:0 4px 16px #0f172a22}
      .guide{position:fixed;background:#e11d79;pointer-events:none;z-index:5}
      #guideX{height:100vh;top:0;width:1px}
      #guideY{width:100vw;left:0;height:1px}
      #draftInfo{font-size:11px;overflow-wrap:anywhere}
      @media print{:host{display:none!important}}
    </style>
    <i class="guide" id="guideX" hidden></i><i class="guide" id="guideY" hidden></i>
    <button id="open" title="编辑与排版 (E / I)">✎ 编辑与排版</button>
    <section hidden aria-label="编辑与排版">
      <header>
        <b>编辑与排版</b>
        <small id="statusTxt" role="status"></small>
        <div class="row">
          <button id="move" class="mini" title="上下移动面板" aria-label="上下移动面板">↕</button>
          <button id="done" class="mini">完成</button>
        </div>
      </header>
      <div id="gate" class="gate ok" hidden>✓ 排版合格</div>
      <p id="hint">双击文字原位编辑，单击在面板修改。Esc 取消，⌘ / Ctrl + 回车确认。</p>
      <textarea id="textField" hidden aria-label="修改选中文字" spellcheck="false"></textarea>
      <div class="row" id="dragBar">
        <label><input type="checkbox" id="dragMode"> 拖拽对齐</label>
        <small>按 Alt 暂停吸附</small>
        <button id="resetMoves" class="mini">复位本页</button>
      </div>
      <div id="blockBar" class="box" hidden>
        <div class="box-title"><span id="blockLabel">积木操作</span><small id="blockCount"></small></div>
        <div class="row wrap">
          <button id="blkAdd" class="mini" type="button">+ 复制新增</button>
          <button id="blkUp" class="mini" type="button">↑ 上移</button>
          <button id="blkDown" class="mini" type="button">↓ 下移</button>
          <button id="blkDel" class="mini danger" type="button">⌫ 删除</button>
        </div>
      </div>
      <div id="pinBox" class="box" hidden>
        <div class="box-title"><span>📍 截图热点打标（点击图片落点）</span><small id="pinCoords"></small></div>
        <div class="row wrap" id="pinList"></div>
      </div>
""" + PHOTO_UI + r"""
      <details id="chartWrap" hidden>
        <summary>📊 图表数据微调</summary>
        <div id="chartRows"></div>
      </details>
      <div id="layoutBox" class="box">
        <div class="box-title"><span id="layoutTitle">本页排版微调</span><button id="layoutReset" class="mini" type="button">重置本页</button></div>
        <div class="ctrl">
          <label for="zoomRange">内容缩放</label>
          <input id="zoomRange" type="range" min="0.80" max="1.25" step="0.02" value="1">
          <small id="zoomVal" style="width:36px;text-align:right">100%</small>
        </div>
        <div id="titleCtrl" class="ctrl">
          <label>标题字号</label>
          <div class="row">
            <button id="titleDown" class="mini" type="button" title="缩小标题 2px">A-</button>
            <small id="titleVal" style="min-width:40px;text-align:center">默认</small>
            <button id="titleUp" class="mini" type="button" title="放大标题 2px">A+</button>
          </div>
        </div>
        <div class="ctrl">
          <label>版式开关</label>
          <div class="row">
            <button id="compactBtn" class="mini" type="button" aria-pressed="false">紧凑留白</button>
            <button id="toneBtn" class="mini" type="button">深浅底色</button>
          </div>
        </div>
        <div id="splitRow" class="ctrl" hidden style="flex-direction:column;align-items:stretch;gap:5px">
          <div class="row">
            <label>双栏构图</label>
            <button id="swapBtn" class="mini" type="button" aria-pressed="false">⇄ 左右互换</button>
          </div>
          <div class="row wrap" id="ratioBar">
            <button class="mini" type="button" data-ratio="50:50">50:50</button>
            <button class="mini" type="button" data-ratio="58:42">58:42</button>
            <button class="mini" type="button" data-ratio="65:35">65:35</button>
            <button class="mini" type="button" data-ratio="42:58">42:58</button>
          </div>
        </div>
        <div id="colsRow" class="ctrl" hidden>
          <label>卡片列数</label>
          <div class="row" id="colsBar">
            <button class="mini" type="button" data-cols="2">2 列</button>
            <button class="mini" type="button" data-cols="3">3 列</button>
            <button class="mini" type="button" data-cols="4">4 列</button>
          </div>
        </div>
      </div>
      <details id="factsWrap" hidden>
        <summary id="factsSum">📑 证据账本（单点联动）</summary>
        <div id="factsRows"></div>
      </details>
      <details id="notesWrap" hidden>
        <summary>讲者备注（当页讲稿）</summary>
        <textarea id="noteField" aria-label="当页讲者备注" placeholder="补充本页口播提示（同步至演讲者视图）"></textarea>
      </details>
      <div class="row wrap" style="margin-top:8px">
        <label title="仅保存在当前浏览器，公用设备请关闭"><input type="checkbox" id="autosave"> 本机草稿</label>
        <small id="draftInfo" role="status"></small>
        <button id="recover" class="mini" hidden>下载草稿</button>
        <button id="discard" class="mini" hidden>清除</button>
      </div>
      <footer>
        <div class="row">
          <button id="undo" class="mini" type="button">撤销</button>
          <button id="redo" class="mini" type="button">重做</button>
        </div>
        <div class="row">
          <button id="exportJson" class="mini" type="button" hidden title="导出结构化 JSON 源稿">导出 JSON</button>
          <button id="save" type="button" title="Ctrl / ⌘ + S">另存 HTML</button>
        </div>
      </footer>
    </section>`;

  const $ = s => root.querySelector(s);
  const panel = $('section'), field = $('#textField'), open = $('#open');
  const noteField = $('#noteField'), notesWrap = $('#notesWrap');
  const past = [], future = [];
  let current = null, marked = null, activeBlock = null, activePinIdx = 0;
  let revision = 0, saved = 0, serial = 0, noteBefore = null, noteSlideIdx = 0;

  $('#dragBar').hidden = !deck;
""" + POSITION_EDITOR + DRAFT_EDITOR + r"""
  function activeSlide() {
    if (!deck) return null;
    return document.querySelector('.slide.active') || document.querySelector('.slide');
  }

  function dataSlideIndexOf(sl) {
    if (!sl || !initialPayload?.data?.slides) return -1;
    const slides = initialPayload.data.slides;
    const autoCover = Boolean(slides.length && slides[0].layout !== 'cover' && !initialPayload.data.omit_cover);
    const domIdx = parseInt(sl.dataset.index || '0', 10);
    if (autoCover && domIdx === 0) return -1;
    return domIdx - (autoCover ? 1 : 0);
  }

  const dirty = () => revision !== saved || (current && field.value !== current.before);

  function pushRecord(rec) {
    past.push({...rec, from: revision, to: ++serial});
    future.length = 0;
    revision = serial;
    queueDraft();
    status();
  }

  function status() {
    const isDirty = Boolean(dirty());
    host.classList.toggle('pending', isDirty);
    $('#statusTxt').textContent = isDirty ? '未保存' : saved ? '已导出' : '';
    open.textContent = isDirty ? '✎ 编辑与排版 · 未保存' : '✎ 编辑与排版';
    $('#undo').disabled = !past.length && !(current && field.value !== current.before);
    $('#redo').disabled = !future.length;
    $('#exportJson').hidden = !hasSourceData;
    if (!panel.hidden) {
      syncLayoutControls();
      syncPinControls();
      syncChartControls();
      syncFactsControls();
      syncPhotoControls();
      auditActive();
    }
  }

""" + PHOTO_EDITOR + BLOCKS_EDITOR + r"""
""" + CHARTS_EDITOR + r"""
""" + LEDGER_EDITOR + r"""
  // --- Traceable Evidence Ledger (Facts) Inspector & Editor ---
  function pendingFactKeys() {
    if (!factsDraft) return [];
    return Object.entries(factsDraft)
      .filter(([, v]) => {
        if (!v || typeof v !== 'object') return v === null || v === '' || /待补|待核|TBD/i.test(String(v));
        if (v.needs_review || v.status === 'pending') return true;
        return !v.formula && (v.value === null || v.value === '' || /待补|待核|TBD/i.test(String(v.value ?? '')));
      })
      .map(([k]) => k);
  }

  function syncFactsControls() {
    const wrap = $('#factsWrap');
    const box = $('#factsRows');
    if (!factsDraft || !Object.keys(factsDraft).length) {
      wrap.hidden = true;
      return;
    }
    wrap.hidden = false;
    const total = Object.keys(factsDraft).length;
    const pend = pendingFactKeys().length;
    $('#factsSum').textContent = `📑 证据账本（${total} 项${pend ? ' · ' + pend + ' 待核实' : ''}）`;
    if (box.contains(root.activeElement)) return;
    box.innerHTML = '';
    const metaById = Object.fromEntries(ledgerMeta.map(m => [m.id, m]));
    const statusMap = {measured: '实测', estimated: '测算', target: '目标', derived: '推导', pending: '待核实'};

    for (const [fid, rawSpec] of Object.entries(factsDraft)) {
      const spec = (rawSpec && typeof rawSpec === 'object') ? rawSpec : {value: rawSpec};
      const meta = metaById[fid] || {};
      const st = spec.status || meta.status || (spec.formula ? 'derived' : 'estimated');
      const card = document.createElement('div');
      card.className = 'fact-card';

      const head = document.createElement('div');
      head.className = 'row';
      const titleSpan = document.createElement('span');
      titleSpan.style.fontWeight = '600';
      titleSpan.style.fontSize = '11.5px';
      titleSpan.textContent = (spec.label || fid) + (spec.unit ? ` (${spec.unit})` : '');
      titleSpan.title = `键名: ${fid}` + (spec.quote ? `\n摘录: ${spec.quote}` : '');
      const badge = document.createElement('span');
      badge.className = 'tag ' + st;
      badge.textContent = spec.needs_review ? '待复核' : statusMap[st] || st;
      head.append(titleSpan, badge);
      card.appendChild(head);

      const row = document.createElement('div');
      row.className = 'grid-row';
      const valIn = document.createElement('input');
      valIn.className = 'in';
      valIn.style.width = '92px';
      if (spec.formula) {
        valIn.value = meta.display || ('=' + spec.formula);
        valIn.disabled = true;
        valIn.title = '公式推导: ' + spec.formula;
      } else {
        valIn.value = String(spec.value ?? '');
        valIn.placeholder = '数值或待补充';
      }
      const srcIn = document.createElement('input');
      srcIn.className = 'in';
      srcIn.style.flex = '1';
      srcIn.value = String(spec.source || '');
      srcIn.placeholder = '出处 / 文件行号';

      const commitFact = () => {
        const before = JSON.stringify(factsDraft[fid]);
        const nextObj = (factsDraft[fid] && typeof factsDraft[fid] === 'object') ? {...factsDraft[fid]} : {value: factsDraft[fid]};
        if (!nextObj.formula) {
          const rawTxt = valIn.value.trim();
          const asNum = Number(rawTxt);
          nextObj.value = (rawTxt !== '' && Number.isFinite(asNum) && /^-?\d+(\.\d+)?$/.test(rawTxt)) ? asNum : rawTxt;
        }
        nextObj.source = srcIn.value.trim();
        if (nextObj.value !== spec.value && (spec.source || spec.quote)) nextObj.needs_review = true;
        const after = JSON.stringify(nextObj);
        if (before === after) return;
        const run = fwd => refreshLedger({...factsDraft, [fid]: JSON.parse(fwd ? after : before)});
        try { run(true); }
        catch (err) {
          valIn.value = spec.formula ? meta.display : String(spec.value ?? '');
          srcIn.value = spec.source || '';
          const gate = $('#gate');
          gate.hidden = false;
          gate.className = 'gate err';
          gate.textContent = '未应用修改 · ' + err.message;
          return;
        }
        if (box.contains(root.activeElement)) root.activeElement.blur();
        pushRecord({run});
      };
      valIn.onchange = commitFact;
      srcIn.onchange = commitFact;
      row.append(valIn, srcIn);
      card.appendChild(row);
      box.appendChild(card);
    }
  }

  // --- Text Selection & Editing ---
  function identify(e) {
    const el = e.target;
    if (!(el instanceof Element) || !peers.has(el) ||
        (deck && !el.closest('.slide')) ||
        el.closest('.ph-attrib,.ph-missing,script,style,noscript,canvas,button,input,textarea,select,video,audio,.no-print,.pg,[contenteditable]')) return;
    if (el.closest('svg') && !el.matches('text,tspan')) return;
    const texts = Array.from(el.childNodes).filter(n => n.nodeType === 3 && n.data.trim());
    let node = texts[0];
    if (texts.length > 1) {
      const hit = document.caretPositionFromPoint?.(e.clientX, e.clientY)?.offsetNode ||
                  document.caretRangeFromPoint?.(e.clientX, e.clientY)?.startContainer;
      if (texts.includes(hit)) node = hit;
    }
    if (!node) return;
    const peerEl = peers.get(el);
    const copy = el.matches('.kpi-value') ? peerEl?.lastChild :
      peerEl?.childNodes[Array.from(el.childNodes).indexOf(node)];
    if (copy?.nodeType !== 3 || (copy.data !== node.data && !el.matches('.kpi-value'))) return;
    return {el, node, copy, before: copy.data, wasEdited: Boolean(el.dataset.hsEdited)};
  }

  function mark(el) {
    marked?.removeAttribute('data-hs-picked');
    marked = el;
    marked?.setAttribute('data-hs-picked', '');
  }

  function applyText(change, value) {
    const {el, copy} = change;
    const peerEl = peers.get(el);
    const old = copy.data.trim();
    if (el.matches('.kpi-value')) {
      el.dataset.raw = value;
      el.textContent = value;
      if (copy.parentElement.hasAttribute('data-raw')) copy.parentElement.dataset.raw = value;
    } else {
      change.node.data = value;
    }
    copy.data = value;
    el.dataset.hsEdited = '1';
    if (!el.closest('svg')) {
      const hasNl = value.includes('\n');
      el.toggleAttribute('data-hs-preline', hasNl);
      peerEl?.toggleAttribute('data-hs-preline', hasNl);
    }
    const slide = el.closest('.slide');
    if (slide) {
      const card = document.querySelectorAll('.jump-card')[slide.dataset.index];
      const label = card?.querySelector('.jump-title');
      if (label && (change.linked || (label.textContent.trim() === old && el.closest('h1,h2,.slide-title,.cover-title,.sec-div-title,.dh-claim,.dh-kicker,.biz-title')))) {
        change.linked = true;
        label.textContent = peers.get(label).textContent = value.replace(/\s+/g, ' ').trim();
      }
    }
  }

  function inlineEdit(next) {
    const b=next.el.getBoundingClientRect(), css=getComputedStyle(next.el);
    const scale=b.width/(next.el.offsetWidth || b.width);
    const size=Math.max(14,Math.min(72,parseFloat(css.fontSize)*scale || 16));
    const width=Math.min(innerWidth-16,Math.max(140,b.width+12));
    const height=Math.min(innerHeight-16,Math.max(42,b.height+12,size*1.5));
    field.classList.add('inline');
    Object.assign(field.style,{left:Math.max(8,Math.min(innerWidth-width-8,b.left-5))+'px',
      top:Math.max(8,Math.min(innerHeight-height-8,b.top-5))+'px',width:width+'px',height:height+'px',
      fontFamily:css.fontFamily,fontSize:size+'px',fontWeight:css.fontWeight,textAlign:css.textAlign,lineHeight:'1.2'});
    field.focus({preventScroll:true});field.select();
  }
  field.addEventListener('blur',()=>{if (field.classList.contains('inline')) finish();});
  function finish(cancel = false) {
    if (!current) return;
    const ch = current;
    const value = cancel ? ch.before : field.value;
    applyText(ch, value);
    if ((cancel || value === ch.before) && !ch.wasEdited) delete ch.el.dataset.hsEdited;
    if (ch.before !== value) {
      const beforeVal = ch.before;
      pushRecord({run: fwd => {
        applyText(ch, fwd ? value : beforeVal);
        if (!fwd && !ch.wasEdited) delete ch.el.dataset.hsEdited;
      }});
    }
    current = null;
    field.classList.remove('inline');
    field.removeAttribute('style');
    if (cancel) queueDraft();
    field.hidden = true;
    $('#hint').hidden = false;
    mark(null);
    status();
  }

""" + LAYOUT_EDITOR + r"""
  // --- Speaker Notes Live Editing ---
  noteField.addEventListener('focus', () => {
    const bridge = window.__hsDeck;
    if (!bridge) return;
    noteSlideIdx = bridge.cur();
    noteBefore = bridge.getNote(noteSlideIdx);
  });
  noteField.addEventListener('input', () => {
    window.__hsDeck?.setNote(noteSlideIdx, noteField.value);
  });
  noteField.addEventListener('blur', () => {
    const bridge = window.__hsDeck;
    if (!bridge || noteBefore === null) return;
    const afterVal = noteField.value, beforeVal = noteBefore, idx = noteSlideIdx;
    noteBefore = null;
    if (afterVal !== beforeVal) {
      pushRecord({run: fwd => {
        const v = fwd ? afterVal : beforeVal;
        bridge.setNote(idx, v);
        if (bridge.cur() === idx) noteField.value = v;
      }});
    }
  });

""" + GATE_EDITOR + r"""
""" + SYNC_EDITOR + r"""
  function toggle(on, openFacts = false) {
    finish();
    panel.hidden = !on;
    open.hidden = on;
    host.classList.remove('low');
    document.body.toggleAttribute('data-hs-editing', on);
    document.body.toggleAttribute('data-hs-drag', on && $('#dragMode').checked);
    if (!on) {
      document.querySelectorAll('[data-hs-overflow],[data-hs-block]').forEach(n => {
        n.removeAttribute('data-hs-overflow');
        n.removeAttribute('data-hs-block');
      });
      activeBlock = null;
      $('#blockBar').hidden = true;
    }
    status();
    if (on && openFacts && !$('#factsWrap').hidden) {
      $('#factsWrap').open = true;
    }
  }

  $('#move').onclick = () => host.classList.toggle('low');
  open.onclick = () => toggle(true);
  $('#done').onclick = () => toggle(false);
  field.oninput = () => { applyText(current, field.value); queueDraft(); status(); };

  function historyStep(back) {
    finish();
    const rec = (back ? past : future).pop();
    if (!rec) return;
    rec.run(!back);
    revision = back ? rec.from : rec.to;
    queueDraft();
    (back ? future : past).push(rec);
    updateBlockToolbar(marked);
    syncChartControls(true);
    status();
  }
  $('#undo').onclick = () => historyStep(true);
  $('#redo').onclick = () => historyStep(false);

  function downloadBlob(blob, ext) {
    const link = document.createElement('a');
    // Bracket notation prevents the asset scanner from matching JS calls as CSS.
    link.href = URL['createObjectURL'](blob);
    link.download = (document.title || 'Showcase').replace(/[\\/:*?"<>|]/g, '-').slice(0, 100) + '-已编辑' + ext;
    link.click();
    setTimeout(() => URL['revokeObjectURL'](link.href), 60000);
  }

  function snapshotHtml() {
    const old=srcTagInit?.textContent;
    try {
      flushSourceBeforeSave();
      return '<!DOCTYPE html>\n'+source.outerHTML;
    } finally {
      if (srcTagInit) srcTagInit.textContent=old;
    }
  }
  function save() {
    if ($('#factsRows').contains(root.activeElement)) root.activeElement.blur();
    finish();
    const blob = new Blob([snapshotHtml()], {type: 'text/html;charset=utf-8'});
    downloadBlob(blob, '.html');
    saved = revision;
    clearTimeout(draftTimer);
    if (owned) clearDraft();
    status();
  }
  $('#save').onclick = save;

  $('#exportJson').onclick = () => {
    finish();
    const payload = buildSyncedPayload(true);
    if (!payload) return;
    const blob = new Blob([JSON.stringify(payload.data, null, 2) + '\n'], {type: 'application/json;charset=utf-8'});
    downloadBlob(blob, '.json');
  };

  window.addEventListener('hs-slide-change', () => {
    if (!panel.hidden) {
      finish();
      updateBlockToolbar(null);
      syncChartControls(true);
      status();
    }
  });

  window.addEventListener('beforeunload', e => {
    if (dirty()) { e.preventDefault(); e.returnValue = ''; }
  });

  window.addEventListener('dblclick', e=>{
    if (e.target===host || drag || document.body.matches('.inking,.jump-open,.blackout-on') ||
        e.target.closest?.('a,button,.walk-photo,[contenteditable]')) return;
    const next=identify(e);
    if (!next) return;
    e.preventDefault();e.stopImmediatePropagation();
    if (panel.hidden) toggle(true);
    if (current?.el!==next.el) {
      finish(); current=next; mark(next.el); updateBlockToolbar(next.el);
      field.value=next.before; field.hidden=false; $('#hint').hidden=true;
    }
    inlineEdit(current);
  },true);

  window.addEventListener('click', e => {
    if (suppressClick && e.target !== host) {e.preventDefault();e.stopImmediatePropagation();return;}
    if (panel.hidden || e.target === host) return;
    if (e.target.closest?.('.ph-gallery figure') && !e.target.closest('figcaption')) {
      selectPhoto(e.target.closest('.ph-gallery figure'));
      e.stopImmediatePropagation(); return;
    }
    // Hotspot pin selection or click-to-place on product screenshot (.walk-photo)
    if (e.target instanceof Element) {
      const clickedPin = e.target.closest('.walk-pin');
      if (clickedPin && clickedPin.parentElement?.classList.contains('walk-photo')) {
        const pins = Array.from(clickedPin.parentElement.querySelectorAll('.walk-pin'));
        activePinIdx = Math.max(0, pins.indexOf(clickedPin));
        setTimeout(syncPinControls, 0);
        return;
      }
      const photo = e.target.closest('.walk-photo');
      if (photo && photo.querySelector('.walk-pin')) {
        e.preventDefault();
        e.stopImmediatePropagation();
        placeActivePinAt(photo, e.clientX, e.clientY);
        return;
      }
    }
    const next = identify(e);
    if (!next) {
      const blk = findRepeatableBlock(e.target);
      finish();
      updateBlockToolbar(blk ? blk.item : null);
      return;
    }
    e.preventDefault();
    e.stopImmediatePropagation();
    finish();
    current = next;
    mark(next.el);
    updateBlockToolbar(next.el);
    field.value = next.before;
    field.hidden = false;
    $('#hint').hidden = true;
    host.classList.toggle('low', next.el.getBoundingClientRect().top < 245);
    field.focus({preventScroll: true});
    field.select();
    status();
  }, true);

  window.addEventListener('keydown', e => {
    const key = e.key.toLowerCase(), mod = e.ctrlKey || e.metaKey;
    if (drag && key==='escape') {
      endDrag(true); e.preventDefault(); e.stopImmediatePropagation();return;
    }
    if (e.isComposing || e.keyCode === 229) {
      if (e.target === host) e.stopImmediatePropagation();
      return;
    }
    if (e.target !== host && e.target.closest?.('input,textarea,select,[contenteditable]')) return;
    if (mod && key === 's' && (!panel.hidden || dirty())) save();
    else if (root.activeElement && root.activeElement.matches?.('input,textarea') && root.activeElement !== field) {
      if (key === 'escape') root.activeElement.blur();
      else e.stopImmediatePropagation();
      return;
    } else if (!panel.hidden && key === 'escape') current ? finish(true) : toggle(false);
    else if (root.activeElement === field) {
      if (mod && key === 'enter') finish();
      else { e.stopImmediatePropagation(); return; }
    } else if (!mod && !e.altKey && key === 'e') toggle(panel.hidden);
    else if (!mod && !e.altKey && key === 'i' && factsDraft) toggle(true, true);
    else if (!panel.hidden && mod && key === 'z') historyStep(!e.shiftKey);
    else return;
    e.preventDefault();
    e.stopImmediatePropagation();
  }, true);

  document.addEventListener('DOMContentLoaded', () => {
    // Only the renderer's trailing scripts belong here, never their generated DOM.
    const body = source.querySelector('body');
    for (let n = script.nextElementSibling; n; n = n.nextElementSibling)
      if (n.tagName === 'SCRIPT') body.append(inert.importNode(n, true));
    const style = document.createElement('style');
    style.textContent = `
      @media screen {
        [data-hs-editing] :is(h1,h2,h3,p,li,td,th,span,strong,b,svg text):hover { cursor:text; outline:1px dashed #4385ef }
        [data-hs-drag] :is(${movable.join(',')}){cursor:move!important;touch-action:none;user-select:none}
        [data-hs-editing] .walk-photo { cursor:crosshair }
        [data-hs-block] { outline:1px dashed #93c5fd; outline-offset:4px }
        [data-hs-picked] { outline:2px solid #2563eb!important; outline-offset:3px }
        [data-hs-editing] .slide[data-hs-overflow] { box-shadow:inset 0 0 0 3px #dc2626!important }
        body.doc-compact .section { margin-bottom:16px!important }
        body.doc-compact .card, body.doc-compact .kpi-card { padding:12px 14px!important }
      }
      @media print { #hs-editor { display:none!important } }`;
    if (deck) {
      style.textContent += `
        body.reading #hs-editor:not(.low){top:60px}
        body:is(.blackout-on,.jump-open,.help-open,.inking) #hs-editor{display:none!important}
        @media (hover:hover) {
          body:not(.ui-awake,.reading,[data-hs-editing]) #hs-editor:not(:focus-within,:hover,.pending){
            opacity:0;pointer-events:none;transition:opacity .3s 2s}
        }`;
    }
    document.head.append(style);
    document.body.append(host);
    initDraft();
  });
})();
</script>"""
