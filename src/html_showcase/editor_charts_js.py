"""Offline editor charts module, embedded at render time."""

CHARTS_EDITOR = r"""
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

"""
