"""Offline editor blocks module, embedded at render time."""

BLOCKS_EDITOR = r"""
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

"""
