"""Stage CSS in cascade order. Inspect only slide markup, never the embedded scripts."""


def stage_css(markup: str) -> str:
    # Match generated classes after aliases, auto-layout and mixed designs are resolved.
    data = 'class="slide data-hero' in markup
    return "".join((
        _FRAME,
        _DATA_BASE if data else "",
        _CHAPTER if 'class="slide slide-section' in markup else "",
        _MEDIA if 'class="media-frame' in markup else "",
        _DATA_CONTENT if data else "",
        _CONTENT,
        _CONTROLS,
    ))


_FRAME = """  html, body {
    width: 100%;
    height: 100%;
    background: #121720;
    overflow: hidden;
  }
  .deck-viewport {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .deck-stage {
    width: 1280px;
    height: 720px;
    flex-shrink: 0;
    position: relative;
    background: var(--bg);
    box-shadow: 0 28px 80px rgba(0, 0, 0, 0.55);
    transform-origin: center center;
  }
  .slide {
    position: absolute;
    inset: 0;
    background: var(--bg);
    color: var(--ink);
    padding: 32px 52px 22px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    opacity: 0;
    transform: translateX(12px);
    pointer-events: none;
    transition: opacity 0.26s var(--ease-exec), transform 0.26s var(--ease-exec);
    overflow: hidden;
  }
  html.static-export .slide { transition: none !important; }
  .slide.active {
    opacity: 1;
    transform: translateX(0);
    pointer-events: auto;
  }
  .slide-dark {
    --surface: rgba(255, 255, 255, 0.06);
    --surface-alt: rgba(255, 255, 255, 0.09);
    --ink: var(--hero-ink);
    --ink-soft: var(--hero-muted);
    --muted: rgba(226, 232, 240, 0.68);
    --border: rgba(255, 255, 255, 0.14);
    --border-strong: rgba(255, 255, 255, 0.24);
    --accent-soft: rgba(var(--accent-rgb), 0.16);
    --accent-ink: var(--accent);
    --shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 10px 26px rgba(0, 0, 0, 0.26);
    background-color: var(--hero-bg);
    background-image:
      radial-gradient(680px 340px at 86% 10%, rgba(var(--accent-rgb), 0.16), transparent 65%),
      radial-gradient(520px 300px at 10% 92%, rgba(var(--secondary-rgb), 0.12), transparent 65%),
      radial-gradient(rgba(255, 255, 255, 0.06) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 24px 24px;
    color: var(--hero-ink);
  }
  .slide-dark::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, var(--accent), var(--secondary));
  }
  .cover-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size:14px;
    color: var(--hero-muted);
    letter-spacing: 0.04em;
  }
  .cover-brand { display: flex; align-items: center; gap: 14px; }
  .cover-logo { height: 30px; width: auto; max-width: 170px; object-fit: contain; flex-shrink: 0; }

"""

_DATA_BASE = """  /* Full-bleed data slide */
  .data-hero {
    --dh-bg: var(--hero-bg);
    --dh-ink: var(--hero-ink);
    --dh-muted: var(--hero-muted);
    --dh-line: rgba(255, 255, 255, 0.16);
    --dh-watermark: rgba(255, 255, 255, 0.04);
    background-color: var(--dh-bg);
    background-image:
      radial-gradient(720px 360px at 84% 16%, rgba(var(--accent-rgb), 0.16), transparent 66%),
      radial-gradient(520px 280px at 12% 90%, rgba(var(--secondary-rgb), 0.12), transparent 66%),
      radial-gradient(rgba(255, 255, 255, 0.055) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 24px 24px;
    color: var(--dh-ink);
  }
  .data-hero::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, var(--accent), var(--secondary));
  }
  .data-hero.data-hero-light {
    --dh-bg: var(--bg);
    --dh-ink: var(--ink);
    --dh-muted: var(--muted);
    --dh-line: var(--border-strong);
    --dh-watermark: rgba(15, 33, 58, 0.035);
    background-image: radial-gradient(640px 320px at 88% 12%, rgba(var(--accent-rgb), 0.07), transparent 65%);
    background-size: 100% 100%;
  }

"""

_CHAPTER = """  /* Chapter / Section Divider Slide */
  .slide-section {
    --sd-bg: var(--hero-bg);
    --sd-ink: var(--hero-ink);
    --sd-muted: var(--hero-muted);
    --sd-line: rgba(255, 255, 255, 0.15);
    background-color: var(--sd-bg);
    background-image:
      radial-gradient(740px 380px at 82% 24%, rgba(var(--accent-rgb), 0.18), transparent 66%),
      radial-gradient(540px 300px at 14% 88%, rgba(var(--secondary-rgb), 0.13), transparent 66%),
      radial-gradient(rgba(255, 255, 255, 0.06) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 24px 24px;
    color: var(--sd-ink);
  }
  .slide-section::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, var(--accent), var(--secondary));
  }
  .slide-section.slide-section-light {
    --sd-bg: var(--bg);
    --sd-ink: var(--ink);
    --sd-muted: var(--muted);
    --sd-line: var(--border-strong);
    background-image: radial-gradient(640px 320px at 86% 18%, rgba(var(--accent-rgb), 0.08), transparent 65%);
    background-size: 100% 100%;
  }
  .slide-section-light .hero-confidential { color: var(--sd-muted); border-color: var(--sd-line); }
  .sec-div-body {
    position: relative; flex: 1; min-height: 0;
    display: flex; flex-direction: column; justify-content: center;
    overflow: hidden;
  }
  .sec-div-watermark {
    position: absolute; right: 8px; top: 44%; transform: translateY(-52%);
    font-family: var(--font-mono); font-size: 280px; font-weight: 800;
    line-height: 1; letter-spacing: -0.06em; color: rgba(255, 255, 255, 0.045);
    pointer-events: none; z-index: 0;
  }
  .slide-section-light .sec-div-watermark { color: rgba(15, 33, 58, 0.045); }
  .sec-div-kicker, .sec-div-title, .sec-div-sub, .sec-chapters { position: relative; z-index: 1; }
  .sec-div-kicker {
    display: inline-flex; align-items: center; gap: 12px;
    font-family: var(--font-mono); font-size: 14px; font-weight: 700;
    letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent);
    margin-bottom: 14px;
  }
  .sec-div-bar { width: 38px; height: 3px; border-radius: 2px; background: var(--accent); display: inline-block; }
  .sec-div-title {
    font-size: 46px; font-weight: 750; line-height: 1.24; letter-spacing: -0.02em;
    color: var(--sd-ink); max-width: 960px; text-wrap: balance;
  }
  .sec-div-sub {
    margin-top: 16px; font-size: 19px; line-height: 1.58;
    color: var(--sd-muted); max-width: 860px;
  }
  .sec-chapters {
    display: flex; gap: 12px; margin-top: 36px; padding-top: 20px;
    border-top: 1px solid var(--sd-line);
  }
  .sec-chap-item {
    flex: 1; display: flex; align-items: center; gap: 10px;
    padding: 10px 14px; border-radius: 6px;
    background: rgba(255, 255, 255, 0.04); border: 1px solid var(--sd-line);
    opacity: 0.56;
  }
  .slide-section-light .sec-chap-item { background: var(--surface); }
  .sec-chap-item.active {
    opacity: 1; border-color: var(--accent);
    background: rgba(var(--accent-rgb), 0.15);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10);
  }
  .sec-chap-num { font-family: var(--font-mono); font-size: 13px; font-weight: 700; color: var(--accent); flex-shrink: 0; }
  .sec-chap-txt { font-size: 14px; font-weight: 600; color: var(--sd-ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

"""

_MEDIA = """  /* Product Screenshot / Architecture Media Showcase Frame */
  .media-frame {
    border-radius: 8px;
    overflow: hidden;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    box-shadow: var(--shadow);
    display: flex;
    flex-direction: column;
  }
  .media-browser {
    border-color: rgba(148, 163, 184, 0.28);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10), 0 14px 34px rgba(7, 11, 20, 0.18);
  }
  .media-chrome {
    height: 34px;
    padding: 0 12px;
    background: var(--hero-bg);
    color: var(--hero-muted);
    border-bottom: 1px solid rgba(255, 255, 255, 0.10);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-shrink: 0;
  }
  .media-dots { display: inline-flex; gap: 6px; align-items: center; }
  .media-dots i { width: 9px; height: 9px; border-radius: 50%; display: inline-block; background: rgba(255, 255, 255, 0.22); }
  .media-dots i:first-child { background: rgba(248, 113, 113, 0.72); }
  .media-dots i:nth-child(2) { background: rgba(251, 191, 36, 0.72); }
  .media-dots i:nth-child(3) { background: rgba(45, 212, 191, 0.72); }
  .media-url {
    font-family: var(--font-mono); font-size: 12.5px; color: var(--hero-muted);
    background: rgba(255, 255, 255, 0.06); border: 1px solid rgba(255, 255, 255, 0.10);
    padding: 2px 12px; border-radius: 4px; max-width: 62%;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .media-status { display: flex; align-items: center; min-width: 44px; justify-content: flex-end; }
  .media-glass {
    padding: 10px;
    background: linear-gradient(180deg, rgba(var(--accent-rgb), 0.08), rgba(255, 255, 255, 0.02));
    border: 1px solid rgba(var(--accent-rgb), 0.32);
    border-radius: 10px;
  }
  .media-viewport {
    background: var(--surface-alt);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }
  .media-glass .media-viewport { border-radius: 6px; }
  .media-viewport img {
    display: block;
    width: 100%;
    height: auto;
    object-fit: contain;
  }
  .media-caption {
    padding: 7px 12px;
    font-size: 13px;
    color: var(--muted);
    background: var(--surface);
    border-top: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }
  .media-glass .media-caption { background: transparent; border-top: none; padding: 8px 4px 2px; }
"""

_DATA_CONTENT = """  .data-hero-light .hero-confidential { color: var(--dh-muted); border-color: var(--dh-line); }
  .dh-top {
    display: flex; justify-content: space-between; align-items: center;
    flex-shrink: 0; font-size:14px; color: var(--dh-muted); letter-spacing: 0.04em;
  }
  .dh-eyebrow {
    font-size:13px; font-weight: 700; letter-spacing: 0.09em;
    text-transform: uppercase; color: var(--accent);
  }
  .dh-body {
    position: relative; flex: 1; min-height: 0;
    display: flex; flex-direction: column; justify-content: center;
    overflow: hidden;
  }
  .dh-watermark {
    position: absolute; right: -18px; top: 44%; transform: translateY(-52%);
    font-family: var(--font-num); font-size:300px; font-weight: 800;
    line-height: 1; letter-spacing: -0.07em; color: var(--dh-watermark);
    white-space: nowrap; pointer-events: none; z-index: 0;
  }
  .dh-kicker, .dh-main, .dh-label, .dh-claim, .dh-support { position: relative; z-index: 1; }
  .dh-kicker { font-size:17px; color: var(--dh-muted); margin-bottom: 4px; }
  .dh-main { display: flex; align-items: baseline; gap: 18px; flex-wrap: wrap; }
  .dh-value {
    font-family: var(--font-num); font-size:142px; font-weight: 750;
    line-height: 1.04; letter-spacing: -0.045em; color: var(--dh-ink);
  }
  .dh-unit { font-size:28px; font-weight: 600; color: var(--accent); }
  .dh-label { font-size:18px; color: var(--dh-muted); margin-top: 2px; }
  .dh-claim {
    margin-top: 16px; font-size:26px; line-height: 1.5; font-weight: 600;
    color: var(--dh-ink); max-width: 1080px; text-wrap: balance;
  }
  .dh-support {
    display: flex; margin-top: 30px; padding-top: 18px;
    border-top: 1px solid var(--dh-line);
  }
  .dh-sup-item { flex: 1; padding: 0 26px; border-right: 1px solid var(--dh-line); }
  .dh-sup-item:first-child { padding-left: 0; }
  .dh-sup-item:last-child { border-right: none; }
  .dh-sup-val { font-family: var(--font-num); font-size:31px; font-weight: 700; color: var(--dh-ink); }
  .dh-sup-label { font-size:14.5px; color: var(--dh-muted); margin-top: 5px; }
  .dh-sup-note { font-size:14px; color: var(--accent); margin-top: 4px; }
  .data-hero .slide-foot { border-top-color: var(--dh-line); color: var(--dh-muted); }
"""

_CONTENT = """  .cover-center { max-width: 920px; margin: auto 0; }
  .cover-title {
    font-size:52px;
    font-weight: 750;
    line-height: 1.24;
    letter-spacing: -0.02em;
    color: var(--hero-ink);
    margin-top: 6px;
    text-wrap: balance;
  }
  .cover-sub {
    margin-top: 18px;
    font-size:20px;
    line-height: 1.58;
    color: var(--hero-muted);
    max-width: 880px;
  }
  .deck-pills { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
  .deck-pill {
    padding: 5px 14px;
    border-radius: 4px;
    background: rgba(255, 255, 255, 0.09);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: var(--hero-ink);
    font-size:14.5px;
  }
  .slide-head {
    border-bottom: 1.5px solid var(--border-strong);
    padding-bottom: 9px;
    flex-shrink: 0;
  }
  .slide-eyebrow {
    font-size:14.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent-ink);
    margin-bottom: 4px;
  }
  .slide-title {
    font-size:33px;
    font-weight: 700;
    line-height: 1.25;
    letter-spacing: -0.015em;
    color: var(--ink);
  }
  .slide-lead { margin-top: 5px; font-size:16px; color: var(--muted); }
  .slide-body {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-evenly;
    min-height: 0;
    padding: 10px 0;
    zoom: var(--stage-zoom, 1);
  }
  .slide[style*="--slide-title-px"] :is(.cover-title, .slide-title, .sec-div-title, .biz-title) {
    font-size: var(--slide-title-px) !important;
  }
  .slide.slide-compact { padding-top: 22px; padding-bottom: 16px; }
  .slide.slide-compact .slide-head { padding-bottom: 6px; }
  .slide.slide-compact .slide-body { padding: 4px 0; }
  .slide.slide-compact :is(.card, .kpi-card) { padding: 10px 13px !important; }
  .slide.slide-compact .bullet-list li { margin-bottom: 4px; line-height: 1.42; }
  [data-hs-preline] { white-space: pre-line !important; }
  [data-split-grid][data-hs-swap="1"] > :first-child { order: 2; }
  [data-split-grid][data-hs-swap="1"] > :last-child { order: 1; }
  [data-split-grid][style*="--hs-split"] { grid-template-columns: var(--hs-split) !important; }
  .slide-foot {
    flex-shrink: 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    font-size:14px;
    color: var(--ink-soft);
  }
  .slide-foot.dark-foot { border-top-color: rgba(255, 255, 255, 0.15); color: var(--hero-muted); }
  .slide-foot .pg { font-family: var(--font-mono); font-weight: 600; color: var(--muted); margin-left: 16px; white-space: nowrap; }
  .step-pill {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 11.5px;
    color: var(--accent-ink);
    background: var(--accent-soft);
    padding: 1px 7px;
    border-radius: 999px;
    margin-right: 8px;
    vertical-align: middle;
  }
  .stage-progress {
    position: absolute;
    left: 0; bottom: 0; height: 2.5px;
    background: var(--accent);
    z-index: 20;
    transition: width 0.26s var(--ease-exec);
  }
"""

_CONTROLS = """  .float-nav {
    position: fixed;
    bottom: 12px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 50;
    display: flex;
    align-items: center;
    gap: 3px;
    background: rgba(11, 21, 36, 0.88);
    border: 1px solid rgba(255, 255, 255, 0.16);
    backdrop-filter: blur(12px);
    padding: 4px 10px;
    border-radius: 999px;
    color: #F1F5F9;
    font-size:13px;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s ease;
  }
  body.ui-awake .float-nav { opacity: 0.95; pointer-events: auto; }
  .float-nav:hover { opacity: 0.98; }
  .float-nav button {
    background: transparent;
    border: none;
    color: #CBD5E1;
    padding: 4px 8px;
    border-radius: 999px;
    font-size:12.5px;
    cursor: pointer;
    font-family: inherit;
  }
  .float-nav button:hover { background: rgba(255, 255, 255, 0.14); color: #FFF; }
  .jump-modal {
    position: fixed;
    inset: 0;
    background: rgba(8, 15, 26, 0.88);
    backdrop-filter: blur(10px);
    z-index: 80;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 36px;
  }
  body.jump-open .jump-modal { display: flex; }
  .jump-grid {
    max-width: 1080px;
    width: 100%;
    max-height: 84vh;
    overflow-y: auto;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
    gap: 11px;
  }
  .jump-card {
    text-align: left;
    background: #132236;
    border: 1px solid #263C57;
    border-radius: 6px;
    padding: 12px 14px;
    color: #F1F5F9;
    cursor: pointer;
    font-family: inherit;
    transition: all 0.16s ease;
  }
  .jump-card:hover, .jump-card.active {
    border-color: var(--accent);
    background: #192E47;
    transform: translateY(-2px);
  }
  .jump-num { font-size:12px; color: #94A3B8; font-family: var(--font-mono); margin-bottom: 4px; }
  .jump-title { font-size:14px; font-weight: 700; line-height: 1.4; }

  /* Stage Blackout Curtain (B / . key) & Shortcut Cheatsheet (? / H key) */
  .blackout-curtain {
    position: fixed;
    inset: 0;
    background: #020408;
    z-index: 90;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.24s var(--ease-exec);
    display: flex;
    align-items: flex-end;
    justify-content: flex-end;
    padding: 20px 28px;
  }
  .blackout-hint {
    font-family: var(--font-mono);
    font-size: 12.5px;
    color: rgba(148, 163, 184, 0.45);
    letter-spacing: 0.06em;
    transition: opacity 0.6s ease;
  }
  body.blackout-on .blackout-curtain { opacity: 1; pointer-events: auto; cursor: none; }
  body.blackout-settled .blackout-hint { opacity: 0; }

  .help-modal {
    position: fixed;
    inset: 0;
    background: rgba(6, 11, 20, 0.84);
    backdrop-filter: blur(10px);
    z-index: 85;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 28px;
  }
  body.help-open .help-modal { display: flex; }
  .help-panel {
    max-width: 680px;
    width: 100%;
    background: #0E1729;
    border: 1px solid #263C5A;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.10), 0 24px 60px rgba(0,0,0,0.55);
    border-radius: 10px;
    padding: 22px 26px;
    color: #F1F5F9;
  }
  .help-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 12px;
    margin-bottom: 14px;
    border-bottom: 1px solid #1E2E4A;
  }
  .help-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px 22px;
    font-size: 13.5px;
  }
  .help-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 5px 0; border-bottom: 1px dashed rgba(148,163,184,0.15); }
  .help-kbd { font-family: var(--font-mono); font-size: 12px; font-weight: 700; color: #7DD3FC; background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.3); padding: 2px 8px; border-radius: 4px; white-space: nowrap; }

  @media print {
    html, body {
      width: 1280px !important;
      height: auto !important;
      overflow: visible !important;
      background: var(--bg) !important;
    }
    .deck-viewport { display: block !important; padding: 0 !important; height: auto !important; }
    .deck-stage {
      width: 1280px !important;
      height: auto !important;
      transform: none !important;
      box-shadow: none !important;
    }
    .slide {
      position: relative !important;
      width: 1280px !important;
      height: 720px !important;
      opacity: 1 !important;
      transform: none !important;
      pointer-events: auto !important;
      page-break-after: always !important;
      break-after: page !important;
    }
    .slide:last-child { page-break-after: auto !important; break-after: auto !important; }
    .float-nav, .stage-progress, .jump-modal, .blackout-curtain, .help-modal, .step-pill { display: none !important; }
  }
"""
