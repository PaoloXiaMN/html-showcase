"""Offline editor layout module, embedded at render time."""

LAYOUT_EDITOR = r"""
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
    return sl ? sl.querySelector('.ph-title, .cover-title, .slide-title, .sec-div-title, .biz-title') : document.querySelector('h1');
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

"""
