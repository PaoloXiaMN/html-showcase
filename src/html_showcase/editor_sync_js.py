"""Offline editor sync module, embedded at render time."""

SYNC_EDITOR = r"""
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
        const moves=offsets(sl);
        if (autoCover && domIdx === 0) {
          exportInset(sl,data,'cover_inset',restoreAssets);
          if (moves.length) data.cover_offsets=moves;
          else delete data.cover_offsets;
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
        exportInset(sl,sObj,'inset_photo',restoreAssets);
        if (moves.length) sObj.block_offsets=moves;
        else delete sObj.block_offsets;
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

        if (sl.classList.contains('ph')) {
          exportPhotos(sl,sObj,restoreAssets);
        } else if (lay === 'cover') {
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
      const uris = Array.from(document.querySelectorAll('img[src^="data:"]:not([data-hs-photo])')).map(im => im.getAttribute('src'));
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

"""
