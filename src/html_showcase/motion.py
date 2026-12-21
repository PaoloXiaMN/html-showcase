"""Executive Motion & Live Presentation Interaction Engine.

Design Principles (Consulting / Apple / Stripe Standard):
1. Restrained Damping: Only `cubic-bezier(0.22, 1, 0.36, 1)` (280ms-620ms). Zero bounce, spin, or flashy gimmicks.
2. Progressive Enhancement & Zero-Artifact Export: Elements default to 100% visible final state.
   Animations only activate when `html.motion-ready` is set (automatically skipped in headless Chrome
   `navigator.webdriver`, `?export=1`, `@media print`, and `prefers-reduced-motion`).
3. Live Presentation Superpowers:
   - Staggered section/card entrance & scroll-triggered reveal (`IntersectionObserver`)
   - Precision financial KPI count-up (`¥486万`, `54.8%`, `-28%`)
   - SVG bar growth, line path drawing, donut sweep, and pulse beacons on key focal points
   - Click-to-Spotlight: click any card, flow step, architecture layer, or swimlane item during a live meeting
     to highlight it and softly dim surrounding distractions (Esc or click background to reset)
   - Interactive Tab groups (auto-unfolded during PDF print so nothing is hidden)
"""


def build_motion_css() -> str:
    return """
/* --- Executive Motion & Live Presentation Polish --- */
:root {
  --ease-exec: cubic-bezier(0.22, 1, 0.36, 1);
}

@keyframes execFadeUp {
  from { opacity: 0; transform: translateY(10px); }
  to   { opacity: 1; transform: translateY(0); }
}

@keyframes execBarGrowX {
  from { transform: scaleX(0); }
  to   { transform: scaleX(1); }
}

@keyframes execBarGrowY {
  from { transform: scaleY(0); }
  to   { transform: scaleY(1); }
}

@keyframes execLineDraw {
  from { stroke-dashoffset: var(--path-len, 900); }
  to   { stroke-dashoffset: 0; }
}

@keyframes execPulseHalo {
  0%, 100% { transform: scale(1); opacity: 0.22; }
  50%      { transform: scale(1.45); opacity: 0.07; }
}

@keyframes execFlowDash {
  to { stroke-dashoffset: -24; }
}

@keyframes execDonutSweep {
  from { stroke-dasharray: 0 var(--circ-len, 380); opacity: 0.25; }
}

@keyframes execSweepHighlight {
  from { opacity: 0; transform: scaleX(0); }
  to   { opacity: 1; transform: scaleX(1); }
}

@keyframes execArrowNudge {
  0%, 100% { transform: translateX(0); }
  50%      { transform: translateX(5px); }
}

@keyframes execScorePop {
  0%   { transform: scale(1); }
  45%  { transform: scale(1.1); }
  100% { transform: scale(1); }
}

/* Scroll / Slide Staggered Reveal (only active in interactive browser) */
html.motion-ready .reveal-item {
  opacity: 0;
  transform: translateY(10px);
  transition: opacity 0.44s var(--ease-exec), transform 0.44s var(--ease-exec);
  transition-delay: var(--stagger, 0ms);
}
html.motion-ready .reveal-item.is-visible {
  opacity: 1;
  transform: translateY(0);
}

/* SVG Chart Choreography */
html.motion-ready .anim-bar-x {
  transform-box: fill-box;
  transform-origin: left center;
  animation: execBarGrowX 0.58s var(--ease-exec) both;
  animation-delay: var(--bar-delay, 80ms);
}
html.motion-ready .anim-bar-y {
  transform-box: fill-box;
  transform-origin: center bottom;
  animation: execBarGrowY 0.58s var(--ease-exec) both;
  animation-delay: var(--bar-delay, 80ms);
}
html.motion-ready .anim-line-path {
  stroke-dasharray: var(--path-len, 900);
  stroke-dashoffset: var(--path-len, 900);
  animation: execLineDraw 0.85s var(--ease-exec) 120ms forwards;
}
html.motion-ready .anim-pulse {
  transform-box: fill-box;
  transform-origin: center center;
  animation: execPulseHalo 2.6s ease-in-out infinite;
}
html.motion-ready .anim-flow-edge {
  animation: execFlowDash 1.8s linear infinite;
}
html.motion-ready .anim-donut-seg {
  animation: execDonutSweep 0.62s var(--ease-exec) both;
  animation-delay: var(--bar-delay, 70ms);
}
html.motion-ready .anim-sweep {
  transform-box: fill-box;
  transform-origin: left center;
  animation: execSweepHighlight 0.55s var(--ease-exec) 0.30s both;
}
html.motion-ready .anim-arrow-nudge {
  animation: execArrowNudge 1.8s ease-in-out 0.65s infinite;
}
html.motion-ready .anim-score-pop {
  display: inline-block;
  animation: execScorePop 0.28s var(--ease-exec);
}

/* Progressive Step-Build Reveal (live presentation suspense control) */
.step-fragment {
  transition: opacity 0.36s var(--ease-exec), transform 0.36s var(--ease-exec);
}
html.motion-ready .step-fragment.step-hidden {
  opacity: 0 !important;
  transform: translateY(10px) !important;
  pointer-events: none !important;
}

/* Subtle Interactive Hover Elevation */
.card, .kpi-card, [data-spotlight] {
  transition: transform 0.2s var(--ease-exec), box-shadow 0.2s var(--ease-exec),
              border-color 0.2s ease, opacity 0.22s ease;
}
@media screen {
  .card:hover, .kpi-card:hover, [data-spotlight]:hover {
    transform: translateY(-1.5px);
    box-shadow: 0 6px 20px rgba(11, 21, 36, 0.08);
  }
}

/* Click-to-Spotlight Mode (Live Meeting Focus) */
body.has-spotlight [data-spotlight] {
  opacity: 0.34;
  filter: saturate(0.75);
}
body.has-spotlight [data-spotlight].is-spotlighted {
  opacity: 1 !important;
  filter: none !important;
  transform: translateY(-2px) scale(1.008);
  box-shadow: 0 0 0 2px var(--accent), 0 12px 28px rgba(11, 21, 36, 0.14) !important;
  z-index: 10;
  position: relative;
}

/* Interactive Tabs (Client Scenario Switcher) */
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

/* Presenter Laser Pointer */
#execLaser {
  position: fixed;
  width: 14px;
  height: 14px;
  margin-left: -7px;
  margin-top: -7px;
  border-radius: 50%;
  background: #EF4444;
  box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.24), 0 0 14px rgba(239, 68, 68, 0.65);
  pointer-events: none;
  z-index: 9999;
  display: none;
}
body.laser-on #execLaser {
  display: block;
}

/* Interactive Live Checklist */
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

/* Static Export Hard Override (Chrome --screenshot renders screen media,
   so @media print alone cannot hide live-presentation chrome) */
html.static-export .no-print,
html.static-export #execLaser,
html.static-export .exec-tab-bar {
  display: none !important;
}
html.static-export .reveal-item {
  opacity: 1 !important;
  transform: none !important;
  transition: none !important;
}
html.static-export .anim-bar-x,
html.static-export .anim-bar-y,
html.static-export .anim-line-path,
html.static-export .anim-pulse,
html.static-export .anim-flow-edge,
html.static-export .anim-donut-seg,
html.static-export .anim-sweep,
html.static-export .anim-arrow-nudge,
html.static-export .anim-score-pop {
  animation: none !important;
  transform: none !important;
  stroke-dashoffset: 0 !important;
  opacity: 1 !important;
}
html.static-export .step-fragment,
html.static-export .step-fragment.step-hidden {
  opacity: 1 !important;
  transform: none !important;
  pointer-events: auto !important;
}
html.static-export .exec-tab-panel {
  display: block !important;
  opacity: 1 !important;
  transform: none !important;
  animation: none !important;
  margin-bottom: 12px;
}
html.static-export .exec-tab-print-title { display: block !important; }
html.static-export body.has-spotlight [data-spotlight] {
  opacity: 1 !important;
  filter: none !important;
  transform: none !important;
}

/* Reduced motion preference: kill animation only, keep all live controls */
html.reduced-motion .reveal-item,
html.reduced-motion.motion-ready .reveal-item {
  opacity: 1 !important;
  transform: none !important;
  transition: none !important;
  animation: none !important;
}
html.reduced-motion .anim-bar-x,
html.reduced-motion .anim-bar-y,
html.reduced-motion .anim-line-path,
html.reduced-motion .anim-pulse,
html.reduced-motion .anim-flow-edge,
html.reduced-motion .anim-donut-seg,
html.reduced-motion .anim-sweep,
html.reduced-motion .anim-arrow-nudge,
html.reduced-motion .anim-score-pop {
  animation: none !important;
  transition: none !important;
  transform: none !important;
  stroke-dashoffset: 0 !important;
  opacity: 1 !important;
}
html.reduced-motion .step-fragment {
  transition: none !important;
  transform: none !important;
}

/* Print & Static Export Hard Override: 100% Instant Final State */
@media print {
  .reveal-item,
  html.motion-ready .reveal-item,
  .step-fragment,
  html.motion-ready .step-fragment.step-hidden {
    opacity: 1 !important;
    transform: none !important;
    transition: none !important;
    pointer-events: auto !important;
  }
  .anim-bar-x, .anim-bar-y, .anim-line-path, .anim-pulse, .anim-flow-edge, .anim-donut-seg, .anim-sweep, .anim-arrow-nudge, .anim-score-pop {
    animation: none !important;
    transform: none !important;
    stroke-dashoffset: 0 !important;
    opacity: 1 !important;
  }
  body.has-spotlight [data-spotlight] {
    opacity: 1 !important;
    filter: none !important;
    transform: none !important;
  }
  .exec-tab-bar { display: none !important; }
  .exec-tab-panel { display: block !important; opacity: 1 !important; transform: none !important; animation: none !important; margin-bottom: 12px; }
  .exec-tab-print-title { display: block !important; }
  #execLaser { display: none !important; }
}
"""


def build_motion_js() -> str:
    return """<div id="execLaser" class="no-print"></div>
<script>
(function() {
  var reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var isStatic = !!(
    navigator.webdriver ||
    /[?&](export|static)=1/.test(location.search)
  );
  if (!isStatic) {
    document.documentElement.classList.add('motion-ready');
    /* Reduced motion is an accessibility preference for animation only —
       never downgrade a live deck to static export (that would hide the
       presenter toolbar, laser and tabs). */
    if (reduced) document.documentElement.classList.add('reduced-motion');
  } else {
    /* Static export: strip every live-presentation UI affordance so the
       delivered PNG/PDF contains presentation content only. */
    document.documentElement.classList.add('static-export');
    document.body.classList.remove('has-spotlight', 'laser-on', 'jump-open');
  }

  /* 1. Tag spotlightable & revealable elements */
  var spotCandidates = document.querySelectorAll('.kpi-card, .card, .spot-item');
  spotCandidates.forEach(function(el) {
    if (!el.hasAttribute('data-spotlight') && !el.querySelector('.card')) {
      el.setAttribute('data-spotlight', '1');
    }
  });

  function animateScope(root) {
    if (isStatic || document.body.classList.contains('reading')) return;
    var items = root.querySelectorAll('.hero, .tldr, .kpi-card, .section-header, .card, .table-wrap, .spot-item, .dh-top, .dh-kicker, .dh-main, .dh-label, .dh-claim, .dh-support');
    items.forEach(function(el, idx) {
      el.classList.add('reveal-item');
      el.style.setProperty('--stagger', Math.min(idx * 38, 360) + 'ms');
    });

    if ('IntersectionObserver' in window && document.documentElement.getAttribute('data-layout') !== 'slide-deck') {
      var io = new IntersectionObserver(function(entries) {
        entries.forEach(function(ent) {
          if (ent.isIntersecting) {
            ent.target.classList.add('is-visible');
            io.unobserve(ent.target);
          }
        });
      }, { threshold: 0.08, rootMargin: '0px 0px -24px 0px' });
      items.forEach(function(el) { io.observe(el); });
    } else {
      requestAnimationFrame(function() {
        items.forEach(function(el) { el.classList.add('is-visible'); });
      });
    }

    /* Restart SVG animations in scope */
    root.querySelectorAll('.anim-bar-x, .anim-bar-y, .anim-line-path, .anim-donut-seg, .anim-sweep').forEach(function(svgEl, idx) {
      if (svgEl.classList.contains('anim-line-path') && svgEl.getTotalLength) {
        try {
          var len = Math.ceil(svgEl.getTotalLength() + 10);
          svgEl.style.setProperty('--path-len', String(len));
        } catch (e) {}
      }
      svgEl.style.setProperty('--bar-delay', (70 + Math.min(idx * 35, 320)) + 'ms');
      svgEl.style.animation = 'none';
      void svgEl.offsetWidth;
      svgEl.style.animation = '';
    });

    /* Precision Financial Count-Up on .kpi-value */
    root.querySelectorAll('.kpi-value').forEach(function(el) {
      var raw = el.getAttribute('data-raw') || el.textContent.trim();
      el.setAttribute('data-raw', raw);
      var m = raw.match(/^([¥$€£+\\-<≤≥\\s]*)(\\d+(?:,\\d{3})*(?:\\.\\d+)?)(.*)$/);
      if (!m) return;
      var prefix = m[1], numStr = m[2].replace(/,/g, ''), suffix = m[3];
      var target = parseFloat(numStr);
      if (isNaN(target) || target === 0) return;
      var decimals = (numStr.split('.')[1] || '').length;
      var hasComma = m[2].indexOf(',') !== -1;
      var dur = 560;
      var t0 = performance.now();
      function tick(now) {
        if (document.body.classList.contains('reading')) { el.textContent = raw; return; }
        var p = Math.min((now - t0) / dur, 1);
        var eased = 1 - Math.pow(1 - p, 3);
        var cur = target * eased;
        var formatted = cur.toFixed(decimals);
        if (hasComma) {
          var parts = formatted.split('.');
          parts[0] = parts[0].replace(/\\B(?=(\\d{3})+(?!\\d))/g, ',');
          formatted = parts.join('.');
        }
        el.textContent = prefix + formatted + suffix;
        if (p < 1) requestAnimationFrame(tick);
        else el.textContent = raw;
      }
      requestAnimationFrame(tick);
    });
  }

  window.execReplayMotion = function(scopeEl) {
    var root = scopeEl || document;
    root.querySelectorAll('.reveal-item').forEach(function(el) {
      el.classList.remove('is-visible');
    });
    setTimeout(function() { animateScope(root); }, 25);
  };

  /* 2. Click-to-Spotlight for Live Client Walkthroughs */
  document.addEventListener('click', function(e) {
    if (e.target.closest('button, a, nav, aside, .exec-tab-bar, .exec-checklist')) return;
    if (document.body.matches('.reading,.inking')) return;
    var spot = e.target.closest('[data-spotlight]');
    if (!spot) {
      document.body.classList.remove('has-spotlight');
      document.querySelectorAll('.is-spotlighted').forEach(function(x) { x.classList.remove('is-spotlighted'); });
      return;
    }
    var already = spot.classList.contains('is-spotlighted');
    document.querySelectorAll('.is-spotlighted').forEach(function(x) { x.classList.remove('is-spotlighted'); });
    if (already) {
      document.body.classList.remove('has-spotlight');
    } else {
      document.body.classList.add('has-spotlight');
      spot.classList.add('is-spotlighted');
    }
  });

  /* 3. Interactive Tabs */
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

  /* 3b. Interactive Live Checklist (mouse + keys 1..9, 0 reset) */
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

  /* 4. Presenter Laser Pointer ('L' key), Checklist keys & Escape reset */
  var laser = document.getElementById('execLaser');
  document.addEventListener('mousemove', function(e) {
    if (document.body.classList.contains('laser-on') && laser) {
      laser.style.left = e.clientX + 'px';
      laser.style.top = e.clientY + 'px';
    }
  });
  document.addEventListener('keydown', function(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    var scope = document.querySelector('.slide.active') || document;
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
    if (e.key === 'Escape') {
      document.body.classList.remove('has-spotlight', 'laser-on');
      document.querySelectorAll('.is-spotlighted').forEach(function(x) { x.classList.remove('is-spotlighted'); });
    } else if (e.key === 'l' || e.key === 'L') {
      document.body.classList.toggle('laser-on');
    } else if (e.key === 'r' || e.key === 'R') {
      var activeSlide = document.querySelector('.slide.active');
      window.execReplayMotion(activeSlide || document);
    }
  });

  /* Initial run */
  var firstSlide = document.querySelector('.slide.active');
  animateScope(firstSlide || document);
})();
</script>"""
