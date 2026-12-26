"""Optional tab and checklist resources for offline documents and slides."""

TABS_CSS = """/* Interactive Tabs (Client Scenario Switcher) */
.exec-tabs {
  margin-bottom: 14px;
}
.exec-tab-bar {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 4px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  padding: 3px;
  border-radius: 6px;
  margin-bottom: 12px;
}
.exec-tab-btn {
  border: none;
  background: transparent;
  color: var(--ink-soft);
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  padding: 5px 14px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.18s var(--ease-exec);
}
.exec-tab-btn.active {
  background: var(--surface);
  color: var(--accent-ink);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.exec-tab-panel {
  display: none;
  animation: execFadeUp 0.28s var(--ease-exec);
}
.exec-tab-panel.active {
  display: block;
}
.exec-tab-print-title {
  display: none;
  font-size: 13px;
  font-weight: 700;
  color: var(--accent-ink);
  margin: 10px 0 6px;
}

"""

TABS_JS = """  /* 3. Interactive Tabs */
  window.execSwitchTab = function(btn, groupId, idx) {
    var container = document.getElementById(groupId);
    if (!container) return;
    container.querySelectorAll('.exec-tab-btn').forEach(function(b, i) {
      b.classList.toggle('active', i === idx);
    });
    container.querySelectorAll('.exec-tab-panel').forEach(function(p, i) {
      p.classList.toggle('active', i === idx);
      if (i === idx) window.execReplayMotion(p);
    });
  };

"""

CHECKLIST_CSS = """/* Interactive Live Checklist */
.exec-chk-row {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 11px 12px;
  border-bottom: 1px solid var(--border);
  cursor: pointer;
  transition: background 0.16s ease;
}
.exec-chk-row:hover { background: var(--surface-alt); }
.exec-chk-row.is-checked { background: var(--accent-soft); }
.exec-chk-box {
  width: 18px;
  height: 18px;
  margin-top: 2px;
  border: 1.5px solid var(--muted);
  border-radius: 3px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11.5px;
  font-weight: 700;
  color: transparent;
  flex-shrink: 0;
  transition: all 0.15s ease;
}
.exec-chk-row.is-checked .exec-chk-box {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}
.exec-chk-row.is-checked .exec-chk-box::after {
  content: "✓";
}
.exec-keycap {
  width: 22px;
  height: 22px;
  border: 1px solid var(--border-strong);
  border-radius: 3px;
  background: var(--surface);
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.exec-chk-row.is-checked .exec-keycap {
  border-color: var(--accent);
  color: var(--accent-ink);
}

"""

CHECKLIST_JS = """  /* 3b. Interactive Live Checklist (mouse + keys 1..9, 0 reset) */
  function updateChecklist(box) {
    if (!box) return;
    var rows = box.querySelectorAll('.exec-chk-row');
    var count = box.querySelectorAll('.exec-chk-row.is-checked').length;
    var total = parseInt(box.getAttribute('data-total') || String(rows.length), 10);
    var tiers = [];
    try { tiers = JSON.parse(box.getAttribute('data-tiers') || '[]'); } catch (e) {}
    var chosen = tiers[tiers.length - 1] || {};
    for (var i = 0; i < tiers.length; i++) {
      if (count <= (tiers[i].max != null ? tiers[i].max : 99)) { chosen = tiers[i]; break; }
    }
    var scoreEl = box.querySelector('.exec-chk-score');
    var titleEl = box.querySelector('.exec-chk-title');
    var descEl = box.querySelector('.exec-chk-desc');
    var nextEl = box.querySelector('.exec-chk-next');
    if (scoreEl) {
      scoreEl.textContent = count + ' / ' + total;
      var t = chosen.tone || 'accent';
      scoreEl.style.color = t === 'warn' ? 'var(--warn)' : (t === 'success' ? 'var(--success)' : 'var(--accent-ink)');
      scoreEl.classList.remove('anim-score-pop');
      void scoreEl.offsetWidth;
      scoreEl.classList.add('anim-score-pop');
    }
    if (titleEl && chosen.title) titleEl.textContent = chosen.title;
    if (descEl && chosen.desc) descEl.textContent = chosen.desc;
    if (nextEl && chosen.next) nextEl.textContent = chosen.next;
  }

  window.execToggleCheck = function(rowEl) {
    if (!rowEl) return;
    rowEl.classList.toggle('is-checked');
    updateChecklist(rowEl.closest('.exec-checklist'));
  };

"""

CHECKLIST_KEYS = """    var scope = document.querySelector('.slide.active') || document;
    var chkBox = scope.querySelector('.exec-checklist');
    if (chkBox && /^[0-9]$/.test(e.key)) {
      var n = parseInt(e.key, 10);
      var rows = chkBox.querySelectorAll('.exec-chk-row');
      if (n === 0) {
        rows.forEach(function(r) { r.classList.remove('is-checked'); });
        updateChecklist(chkBox);
      } else if (n >= 1 && n <= rows.length) {
        rows[n - 1].classList.toggle('is-checked');
        updateChecklist(chkBox);
      }
      return;
    }
"""
