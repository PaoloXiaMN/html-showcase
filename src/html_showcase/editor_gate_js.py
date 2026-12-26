"""Offline editor gate module, embedded at render time."""

GATE_EDITOR = r"""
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

"""
