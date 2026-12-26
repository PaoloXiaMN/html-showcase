"""Offline visual layout studio, block editor, chart & hotspot tuner, facts ledger, and HTML/JSON exporter.
Install after content, before stage/motion initialization.
"""

from .ledger_editor import LEDGER_EDITOR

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
      @media print{:host{display:none!important}}
    </style>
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
      <p id="hint">点选文字、卡片或图表标签直接改（回车可断行）；下方可改图表数字、打截图热点与微调版式。</p>
      <textarea id="textField" hidden aria-label="修改选中文字" spellcheck="false"></textarea>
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
      auditActive();
    }
  }

  // --- Repeatable Block Detection & Operations ---
  function findRepeatableBlock(el) {
    if (!el || !(el instanceof Element)) return null;
    const specs = [
      ['.deck-pills > .deck-pill', '标签胶囊', 8],
      ['.dh-support > .dh-sup-item', '辅助指标', 5],
      ['.sec-chapters > .sec-chap-item', '篇章导航', 6],
      ['.biz-steps > div', '流程步骤', 5],
      ['.biz-list > .biz-entry', '决策条目', 5],
      ['.biz-stack > .biz-layer', '架构分层', 5],
      ['.biz-screen > .biz-row', '界面要点', 5],
      ['.biz-bars > div', '对比数据条', 5],
      ['[data-card-grid] > .card', '内容卡片', 8],
      ['.grid > .kpi-card', 'KPI 指标卡', 6],
      ['.grid > .card', '卡片模块', 8],
      ['tbody > tr', '表格数据行', 20],
      ['ul.bullet-list > li', '列表要点', 12],
      ['ul > li, ol > li', '列表项', 12],
    ];
    for (const [sel, label, max] of specs) {
      const item = el.closest(sel);
      if (item && item.parentElement && peers.has(item) && peers.has(item.parentElement)) {
        return {item, parent: item.parentElement, label, max};
      }
    }
    const sideCard = el.closest('.card');
    if (sideCard && sideCard.parentElement && peers.has(sideCard) && peers.has(sideCard.parentElement)) {
      const pStyle = sideCard.parentElement.getAttribute('style') || '';
      if (pStyle.includes('flex-direction:column') && sideCard.parentElement.querySelectorAll(':scope > .card').length >= 1) {
        return {item: sideCard, parent: sideCard.parentElement, label: '侧栏卡片', max: 6};
      }
    }
    return null;
  }

  function updateBlockToolbar(el) {
    activeBlock = findRepeatableBlock(el);
    const bar = $('#blockBar');
    document.querySelectorAll('[data-hs-block]').forEach(n => n.removeAttribute('data-hs-block'));
    if (!activeBlock) {
      bar.hidden = true;
      return;
    }
    const {item, parent, label, max} = activeBlock;
    item.setAttribute('data-hs-block', '');
    const siblings = Array.from(parent.children);
    const idx = siblings.indexOf(item);
    bar.hidden = false;
    $('#blockLabel').textContent = '积木 · ' + label;
    $('#blockCount').textContent = (idx + 1) + ' / ' + siblings.length;
    $('#blkAdd').disabled = siblings.length >= max;
    $('#blkDel').disabled = siblings.length <= 1;
    $('#blkUp').disabled = idx <= 0;
    $('#blkDown').disabled = idx < 0 || idx >= siblings.length - 1;
  }

  function syncGridCountClass(parent, peerParent) {
    if (!parent.classList.contains('grid') || parent.dataset.hsCols) return;
    const n = parent.children.length;
    if (parent.querySelector(':scope > .kpi-card')) {
      const cols = Math.min(Math.max(n, 1), 4);
      [parent, peerParent].forEach(p => {
        if (!p) return;
        p.classList.remove('grid-1', 'grid-2', 'grid-3', 'grid-4');
        p.classList.add('grid-' + cols);
      });
    }
  }

  $('#blkAdd').onclick = () => {
    if (!activeBlock) return;
    finish();
    const {item, parent} = activeBlock;
    const peerItem = peers.get(item), peerParent = peers.get(parent);
    if (!peerItem || !peerParent) return;
    const clone = item.cloneNode(true);
    TRANSIENT_ATTRS.forEach(a => clone.removeAttribute(a));
    clone.querySelectorAll('*').forEach(n => TRANSIENT_ATTRS.forEach(a => n.removeAttribute(a)));
    clone.classList.remove('step-hidden');
    const peerClone = peerItem.cloneNode(true);
    bindTree(clone, peerClone);
    const run = forward => {
      if (forward) {
        item.after(clone);
        peerItem.after(peerClone);
        parent.dataset.hsStructEdited = '1';
      } else {
        clone.remove();
        peerClone.remove();
      }
      syncGridCountClass(parent, peerParent);
    };
    run(true);
    pushRecord({run});
    mark(clone);
    updateBlockToolbar(clone);
    status();
  };

  $('#blkDel').onclick = () => {
    if (!activeBlock) return;
    const {item, parent} = activeBlock;
    if (parent.children.length <= 1) return;
    finish();
    const peerItem = peers.get(item), peerParent = peers.get(parent);
    const nextLive = item.nextElementSibling, nextPeer = peerItem.nextElementSibling;
    const fallback = item.previousElementSibling || nextLive;
    const run = forward => {
      if (forward) {
        item.remove();
        peerItem.remove();
        parent.dataset.hsStructEdited = '1';
      } else {
        parent.insertBefore(item, nextLive);
        peerParent.insertBefore(peerItem, nextPeer);
      }
      syncGridCountClass(parent, peerParent);
    };
    run(true);
    pushRecord({run});
    mark(fallback);
    updateBlockToolbar(fallback);
    status();
  };

  function moveBlock(dir) {
    if (!activeBlock) return;
    const {item, parent} = activeBlock;
    const peerItem = peers.get(item), peerParent = peers.get(parent);
    const sib = dir < 0 ? item.previousElementSibling : item.nextElementSibling;
    const peerSib = dir < 0 ? peerItem.previousElementSibling : peerItem.nextElementSibling;
    if (!sib || !peerSib) return;
    finish();
    const run = forward => {
      parent.dataset.hsStructEdited = '1';
      const goUp = forward ? dir < 0 : dir > 0;
      if (goUp) {
        const prev = item.previousElementSibling, pPrev = peerItem.previousElementSibling;
        if (prev && pPrev) { parent.insertBefore(item, prev); peerParent.insertBefore(peerItem, pPrev); }
      } else {
        const nxt = item.nextElementSibling, pNxt = peerItem.nextElementSibling;
        if (nxt && pNxt) { nxt.after(item); pNxt.after(peerItem); }
      }
    };
    run(true);
    pushRecord({run});
    mark(item);
    updateBlockToolbar(item);
    status();
  }
  $('#blkUp').onclick = () => moveBlock(-1);
  $('#blkDown').onclick = () => moveBlock(1);

  // --- Product Screenshot Hotspot Pin Placer ---
  function syncPinControls() {
    const pinBox = $('#pinBox');
    const sl = activeSlide();
    const photo = sl?.querySelector('.walk-photo');
    const pins = photo ? Array.from(photo.querySelectorAll('.walk-pin')) : [];
    if (!pins.length) {
      pinBox.hidden = true;
      return;
    }
    pinBox.hidden = false;
    const pressedIdx = pins.findIndex(p => p.getAttribute('aria-pressed') === 'true');
    if (pressedIdx >= 0) activePinIdx = pressedIdx;
    if (activePinIdx >= pins.length) activePinIdx = 0;
    const curPin = pins[activePinIdx];
    const px = curPin.style.getPropertyValue('--x').trim() || '0%';
    const py = curPin.style.getPropertyValue('--y').trim() || '0%';
    $('#pinCoords').textContent = `#${activePinIdx + 1}: ${px}, ${py}`;
    const list = $('#pinList');
    list.innerHTML = '';
    pins.forEach((p, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'mini' + (idx === activePinIdx ? ' active' : '');
      btn.textContent = `热点 ${idx + 1}`;
      btn.title = p.getAttribute('aria-label') || '';
      btn.onclick = () => {
        activePinIdx = idx;
        p.click();
        syncPinControls();
      };
      list.appendChild(btn);
    });
  }

  function placeActivePinAt(photo, clientX, clientY) {
    const pins = Array.from(photo.querySelectorAll('.walk-pin'));
    const pin = pins[activePinIdx];
    if (!pin) return;
    const rect = photo.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = Math.round(Math.max(0, Math.min(100, ((clientX - rect.left) / rect.width) * 100)) * 10) / 10;
    const y = Math.round(Math.max(0, Math.min(100, ((clientY - rect.top) / rect.height) * 100)) * 10) / 10;
    mutateLayout([pin], () => {
      [pin, peers.get(pin)].forEach(el => {
        if (!el) return;
        el.style.setProperty('--x', x + '%');
        el.style.setProperty('--y', y + '%');
      });
      photo.style.setProperty('--origin', x + '% ' + y + '%');
    });
  }

  // --- Chart Data Mini-Table Editor & Live Redraw ---
  function getSlideChartState(sl) {
    if (!sl) return null;
    const sIdx = dataSlideIndexOf(sl);
    // 1. Business comparison / insight horizontal bars (.biz-bars)
    const bizBars = sl.querySelector('.biz-bars');
    if (bizBars) {
      const sObj = sIdx >= 0 ? initialPayload?.data?.slides?.[sIdx] : null;
      const unit = sObj?.unit || '';
      const rows = Array.from(bizBars.children).map(row => {
        const bar = row.querySelector('.biz-bar');
        const bEl = bar?.querySelector('b');
        const clone = bar ? bar.cloneNode(true) : null;
        clone?.querySelector('b')?.remove();
        const num = parseFloat((bEl?.textContent || '0').replace(/,/g, '').replace(/[^0-9.-]/g, '')) || 0;
        return {label: clone ? clone.textContent.trim() : '', value: num, row};
      });
      return {kind: 'biz-bars', rows, unit, sObj, sl};
    }
    // 2. Structured SVG/HTML charts from sObj.chart / sObj.diagram
    if (sIdx < 0 || !initialPayload?.data?.slides?.[sIdx]) return null;
    const sObj = initialPayload.data.slides[sIdx];
    const specKey = sObj.chart ? 'chart' : (sObj.diagram ? 'diagram' : null);
    if (!specKey) return null;
    if (!chartDrafts.has(sIdx)) {
      chartDrafts.set(sIdx, JSON.parse(JSON.stringify(sObj[specKey])));
    }
    const spec = chartDrafts.get(sIdx);
    const listKey = Array.isArray(spec.items) ? 'items' : (Array.isArray(spec.stages) ? 'stages' : null);
    if (listKey && spec[listKey].length && spec[listKey].every(it => typeof it === 'object' && ('value' in it))) {
      return {kind: 'spec-items', sIdx, specKey, spec, listKey, sl};
    }
    if (Array.isArray(spec.points) && spec.points.length) {
      return {kind: 'spec-points', sIdx, specKey, spec, sl};
    }
    return null;
  }

  function redrawBizBars(state) {
    const {rows, unit, sObj, sl} = state;
    const vals = rows.map(r => Math.max(0, Number(r.value) || 0));
    const top = Math.max(...vals, 0) || 1;
    rows.forEach((r, i) => {
      const v = vals[i];
      const fmt = Number.isInteger(v) ? v.toLocaleString('en-US') : String(v);
      [r.row, peers.get(r.row)].forEach(domRow => {
        if (!domRow) return;
        const bar = domRow.querySelector('.biz-bar');
        const trackFill = domRow.querySelector('.biz-track > div');
        if (bar) {
          const label = Array.from(bar.childNodes).find(n=>n.nodeType===3);
          if (label) label.data = r.label;
          bar.querySelector('b').textContent = fmt + unit;
        }
        if (trackFill) trackFill.style.width = (100 * v / top).toFixed(4) + '%';
      });
    });
    if (sObj?.calculate === 'change' && vals.length === 2 && vals[0] > 0) {
      const pct = ((vals[1] - vals[0]) / vals[0]) * 100;
      const txt = ledgerNumber(pct,'+.1f') + '%';
      const numEl = sl.querySelector('.biz-num');
      [numEl, peers.get(numEl)].forEach(n => { if (n) n.textContent = txt; });
    }
  }

  function fmtChartNum(v) {
    if (Math.abs(v) >= 10000) return fixedEven(v/10000,1) + '万';
    return ledgerNumber(v, Number.isInteger(v) ? ',' : ',.1f');
  }

  function redrawSvgBarIfApplicable(sl, spec, items) {
    const svg = sl.querySelector('.slide-body svg');
    if (!svg) return;
    const vb = (svg.getAttribute('viewBox') || '').split(/\s+/).map(Number);
    const unit = spec.unit || '';
    const vals = items.map(i => Number(i.value) || 0);
    const maxVal = Math.max(...vals, Number(spec.target) || 0, 0) || 1;
    const peak = Math.max(...vals);
    function paintBar(rects, item, v) {
      const main = rects?.[0];
      if (!main) return;
      const largest = v === peak && vals.indexOf(v) === vals.lastIndexOf(v);
      const tone = String(item.tone || '').toLowerCase();
      const color = ['danger','risk'].includes(tone) ? 'var(--danger)' :
        ['warn','warning'].includes(tone) ? 'var(--warn)' :
        item.highlight || (spec.highlight_max!==false && largest) ? 'var(--accent)' : 'var(--secondary)';
      if (!item.color) main.setAttribute('fill', color);
      main.setAttribute('fill-opacity', item.highlight || largest || tone ? '1' : vb[2]===860 ? '0.72' : '0.78');
    }
    const total = vals.reduce((s, v) => s + Math.max(0, v), 0) || 1;

    // Horizontal bar chart signature: viewBox width 860 & .anim-bar-x rects
    const hBars = Array.from(svg.querySelectorAll('rect.anim-bar-x'));
    if (vb[2] === 860 && hBars.length >= items.length) {
      const trackRects = Array.from(svg.querySelectorAll('rect[fill="var(--surface-alt)"]'));
      const barArea = trackRects[0] ? parseFloat(trackRects[0].getAttribute('width') || '500') : 500;
      const labelX = trackRects[0] ? parseFloat(trackRects[0].getAttribute('x') || '160') : 160;
      const showShare = items.length >= 3 && unit.trim() !== '%' && !spec.hide_share;
      [svg, peers.get(svg)].forEach(targetSvg => {
        if (!targetSvg) return;
        const texts = Array.from(targetSvg.querySelectorAll('text'));
        const anims = Array.from(targetSvg.querySelectorAll('rect.anim-bar-x'));
        // Group anim rects per row by y attribute
        const target = targetSvg.querySelector('line[stroke="var(--warn)"]');
        if (target && spec.target != null) {
          const x = (labelX + barArea*Number(spec.target)/maxVal).toFixed(1);
          target.setAttribute('x1',x); target.setAttribute('x2',x);
        }
        const byY = new Map();
        anims.forEach(r => {
          const yk = r.getAttribute('y');
          if (!byY.has(yk)) byY.set(yk, []);
          byY.get(yk).push(r);
        });
        const rowRects = Array.from(byY.values());
        items.forEach((it, idx) => {
          const v = vals[idx];
          paintBar(rowRects[idx],it,v);
          const bw = Math.max(3, (Math.max(v, 0) / maxVal) * barArea);
          (rowRects[idx] || []).forEach(r => r.setAttribute('width', bw.toFixed(1)));
          const lblNode = texts[idx * 2];
          const valNode = texts[idx * 2 + 1];
          if (lblNode) lblNode.textContent = it.label || '';
          if (valNode) {
            const share = (showShare && !it.hide_share) ? ` (${fixedEven(v / total * 100,0)}%)` : '';
            valNode.textContent = (it.display || fmtChartNum(v) + unit) + share;
            valNode.setAttribute('x', (labelX + barArea + 10).toFixed(1));
          }
        });
      });
      return;
    }

    // Vertical bar chart signature: viewBox 640x232 & .anim-bar-y rects
    const vBars = Array.from(svg.querySelectorAll('rect.anim-bar-y'));
    if (vb[2] === 640 && vBars.length >= items.length) {
      const padT = 28, chartH = 232 - 28 - 38;
      [svg, peers.get(svg)].forEach(targetSvg => {
        if (!targetSvg) return;
        const texts = Array.from(targetSvg.querySelectorAll('text'));
        const anims = Array.from(targetSvg.querySelectorAll('rect.anim-bar-y'));
        const target = targetSvg.querySelector('line[stroke="var(--warn)"]');
        if (target && spec.target != null) {
          const y = padT + chartH*(1-Number(spec.target)/maxVal);
          target.setAttribute('y1',y); target.setAttribute('y2',y);
          const caption = texts[items.length*2];
          if (caption) {
            caption.setAttribute('y', y-5);
            caption.textContent = (spec.target_label || '目标')+' '+fmtChartNum(Number(spec.target))+unit;
          }
        }
        const byX = new Map();
        anims.forEach(r => {
          const xk = r.getAttribute('x');
          if (!byX.has(xk)) byX.set(xk, []);
          byX.get(xk).push(r);
        });
        const colRects = Array.from(byX.values());
        items.forEach((it, idx) => {
          const v = vals[idx];
          paintBar(colRects[idx],it,v);
          const bh = (Math.max(v, 0) / maxVal) * chartH;
          const y = padT + chartH - bh;
          (colRects[idx] || []).forEach(r => {
            r.setAttribute('y', y.toFixed(1));
            r.setAttribute('height', Math.max(2, bh).toFixed(1));
          });
          const valNode = texts[idx * 2];
          const lblNode = texts[idx * 2 + 1];
          if (valNode) {
            valNode.textContent = it.display || fmtChartNum(v) + unit;
            valNode.setAttribute('y', (y - 6).toFixed(1));
          }
          if (lblNode) lblNode.textContent = it.label || '';
        });
      });
    }
  }

  let lastChartSlideKey = '';
  function syncChartControls(forceRebuild = false) {
    const wrap = $('#chartWrap');
    const container = $('#chartRows');
    const sl = activeSlide();
    const state = getSlideChartState(sl);
    if (!state) {
      wrap.hidden = true;
      lastChartSlideKey = '';
      return;
    }
    wrap.hidden = false;
    const slideKey = (sl?.dataset.index || 'doc') + ':' + state.kind;
    if (!forceRebuild && slideKey === lastChartSlideKey && container.contains(root.activeElement)) return;
    lastChartSlideKey = slideKey;
    container.innerHTML = '';

    if (state.kind === 'biz-bars') {
      state.rows.forEach((r, idx) => {
        const div = document.createElement('div');
        div.className = 'grid-row';
        const lIn = document.createElement('input');
        lIn.className = 'in';
        lIn.style.flex = '1';
        lIn.value = r.label;
        const vIn = document.createElement('input');
        vIn.className = 'in in-num';
        vIn.type = 'number';
        vIn.step = 'any';
        vIn.min = '0';
        vIn.value = String(r.value);
        vIn.readOnly = isBound(state.sObj?.items?.[idx]?.value);
        lIn.readOnly = isBound(state.sObj?.items?.[idx]?.title);
        if (vIn.readOnly) vIn.title = '请在证据账本修改';
        const commit = () => {
          const prevL = r.label, prevV = r.value;
          const nextL = lIn.value.trim() || prevL;
          const nextV = Math.max(0, parseFloat(vIn.value) || 0);
          if (prevL === nextL && prevV === nextV) return;
          const run = fwd => {
            state.rows[idx].label = fwd ? nextL : prevL;
            state.rows[idx].value = fwd ? nextV : prevV;
            r.row.parentElement.dataset.hsStructEdited = '1';
            redrawBizBars(state);
          };
          run(true);
          pushRecord({run});
        };
        lIn.onchange = commit;
        vIn.onchange = commit;
        div.append(lIn, vIn);
        container.appendChild(div);
      });
    } else if (state.kind === 'spec-items') {
      const items = state.spec[state.listKey];
      items.forEach((it, idx) => {
        const div = document.createElement('div');
        div.className = 'grid-row';
        const lIn = document.createElement('input');
        lIn.className = 'in';
        lIn.style.flex = '1';
        lIn.value = String(it.label ?? it.title ?? '');
        const vIn = document.createElement('input');
        vIn.className = 'in in-num';
        vIn.type = 'number';
        vIn.step = 'any';
        const isRef = typeof it.value === 'string' && it.value.startsWith('@');
        vIn.value = isRef ? '' : String(it.value ?? 0);
        if (isRef) {
          vIn.placeholder = it.value;
          vIn.readOnly = true;
          vIn.title = '请在证据账本修改';
        }
        const commit = () => {
          const before = JSON.stringify(items[idx]);
          const nextLbl = lIn.value.trim();
          const parsed = parseFloat(vIn.value);
          const nextObj = {...items[idx]};
          if ('title' in nextObj && !('label' in nextObj)) nextObj.title = nextLbl;
          else nextObj.label = nextLbl;
          if (Number.isFinite(parsed)) {
            nextObj.value = parsed;
            delete nextObj.display;
          }
          const after = JSON.stringify(nextObj);
          if (before === after) return;
          const run = fwd => {
            items[idx] = JSON.parse(fwd ? after : before);
            const resolved = expandLedger(state.spec,new Map(ledgerMeta.map(e=>[e.id,e])));
            redrawSvgBarIfApplicable(sl, resolved, resolved[state.listKey]);
          };
          run(true);
          pushRecord({run});
        };
        lIn.onchange = commit;
        vIn.onchange = commit;
        div.append(lIn, vIn);
        container.appendChild(div);
      });
    } else if (state.kind === 'spec-points') {
      state.spec.points.forEach((pt, idx) => {
        const div = document.createElement('div');
        div.className = 'grid-row';
        const lIn = document.createElement('input');
        lIn.className = 'in';
        lIn.style.flex = '1';
        lIn.value = String(pt.label || '');
        const xIn = document.createElement('input');
        xIn.className = 'in in-num';
        xIn.style.width = '48px';
        xIn.type = 'number';
        xIn.min = '0'; xIn.max = '100';
        xIn.value = String(pt.x ?? 50);
        const yIn = document.createElement('input');
        yIn.className = 'in in-num';
        yIn.style.width = '48px';
        yIn.type = 'number';
        yIn.min = '0'; yIn.max = '100';
        yIn.value = String(pt.y ?? 50);
        const commit = () => {
          const before = JSON.stringify(state.spec.points[idx]);
          const nextObj = {
            ...state.spec.points[idx],
            label: lIn.value.trim() || state.spec.points[idx].label,
            x: Math.max(0, Math.min(100, parseFloat(xIn.value) || 0)),
            y: Math.max(0, Math.min(100, parseFloat(yIn.value) || 0)),
          };
          const after = JSON.stringify(nextObj);
          if (before === after) return;
          const run = fwd => { state.spec.points[idx] = JSON.parse(fwd ? after : before); };
          run(true);
          pushRecord({run});
        };
        lIn.onchange = commit; xIn.onchange = commit; yIn.onchange = commit;
        div.append(lIn, xIn, yIn);
        container.appendChild(div);
      });
    }
  }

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
        el.closest('script,style,noscript,canvas,button,input,textarea,select,video,audio,.no-print,.pg,[contenteditable]')) return;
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
    field.hidden = true;
    $('#hint').hidden = false;
    mark(null);
    status();
  }

  // --- Per-Page Layout Controls & Undoable Element Snapshot ---
  function snapEl(el) {
    if (!el) return null;
    const attrs = {};
    for (const a of el.attributes) {
      if (!TRANSIENT_ATTRS.has(a.name)) attrs[a.name] = a.value;
    }
    return {el, peer: peers.get(el), attrs};
  }

  function restoreSnap(snap) {
    if (!snap) return;
    for (const target of [snap.el, snap.peer]) {
      if (!target) continue;
      const keepActive = target === snap.el && target.classList.contains('active');
      for (const a of Array.from(target.attributes)) {
        if (TRANSIENT_ATTRS.has(a.name)) continue;
        if (!(a.name in snap.attrs)) target.removeAttribute(a.name);
      }
      for (const [k, v] of Object.entries(snap.attrs)) {
        target.setAttribute(k, v);
      }
      if (target === snap.peer) target.classList.remove('active');
      else if (keepActive) target.classList.add('active');
    }
  }

  function mutateLayout(targets, mutator) {
    finish();
    const list = targets.filter(Boolean);
    const before = list.map(snapEl);
    mutator();
    const after = list.map(snapEl);
    const changedAny = before.some((b, i) => JSON.stringify(b.attrs) !== JSON.stringify(after[i].attrs));
    if (changedAny) {
      pushRecord({run: fwd => (fwd ? after : before).forEach(restoreSnap)});
    }
    status();
  }

  function titleElOf(sl) {
    return sl ? sl.querySelector('.cover-title, .slide-title, .sec-div-title, .biz-title') : document.querySelector('h1');
  }

  function syncLayoutControls() {
    if (!deck) {
      $('#layoutTitle').textContent = '页面排版微调';
      $('#titleCtrl').hidden = true;
      $('#toneBtn').hidden = true;
      $('#splitRow').hidden = true;
      $('#colsRow').hidden = true;
      const z = parseFloat(document.body.dataset.hsDocZoom || '1');
      $('#zoomRange').value = String(z);
      $('#zoomVal').textContent = Math.round(z * 100) + '%';
      $('#compactBtn').setAttribute('aria-pressed', String(document.body.dataset.hsDocCompact === '1'));
      return;
    }
    const sl = activeSlide();
    if (!sl) return;
    const idx = parseInt(sl.dataset.index || '0', 10);
    $('#layoutTitle').textContent = '第 ' + (idx + 1) + ' 页排版微调';
    const rawZoom = parseFloat(sl.dataset.hsZoom || sl.style.getPropertyValue('--stage-zoom') || '1') || 1;
    $('#zoomRange').value = String(rawZoom);
    $('#zoomVal').textContent = Math.round(rawZoom * 100) + '%';

    const tEl = titleElOf(sl);
    $('#titleCtrl').hidden = !tEl;
    if (tEl) {
      const customPx = sl.dataset.hsTitlePx;
      const curPx = customPx ? parseInt(customPx, 10) : Math.round(parseFloat(getComputedStyle(tEl).fontSize) || 33);
      $('#titleVal').textContent = customPx ? (curPx + 'px') : ('默认 ' + curPx);
    }

    const isCompact = sl.classList.contains('slide-compact');
    $('#compactBtn').setAttribute('aria-pressed', String(isCompact));

    const splitGrid = sl.querySelector('[data-split-grid]');
    $('#splitRow').hidden = !splitGrid;
    if (splitGrid) {
      $('#swapBtn').setAttribute('aria-pressed', String(splitGrid.dataset.hsSwap === '1'));
      const curRatio = splitGrid.dataset.hsSplit || '';
      root.querySelectorAll('#ratioBar button').forEach(b => b.classList.toggle('active', b.dataset.ratio === curRatio));
    }

    const cardGrid = sl.querySelector('[data-card-grid]') || sl.querySelector('.slide-body > .grid');
    $('#colsRow').hidden = !cardGrid;
    if (cardGrid) {
      const m = (cardGrid.className.match(/grid-([234])/) || [])[1] || '';
      root.querySelectorAll('#colsBar button').forEach(b => b.classList.toggle('active', b.dataset.cols === m));
    }

    const bridge = window.__hsDeck;
    if (bridge && bridge.notesAllowed) {
      notesWrap.hidden = false;
      if (root.activeElement !== noteField) {
        noteSlideIdx = bridge.cur();
        noteField.value = bridge.getNote(noteSlideIdx);
      }
    } else {
      notesWrap.hidden = true;
    }
  }

  let zoomStartSnap = null;
  $('#zoomRange').addEventListener('pointerdown', () => {
    const target = deck ? activeSlide() : document.body;
    zoomStartSnap = snapEl(target);
  });
  $('#zoomRange').addEventListener('input', () => {
    const val = parseFloat($('#zoomRange').value);
    $('#zoomVal').textContent = Math.round(val * 100) + '%';
    if (!deck) {
      [document.body, peers.get(document.body)].forEach(b => {
        if (!b) return;
        b.dataset.hsDocZoom = String(val);
        b.style.zoom = String(val);
      });
      auditActive();
      return;
    }
    const sl = activeSlide(), peer = peers.get(sl);
    [sl, peer].forEach(el => {
      if (!el) return;
      el.dataset.hsZoom = String(val);
      el.style.setProperty('--stage-zoom', String(val));
    });
    auditActive();
  });
  $('#zoomRange').addEventListener('change', () => {
    const target = deck ? activeSlide() : document.body;
    const afterSnap = snapEl(target);
    if (zoomStartSnap && afterSnap && JSON.stringify(zoomStartSnap.attrs) !== JSON.stringify(afterSnap.attrs)) {
      const b = zoomStartSnap, a = afterSnap;
      pushRecord({run: fwd => restoreSnap(fwd ? a : b)});
    }
    zoomStartSnap = null;
  });

  function stepTitlePx(delta) {
    const sl = activeSlide();
    const tEl = titleElOf(sl);
    if (!sl || !tEl) return;
    const base = sl.dataset.hsTitlePx ? parseInt(sl.dataset.hsTitlePx, 10) : Math.round(parseFloat(getComputedStyle(tEl).fontSize) || 33);
    const next = Math.max(22, Math.min(76, base + delta));
    mutateLayout([sl], () => {
      [sl, peers.get(sl)].forEach(el => {
        if (!el) return;
        el.dataset.hsTitlePx = String(next);
        el.style.setProperty('--slide-title-px', next + 'px');
      });
    });
  }
  $('#titleDown').onclick = () => stepTitlePx(-2);
  $('#titleUp').onclick = () => stepTitlePx(2);

  $('#compactBtn').onclick = () => {
    if (!deck) {
      mutateLayout([document.body], () => {
        const on = document.body.dataset.hsDocCompact !== '1';
        [document.body, peers.get(document.body)].forEach(b => {
          if (!b) return;
          if (on) b.dataset.hsDocCompact = '1'; else delete b.dataset.hsDocCompact;
          b.classList.toggle('doc-compact', on);
        });
      });
      return;
    }
    const sl = activeSlide();
    if (!sl) return;
    mutateLayout([sl], () => {
      const on = !sl.classList.contains('slide-compact');
      [sl, peers.get(sl)].forEach(el => {
        if (!el) return;
        el.classList.toggle('slide-compact', on);
        el.dataset.hsCompact = on ? '1' : '0';
      });
    });
  };

  $('#toneBtn').onclick = () => {
    const sl = activeSlide();
    if (!sl) return;
    const foot = sl.querySelector('.slide-foot');
    mutateLayout([sl, foot], () => {
      const isHero = sl.classList.contains('data-hero');
      const isSec = sl.classList.contains('slide-section');
      const isBizDark = sl.classList.contains('biz-hero') || sl.classList.contains('biz-decision');
      let nextTone = 'dark';
      if (isHero) {
        const toLight = !sl.classList.contains('data-hero-light');
        nextTone = toLight ? 'light' : 'dark';
        [sl, peers.get(sl)].forEach(el => el?.classList.toggle('data-hero-light', toLight));
        [foot, peers.get(foot)].forEach(f => f?.classList.toggle('dark-foot', !toLight));
      } else if (isSec) {
        const toLight = !sl.classList.contains('slide-section-light');
        nextTone = toLight ? 'light' : 'dark';
        [sl, peers.get(sl)].forEach(el => el?.classList.toggle('slide-section-light', toLight));
        [foot, peers.get(foot)].forEach(f => f?.classList.toggle('dark-foot', !toLight));
      } else if (isBizDark) {
        const toLight = !sl.classList.contains('biz-light');
        nextTone = toLight ? 'light' : 'dark';
        [sl, peers.get(sl)].forEach(el => el?.classList.toggle('biz-light', toLight));
      } else {
        const toDark = !sl.classList.contains('slide-dark');
        nextTone = toDark ? 'dark' : 'light';
        [sl, peers.get(sl)].forEach(el => el?.classList.toggle('slide-dark', toDark));
        [foot, peers.get(foot)].forEach(f => f?.classList.toggle('dark-foot', toDark));
      }
      [sl, peers.get(sl)].forEach(el => { if (el) el.dataset.hsTone = nextTone; });
    });
  };

  $('#swapBtn').onclick = () => {
    const sl = activeSlide();
    const sg = sl?.querySelector('[data-split-grid]');
    if (!sg) return;
    mutateLayout([sg], () => {
      const on = sg.dataset.hsSwap !== '1';
      [sg, peers.get(sg)].forEach(el => {
        if (!el) return;
        el.dataset.hsSwap = on ? '1' : '0';
      });
    });
  };

  root.querySelectorAll('#ratioBar button').forEach(btn => {
    btn.onclick = () => {
      const sl = activeSlide();
      const sg = sl?.querySelector('[data-split-grid]');
      if (!sg) return;
      const ratio = btn.dataset.ratio;
      const [a, b] = ratio.split(':').map(Number);
      const isFlex = sg.dataset.splitGrid === 'flex';
      mutateLayout([sg], () => {
        [sg, peers.get(sg)].forEach(el => {
          if (!el) return;
          el.dataset.hsSplit = ratio;
          if (isFlex) {
            el.style.setProperty('--hs-flex-a', String(a));
            el.style.setProperty('--hs-flex-b', String(b));
          } else {
            el.classList.remove('studio' + '-pair');
            el.style.setProperty('--hs-split', a + 'fr ' + b + 'fr');
          }
        });
      });
    };
  });

  root.querySelectorAll('#colsBar button').forEach(btn => {
    btn.onclick = () => {
      const sl = activeSlide();
      const cg = sl?.querySelector('[data-card-grid]') || sl?.querySelector('.slide-body > .grid');
      if (!cg) return;
      const cols = btn.dataset.cols;
      mutateLayout([cg], () => {
        [cg, peers.get(cg)].forEach(el => {
          if (!el) return;
          el.classList.remove('grid-1', 'grid-2', 'grid-3', 'grid-4');
          el.classList.add('grid-' + cols);
          el.dataset.hsCols = cols;
        });
      });
    };
  });

  $('#layoutReset').onclick = () => {
    if (!deck) {
      mutateLayout([document.body], () => {
        [document.body, peers.get(document.body)].forEach(b => {
          if (!b) return;
          delete b.dataset.hsDocZoom;
          delete b.dataset.hsDocCompact;
          b.style.removeProperty('zoom');
          b.classList.remove('doc-compact');
        });
      });
      return;
    }
    const sl = activeSlide();
    if (!sl) return;
    const sg = sl.querySelector('[data-split-grid]');
    mutateLayout([sl, sg], () => {
      [sl, peers.get(sl)].forEach(el => {
        if (!el) return;
        delete el.dataset.hsZoom;
        delete el.dataset.hsTitlePx;
        delete el.dataset.hsCompact;
        el.style.removeProperty('--slide-title-px');
        el.style.setProperty('--stage-zoom', '1');
        el.classList.remove('slide-compact');
      });
      if (sg) {
        [sg, peers.get(sg)].forEach(el => {
          if (!el) return;
          delete el.dataset.hsSwap;
          delete el.dataset.hsSplit;
          el.style.removeProperty('--hs-split');
          el.style.removeProperty('--hs-flex-a');
          el.style.removeProperty('--hs-flex-b');
        });
      }
    });
  };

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

  // --- Real-time Browser Layout Gate (Overflow, Orphan CJK & Pending Facts) ---
  function orphanCheck(el, scale) {
    if (!el) return null;
    const txt = (el.innerText || '').trim();
    if (txt.length < 8) return null;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    const lines = [];
    let node;
    const tol = 10 * scale, bucket = 6 * scale;
    while ((node = walker.nextNode())) {
      const val = node.nodeValue || '';
      for (let i = 0; i < val.length; i++) {
        const ch = val[i];
        if (/\s/.test(ch)) continue;
        const rng = document.createRange();
        rng.setStart(node, i);
        rng.setEnd(node, i + 1);
        const rect = rng.getBoundingClientRect();
        if (!rect || rect.width === 0) continue;
        const y = Math.round(rect.top / bucket) * bucket;
        const cur = lines[lines.length - 1];
        if (!cur || Math.abs(cur.y - y) > tol) lines.push({y, chars: ch});
        else cur.chars += ch;
      }
    }
    if (lines.length >= 2) {
      const last = lines[lines.length - 1].chars.replace(/[，。！？：；、“”‘’（）《》「」【】.,!?:]/g, '');
      if (last.length > 0 && last.length <= 2) return lines[lines.length - 1].chars;
    }
    return null;
  }

  function auditActive() {
    const gate = $('#gate');
    const pend = pendingFactKeys();
    if (!deck) {
      const hOver = Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth);
      gate.hidden = hOver <= 4 && !pend.length;
      if (hOver > 4) {
        gate.className = 'gate err';
        gate.textContent = '✕ 横向溢出 +' + Math.round(hOver) + 'px';
      } else if (pend.length) {
        gate.className = 'gate warn';
        gate.textContent = `⚠ 证据账本含 ${pend.length} 项待核实数据`;
      }
      return;
    }
    const sl = activeSlide();
    if (!sl) return;
    gate.hidden = false;
    const stage = document.getElementById('deckStage');
    const scale = stage ? ((stage.getBoundingClientRect().width / 1280) || 1) : 1;
    const vOver = Math.max(0, sl.scrollHeight - sl.clientHeight);
    const hOver = Math.max(0, sl.scrollWidth - sl.clientWidth);
    const body = sl.querySelector('.slide-body, .biz-main, .dh-body, .sec-div-body');
    const foot = sl.querySelector('.slide-foot');
    const bOver = body ? Math.max(0, body.scrollHeight - body.clientHeight) : 0;
    let fOver = 0;
    if (body && foot) {
      const footTop = foot.getBoundingClientRect().top;
      Array.from(body.children).forEach(ch => {
        const diff = (ch.getBoundingClientRect().bottom - footTop) / scale;
        if (diff > 2) fOver = Math.max(fOver, Math.round(diff));
      });
    }
    const maxV = Math.max(vOver, bOver, fOver);
    sl.toggleAttribute('data-hs-overflow', maxV > 3 || hOver > 4);
    if (maxV > 3) {
      gate.className = 'gate err';
      gate.textContent = '✕ 纵向溢出 +' + maxV + 'px · 请调小缩放或开紧凑留白';
      return;
    }
    if (hOver > 4) {
      gate.className = 'gate err';
      gate.textContent = '✕ 横向溢出 +' + hOver + 'px';
      return;
    }
    const orphan = orphanCheck(titleElOf(sl), scale);
    if (orphan) {
      gate.className = 'gate warn';
      gate.textContent = '⚠ 标题孤字换行（末行“' + orphan + '”）· 点 A- 或回车断行';
      return;
    }
    const chars = ((body ? body.innerText : sl.innerText) || '').replace(/\s+/g, '').length;
    if (chars > 380) {
      gate.className = 'gate warn';
      gate.textContent = '⚠ 本页字数偏密（' + chars + ' 字 > 380 字）';
      return;
    }
    if (pend.length) {
      gate.className = 'gate warn';
      gate.textContent = `✓ 本页排版合格 · ⚠ 证据账本 ${pend.length} 项待核实`;
      return;
    }
    gate.className = 'gate ok';
    gate.textContent = '✓ 本页排版门禁通过（' + chars + ' 字）';
  }

  // --- Structured DOM -> JSON Source Sync (Preserving Unedited {{fact}} / @fact Bindings) ---
  function isBound(val) {
    return typeof val === 'string' && (val.includes('{{') || val.startsWith('@'));
  }

  function readEl(rootEl, sel, oldVal) {
    const n = rootEl.querySelector(sel);
    if (!n) return undefined;
    if (!n.dataset.hsEdited && !n.querySelector?.('[data-hs-edited]') && isBound(oldVal)) {
      return oldVal;
    }
    return n.textContent.trim();
  }

  function buildSyncedPayload(restoreAssets = false) {
    const tag = source.querySelector('#hs-source-data');
    if (!tag) return null;
    let payload;
    try { payload = JSON.parse(tag.textContent); } catch (e) { return null; }
    const data = payload.data;
    if (!data || typeof data !== 'object') return null;
    if (factsDraft) {
      data.facts = JSON.parse(JSON.stringify(factsDraft));
      payload.ledger = ledgerMeta;
      // A direct text edit detaches just that saved text node from its template.
      for (const {el,key} of boundNodes) {
        payload.bindings[key] = el.dataset.hsEdited ? null : initialPayload.bindings[key];
      }
    }

    if (deck && Array.isArray(data.slides)) {
      const domSlides = Array.from(document.querySelectorAll('.slide'));
      const autoCover = Boolean(data.slides.length && data.slides[0].layout !== 'cover' && !data.omit_cover);
      const bridge = window.__hsDeck;

      domSlides.forEach((sl, domIdx) => {
        if (autoCover && domIdx === 0) {
          const tKey = 'cover_title' in data ? 'cover_title' : 'title';
          const ct = readEl(sl, '.cover-title', data[tKey]);
          if (ct !== undefined) data[tKey] = ct;
          const cs = readEl(sl, '.cover-sub', data.subtitle);
          if (cs !== undefined) data.subtitle = cs;
          const ce = readEl(sl, '.cover-brand > span:last-child', data.tag);
          if (ce !== undefined && data.tag) data.tag = ce;
          const pillWrap = sl.querySelector('.deck-pills');
          if (pillWrap && (pillWrap.dataset.hsStructEdited || pillWrap.querySelector('[data-hs-edited]'))) {
            data.pills = Array.from(pillWrap.querySelectorAll('.deck-pill')).map(p => p.textContent.trim()).filter(Boolean);
          }
          if (bridge && bridge.notesAllowed && (!isBound(data.cover_notes))) {
            const n0 = bridge.getNote(0);
            if (n0 || 'cover_notes' in data) data.cover_notes = n0;
          }
          return;
        }
        const sIdx = domIdx - (autoCover ? 1 : 0);
        const sObj = data.slides[sIdx];
        if (!sObj || typeof sObj !== 'object') return;
        const lay = (sObj.layout || 'content').toLowerCase();

        if (sl.dataset.hsZoom) sObj.zoom = Number(parseFloat(sl.dataset.hsZoom).toFixed(3));
        else delete sObj.zoom;
        if (sl.dataset.hsTitlePx) sObj.title_px = parseInt(sl.dataset.hsTitlePx, 10);
        else delete sObj.title_px;
        if (sl.dataset.hsCompact === '1') sObj.compact = true;
        else if (sl.dataset.hsCompact === '0') delete sObj.compact;

        const sg = sl.querySelector('[data-split-grid]');
        if (sg) {
          if (sg.dataset.hsSwap === '1') sObj.swap_cols = true;
          else if (sg.dataset.hsSwap === '0') delete sObj.swap_cols;
          if (sg.dataset.hsSplit) sObj.split_ratio = sg.dataset.hsSplit;
        }
        const cg = sl.querySelector('[data-card-grid]') || sl.querySelector('.slide-body > .grid');
        if (cg && cg.dataset.hsCols && sl.querySelector('[data-card-grid]')) sObj.cards_layout = cg.dataset.hsCols;

        if (sl.dataset.hsTone) {
          const darkByDefault = ['data-hero', 'full-data', 'hero-metric', 'section', 'section-divider', 'divider', 'chapter', 'hero-stage', 'decision'].includes(lay);
          if (darkByDefault) sObj.light = sl.dataset.hsTone === 'light';
          else if (lay !== 'cover' && lay !== 'closing') sObj.dark = sl.dataset.hsTone === 'dark';
        }

        if (chartDrafts.has(sIdx)) {
          const specKey = sObj.chart ? 'chart' : (sObj.diagram ? 'diagram' : null);
          if (specKey) sObj[specKey] = JSON.parse(JSON.stringify(chartDrafts.get(sIdx)));
        }

        if (bridge && bridge.notesAllowed && !isBound(sObj.notes)) {
          const nv = bridge.getNote(domIdx);
          if (nv || 'notes' in sObj) sObj.notes = nv;
        }

        if (lay === 'cover') {
          const tKey = 'cover_title' in sObj ? 'cover_title' : 'title';
          const ct = readEl(sl, '.cover-title', sObj[tKey]);
          if (ct !== undefined) sObj[tKey] = ct;
          const cs = readEl(sl, '.cover-sub', sObj.subtitle);
          if (cs !== undefined) sObj.subtitle = cs;
          const ce = readEl(sl, '.cover-brand > span:last-child', sObj.eyebrow);
          if (ce !== undefined) sObj.eyebrow = ce;
          const pillWrap = sl.querySelector('.deck-pills');
          if (pillWrap && (pillWrap.dataset.hsStructEdited || pillWrap.querySelector('[data-hs-edited]'))) {
            sObj.pills = Array.from(pillWrap.querySelectorAll('.deck-pill')).map(p => p.textContent.trim()).filter(Boolean);
          }
        } else if (sl.classList.contains('biz')) {
          const bt = readEl(sl, '.biz-title', sObj.title);
          if (bt !== undefined) sObj.title = bt;
          const bc = readEl(sl, '.biz-copy', sObj.subtitle);
          if (bc !== undefined && ('subtitle' in sObj || bc)) sObj.subtitle = bc;
          const bsub = readEl(sl, '.biz-sub', sObj.caption);
          if (bsub !== undefined && ('caption' in sObj || bsub)) sObj.caption = bsub;
          const btag = readEl(sl, '.biz-tag', sObj.eyebrow);
          if (btag !== undefined && 'eyebrow' in sObj) sObj.eyebrow = btag;
          const bnum = readEl(sl, '.biz-num', sObj.value);
          if (bnum !== undefined && !sObj.calculate && ('value' in sObj)) sObj.value = bnum;
          const st = readEl(sl, '.biz-screen h3', sObj.screen_title);
          if (st !== undefined && ('screen_title' in sObj || st)) sObj.screen_title = st;

          if (Array.isArray(sObj.items) && sObj.walkthrough) {
            const pins = Array.from(sl.querySelectorAll('.walk-pin'));
            const nodes = Array.from(sl.querySelectorAll('.walk-node'));
            const facts = Array.from(sl.querySelectorAll('.walk-fact'));
            sObj.items = sObj.items.map((orig, i) => {
              const next = {...orig};
              if (pins[i]) {
                const px = parseFloat(pins[i].style.getPropertyValue('--x'));
                const py = parseFloat(pins[i].style.getPropertyValue('--y'));
                if (Number.isFinite(px)) next.x = px;
                if (Number.isFinite(py)) next.y = py;
              }
              if (nodes[i]) {
                const stEl = nodes[i].querySelector('strong'), spEl = nodes[i].querySelector('span');
                if (stEl?.dataset.hsEdited) next.title = stEl.textContent.trim();
                if (spEl?.dataset.hsEdited) next.desc = spEl.textContent.trim();
              }
              if (facts[i] && (facts[i].dataset.hsEdited || facts[i].querySelector('[data-hs-edited]'))) {
                const stEl = facts[i].querySelector('strong');
                if (stEl?.dataset.hsEdited) {
                  next.title = stEl.textContent.replace(/^\d+\s*/, '').trim() || next.title;
                }
                const clone = facts[i].cloneNode(true);
                clone.querySelector('strong')?.remove();
                const det = clone.textContent.trim();
                if (det) next.detail = det;
              }
              return next;
            });
          } else if (Array.isArray(sObj.items) && !sObj.walkthrough) {
            const oldItems = sObj.items;
            const entryEls = sl.querySelectorAll('.biz-entry');
            const layerEls = sl.querySelectorAll('.biz-layer');
            const rowEls = sl.querySelectorAll('.biz-row');
            const barWrap = sl.querySelector('.biz-bars');
            const barEls = barWrap ? barWrap.querySelectorAll(':scope > div') : [];
            if (entryEls.length) {
              sObj.items = Array.from(entryEls).slice(0, 5).map((e, i) => {
                const base = {...(oldItems[i] || oldItems[oldItems.length - 1] || {})};
                const idTxt = readEl(e, '.biz-id', base.label);
                const tTxt = readEl(e, 'strong', base.title);
                base.title = tTxt || base.title || '要点';
                if (e.dataset.hsEdited || !isBound(base.desc)) {
                  const clone = e.cloneNode(true);
                  clone.querySelectorAll('.biz-id, strong').forEach(x => x.remove());
                  base.desc = clone.textContent.trim();
                }
                if ('label' in base && idTxt) base.label = idTxt;
                return base;
              });
            } else if (layerEls.length) {
              sObj.items = Array.from(layerEls).slice(0, 5).map((e, i) => {
                const base = {...(oldItems[i] || oldItems[oldItems.length - 1] || {})};
                base.title = readEl(e, 'b', base.title) || base.title || '层级';
                if (e.dataset.hsEdited || !isBound(base.desc)) {
                  const clone = e.cloneNode(true);
                  clone.querySelectorAll('b').forEach(x => x.remove());
                  base.desc = clone.textContent.trim();
                }
                return base;
              });
            } else if (rowEls.length) {
              sObj.items = Array.from(rowEls).slice(0, 5).map((e, i) => {
                const base = {...(oldItems[i] || oldItems[oldItems.length - 1] || {})};
                base.title = readEl(e, 'b', base.title) || base.title || '模块';
                const d = readEl(e, 'span', base.desc);
                if (d !== undefined) base.desc = d;
                return base;
              });
            } else if (barEls.length && (barWrap.dataset.hsStructEdited || barWrap.querySelector('[data-hs-edited]'))) {
              sObj.items = Array.from(barEls).slice(0, 5).map((e, i) => {
                const base = {...(oldItems[i] || oldItems[oldItems.length - 1] || {value: 0})};
                const bar = e.querySelector('.biz-bar');
                if (bar) {
                  const clone = bar.cloneNode(true);
                  const bEl = clone.querySelector('b');
                  const numRaw = bEl ? bEl.textContent : '';
                  if (bEl) bEl.remove();
                  if (!isBound(base.title)) base.title = clone.textContent.trim() || base.title || '指标';
                  const parsed = parseFloat(numRaw.replace(/,/g, '').replace(/[^0-9.-]/g, ''));
                  if (!isBound(base.value) && Number.isFinite(parsed) && parsed >= 0) base.value = parsed;
                }
                return base;
              });
            }
          }
        } else if (sl.classList.contains('data-hero')) {
          const de = readEl(sl, '.dh-eyebrow', sObj.eyebrow);
          if (de !== undefined && 'eyebrow' in sObj) sObj.eyebrow = de;
          const kKey = ('lead' in sObj && !('kicker' in sObj)) ? 'lead' : 'kicker';
          const dk = readEl(sl, '.dh-kicker', sObj[kKey]);
          if (dk !== undefined) sObj[kKey] = dk;
          const cKey = ('claim' in sObj || !('title' in sObj)) ? 'claim' : 'title';
          const dc = readEl(sl, '.dh-claim', sObj[cKey]);
          if (dc !== undefined) sObj[cKey] = dc;
          const oldM = (typeof sObj.metric === 'object' && sObj.metric) ? sObj.metric : {value: sObj.metric};
          const dv = readEl(sl, '.dh-value', oldM.value);
          if (dv !== undefined) {
            if (typeof sObj.metric !== 'object' || !sObj.metric) sObj.metric = {value: dv};
            else sObj.metric.value = dv;
            const du = readEl(sl, '.dh-unit', sObj.metric.unit);
            if (du !== undefined) sObj.metric.unit = du;
            const dl = readEl(sl, '.dh-label', sObj.metric.label);
            if (dl !== undefined) sObj.metric.label = dl;
            const dd = readEl(sl, '.dh-main .badge', sObj.metric.delta);
            if (dd !== undefined) sObj.metric.delta = dd;
          }
          const supEls = sl.querySelectorAll('.dh-sup-item');
          if (supEls.length) {
            const oldSup = Array.isArray(sObj.support) ? sObj.support : [];
            sObj.support = Array.from(supEls).slice(0, 5).map((e, i) => {
              const prev = typeof oldSup[i] === 'object' ? oldSup[i] : {};
              return {
                ...prev,
                value: readEl(e, '.dh-sup-val', prev.value) ?? '',
                label: readEl(e, '.dh-sup-label', prev.label) ?? '',
                ...(e.querySelector('.dh-sup-note') ? {note: readEl(e, '.dh-sup-note', prev.note)} : {})
              };
            });
          }
        } else if (sl.classList.contains('slide-section')) {
          const st = readEl(sl, '.sec-div-title', sObj.title);
          if (st !== undefined) sObj.title = st;
          const sKey = ('lead' in sObj && !('subtitle' in sObj)) ? 'lead' : 'subtitle';
          const ss = readEl(sl, '.sec-div-sub', sObj[sKey]);
          if (ss !== undefined) sObj[sKey] = ss;
          const se = readEl(sl, '.sec-div-kicker > span:last-child', sObj.eyebrow);
          if (se !== undefined && 'eyebrow' in sObj) sObj.eyebrow = se;
        } else if (lay === 'closing') {
          const ct = readEl(sl, '.slide-title, .cover-title', sObj.title);
          if (ct !== undefined) sObj.title = ct;
          const cs = readEl(sl, '.cover-sub', sObj.subtitle);
          if (cs !== undefined) sObj.subtitle = cs;
          const ce = readEl(sl, '.slide-eyebrow', sObj.eyebrow);
          if (ce !== undefined && 'eyebrow' in sObj) sObj.eyebrow = ce;
        } else {
          const st = readEl(sl, '.slide-title', sObj.title);
          if (st !== undefined) sObj.title = st;
          const se = readEl(sl, '.slide-eyebrow', sObj.eyebrow);
          if (se !== undefined) sObj.eyebrow = se;
          const lKey = ('subtitle' in sObj && !('lead' in sObj)) ? 'subtitle' : 'lead';
          const sLead = readEl(sl, '.slide-lead', sObj[lKey]);
          if (sLead !== undefined) sObj[lKey] = sLead;
          const tc = readEl(sl, '.tldr-body', sObj.callout);
          if (tc !== undefined) sObj.callout = tc;

          const kpiEls = sl.querySelectorAll('.slide-body .kpi-card');
          if (kpiEls.length && Array.isArray(sObj.metrics)) {
            const oldM = sObj.metrics;
            sObj.metrics = Array.from(kpiEls).map((k, i) => {
              const base = {...(oldM[i] || oldM[oldM.length - 1] || {})};
              base.label = readEl(k, '.kpi-label', base.label) ?? '';
              base.value = readEl(k, '.kpi-value', base.value) ?? '';
              const d = readEl(k, '.kpi-footer .badge', base.delta);
              if (d !== undefined) base.delta = d;
              const n = readEl(k, '.kpi-footer > span:not(.badge)', base.note);
              if (n !== undefined) base.note = n;
              return base;
            });
          }

          if (Array.isArray(sObj.cards) && sObj.cards.length) {
            const gridCards = sl.querySelectorAll('[data-card-grid] > .card');
            const sideCards = !gridCards.length ? sl.querySelectorAll('div[style*="flex-direction:column"] > .card') : [];
            const cardEls = gridCards.length ? gridCards : sideCards;
            if (cardEls.length) {
              const oldC = sObj.cards;
              sObj.cards = Array.from(cardEls).map((c, i) => {
                const base = {...(oldC[i] || oldC[oldC.length - 1] || {})};
                const t = readEl(c, '.card-title > span:first-child', base.title);
                if (t !== undefined) base.title = t;
                const b = readEl(c, '.card-body', base.body);
                if (b !== undefined) base.body = b;
                const k = readEl(c, '.card-kicker', base.eyebrow);
                if (k !== undefined) base.eyebrow = k;
                const bg = readEl(c, '.card-title .badge', base.badge);
                if (bg !== undefined) base.badge = bg;
                const ft = readEl(c, '.card-end', base.footer);
                if (ft !== undefined) base.footer = ft;
                const ul = c.querySelector('ul.bullet-list');
                if (ul && (ul.dataset.hsStructEdited || ul.querySelector('[data-hs-edited]'))) {
                  base.bullets = Array.from(ul.querySelectorAll(':scope > li')).map(li => li.textContent.trim());
                }
                return base;
              });
            }
          }

          if (Array.isArray(sObj.bullets)) {
            const topLis = Array.from(sl.querySelectorAll('.slide-body ul.bullet-list > li'))
              .filter(li => !li.closest('[data-card-grid]') && !(Array.isArray(sObj.cards) && sObj.cards.length && li.closest('div[style*="flex-direction:column"]')));
            if (topLis.length) {
              const ul = topLis[0].parentElement;
              if (ul?.dataset.hsStructEdited) {
                sObj.bullets = topLis.map(li => li.textContent.trim());
              } else {
                sObj.bullets = topLis.map((li, i) => (!li.dataset.hsEdited && isBound(sObj.bullets[i])) ? sObj.bullets[i] : li.textContent.trim());
              }
            }
          }

          const tbl = sl.querySelector('.slide-body table');
          if (tbl && sObj.table) {
            const tbody = tbl.querySelector('tbody');
            if (tbl.querySelector('[data-hs-edited]') || tbody?.dataset.hsStructEdited) {
              const cols = Array.from(tbl.querySelectorAll('thead th')).map(th => th.textContent.trim());
              const rows = Array.from(tbl.querySelectorAll('tbody tr')).map(tr =>
                Array.from(tr.querySelectorAll('td')).map(td => td.textContent.trim())
              );
              if (cols.length) sObj.table.columns = cols;
              if (rows.length) sObj.table.rows = rows;
            }
          }
        }
      });
    } else if (!deck) {
      const h1 = readEl(document, '.hero h1', data.title);
      if (h1 !== undefined && 'title' in data) data.title = h1;
      const hs = readEl(document, '.hero-sub', data.subtitle);
      if (hs !== undefined && ('subtitle' in data || hs)) data.subtitle = hs;
    }

    if (restoreAssets) {
      const uris = Array.from(document.querySelectorAll('img[src^="data:"]')).map(im => im.getAttribute('src'));
      let cursor = 0;
      const walk = obj => {
        if (Array.isArray(obj)) return obj.map(walk);
        if (obj && typeof obj === 'object') {
          const out = {};
          for (const [k, v] of Object.entries(obj)) out[k] = walk(v);
          return out;
        }
        if (obj === '__HS_EMBEDDED_ASSET__') return uris[Math.min(cursor++, Math.max(0, uris.length - 1))] || '';
        return obj;
      };
      payload.data = walk(payload.data);
    }
    return payload;
  }

  function flushSourceBeforeSave() {
    const payload = buildSyncedPayload(false);
    const tag = source.querySelector('#hs-source-data');
    if (payload && tag) {
      tag.textContent = JSON.stringify(payload)
        .replace(/</g, '\\u003c')
        .replace(/url\(/gi, 'url\\u0028');
    }
    const bridge = window.__hsDeck;
    if (deck && bridge && bridge.notesAllowed) {
      const count = document.querySelectorAll('.slide').length;
      const arr = Array.from({length: count}, (_, i) => bridge.getNote(i));
      const encoded = JSON.stringify(arr).replace(/</g, '\\u003c');
      source.querySelectorAll('body > script').forEach(sc => {
        if (sc.textContent.includes('/*HS_NOTES*/')) {
          sc.textContent = sc.textContent.replace(/var notes = \[[\s\S]*?\];\/\*HS_NOTES\*\//, () => 'var notes = ' + encoded + ';/*HS_NOTES*/');
        }
      });
    }
  }

  function toggle(on, openFacts = false) {
    finish();
    panel.hidden = !on;
    open.hidden = on;
    host.classList.remove('low');
    document.body.toggleAttribute('data-hs-editing', on);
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
  field.oninput = () => { applyText(current, field.value); status(); };

  function historyStep(back) {
    finish();
    const rec = (back ? past : future).pop();
    if (!rec) return;
    rec.run(!back);
    revision = back ? rec.from : rec.to;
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

  function save() {
    if ($('#factsRows').contains(root.activeElement)) root.activeElement.blur();
    finish();
    flushSourceBeforeSave();
    const blob = new Blob(['<!DOCTYPE html>\n', source.outerHTML], {type: 'text/html;charset=utf-8'});
    downloadBlob(blob, '.html');
    saved = revision;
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

  window.addEventListener('click', e => {
    if (panel.hidden || e.target === host) return;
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
  });
})();
</script>"""
