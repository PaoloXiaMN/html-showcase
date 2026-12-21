"""Slide stage styles, navigation and presenter interaction."""


from ..projection import STAGE_CSS
from . import navigator, live


def render_stage(slide_els, jump_items, notes_json, times_json, presenter_html_json, target_sec, total, start_view="slides"):
    return f"""
<style>
  html, body {{
    width: 100%;
    height: 100%;
    background: #121720;
    overflow: hidden;
  }}
  .deck-viewport {{
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .deck-stage {{
    width: 1280px;
    height: 720px;
    flex-shrink: 0;
    position: relative;
    background: var(--bg);
    box-shadow: 0 28px 80px rgba(0, 0, 0, 0.55);
    transform-origin: center center;
  }}
  .slide {{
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
  }}
  html.static-export .slide {{ transition: none !important; }}
  .slide.active {{
    opacity: 1;
    transform: translateX(0);
    pointer-events: auto;
  }}
  .slide-dark {{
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
  }}
  .slide-dark::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, var(--accent), var(--secondary));
  }}
  .cover-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size:14px;
    color: var(--hero-muted);
    letter-spacing: 0.04em;
  }}
  .cover-brand {{ display: flex; align-items: center; gap: 14px; }}
  .cover-logo {{ height: 30px; width: auto; max-width: 170px; object-fit: contain; flex-shrink: 0; }}

  /* Full-bleed data slide */
  .data-hero {{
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
  }}
  .data-hero::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, var(--accent), var(--secondary));
  }}
  .data-hero.data-hero-light {{
    --dh-bg: var(--bg);
    --dh-ink: var(--ink);
    --dh-muted: var(--muted);
    --dh-line: var(--border-strong);
    --dh-watermark: rgba(15, 33, 58, 0.035);
    background-image: radial-gradient(640px 320px at 88% 12%, rgba(var(--accent-rgb), 0.07), transparent 65%);
    background-size: 100% 100%;
  }}

  /* Chapter / Section Divider Slide */
  .slide-section {{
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
  }}
  .slide-section::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, var(--accent), var(--secondary));
  }}
  .slide-section.slide-section-light {{
    --sd-bg: var(--bg);
    --sd-ink: var(--ink);
    --sd-muted: var(--muted);
    --sd-line: var(--border-strong);
    background-image: radial-gradient(640px 320px at 86% 18%, rgba(var(--accent-rgb), 0.08), transparent 65%);
    background-size: 100% 100%;
  }}
  .slide-section-light .hero-confidential {{ color: var(--sd-muted); border-color: var(--sd-line); }}
  .sec-div-body {{
    position: relative; flex: 1; min-height: 0;
    display: flex; flex-direction: column; justify-content: center;
    overflow: hidden;
  }}
  .sec-div-watermark {{
    position: absolute; right: 8px; top: 44%; transform: translateY(-52%);
    font-family: var(--font-mono); font-size: 280px; font-weight: 800;
    line-height: 1; letter-spacing: -0.06em; color: rgba(255, 255, 255, 0.045);
    pointer-events: none; z-index: 0;
  }}
  .slide-section-light .sec-div-watermark {{ color: rgba(15, 33, 58, 0.045); }}
  .sec-div-kicker, .sec-div-title, .sec-div-sub, .sec-chapters {{ position: relative; z-index: 1; }}
  .sec-div-kicker {{
    display: inline-flex; align-items: center; gap: 12px;
    font-family: var(--font-mono); font-size: 14px; font-weight: 700;
    letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent);
    margin-bottom: 14px;
  }}
  .sec-div-bar {{ width: 38px; height: 3px; border-radius: 2px; background: var(--accent); display: inline-block; }}
  .sec-div-title {{
    font-size: 46px; font-weight: 750; line-height: 1.24; letter-spacing: -0.02em;
    color: var(--sd-ink); max-width: 960px; text-wrap: balance;
  }}
  .sec-div-sub {{
    margin-top: 16px; font-size: 19px; line-height: 1.58;
    color: var(--sd-muted); max-width: 860px;
  }}
  .sec-chapters {{
    display: flex; gap: 12px; margin-top: 36px; padding-top: 20px;
    border-top: 1px solid var(--sd-line);
  }}
  .sec-chap-item {{
    flex: 1; display: flex; align-items: center; gap: 10px;
    padding: 10px 14px; border-radius: 6px;
    background: rgba(255, 255, 255, 0.04); border: 1px solid var(--sd-line);
    opacity: 0.56;
  }}
  .slide-section-light .sec-chap-item {{ background: var(--surface); }}
  .sec-chap-item.active {{
    opacity: 1; border-color: var(--accent);
    background: rgba(var(--accent-rgb), 0.15);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10);
  }}
  .sec-chap-num {{ font-family: var(--font-mono); font-size: 13px; font-weight: 700; color: var(--accent); flex-shrink: 0; }}
  .sec-chap-txt {{ font-size: 14px; font-weight: 600; color: var(--sd-ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

  /* Product Screenshot / Architecture Media Showcase Frame */
  .media-frame {{
    border-radius: 8px;
    overflow: hidden;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    box-shadow: var(--shadow);
    display: flex;
    flex-direction: column;
  }}
  .media-browser {{
    border-color: rgba(148, 163, 184, 0.28);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10), 0 14px 34px rgba(7, 11, 20, 0.18);
  }}
  .media-chrome {{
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
  }}
  .media-dots {{ display: inline-flex; gap: 6px; align-items: center; }}
  .media-dots i {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; background: rgba(255, 255, 255, 0.22); }}
  .media-dots i:first-child {{ background: rgba(248, 113, 113, 0.72); }}
  .media-dots i:nth-child(2) {{ background: rgba(251, 191, 36, 0.72); }}
  .media-dots i:nth-child(3) {{ background: rgba(45, 212, 191, 0.72); }}
  .media-url {{
    font-family: var(--font-mono); font-size: 12.5px; color: var(--hero-muted);
    background: rgba(255, 255, 255, 0.06); border: 1px solid rgba(255, 255, 255, 0.10);
    padding: 2px 12px; border-radius: 4px; max-width: 62%;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .media-status {{ display: flex; align-items: center; min-width: 44px; justify-content: flex-end; }}
  .media-glass {{
    padding: 10px;
    background: linear-gradient(180deg, rgba(var(--accent-rgb), 0.08), rgba(255, 255, 255, 0.02));
    border: 1px solid rgba(var(--accent-rgb), 0.32);
    border-radius: 10px;
  }}
  .media-viewport {{
    background: var(--surface-alt);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }}
  .media-glass .media-viewport {{ border-radius: 6px; }}
  .media-viewport img {{
    display: block;
    width: 100%;
    height: auto;
    object-fit: contain;
  }}
  .media-caption {{
    padding: 7px 12px;
    font-size: 13px;
    color: var(--muted);
    background: var(--surface);
    border-top: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }}
  .media-glass .media-caption {{ background: transparent; border-top: none; padding: 8px 4px 2px; }}
  .data-hero-light .hero-confidential {{ color: var(--dh-muted); border-color: var(--dh-line); }}
  .dh-top {{
    display: flex; justify-content: space-between; align-items: center;
    flex-shrink: 0; font-size:14px; color: var(--dh-muted); letter-spacing: 0.04em;
  }}
  .dh-eyebrow {{
    font-size:13px; font-weight: 700; letter-spacing: 0.09em;
    text-transform: uppercase; color: var(--accent);
  }}
  .dh-body {{
    position: relative; flex: 1; min-height: 0;
    display: flex; flex-direction: column; justify-content: center;
    overflow: hidden;
  }}
  .dh-watermark {{
    position: absolute; right: -18px; top: 44%; transform: translateY(-52%);
    font-family: var(--font-num); font-size:300px; font-weight: 800;
    line-height: 1; letter-spacing: -0.07em; color: var(--dh-watermark);
    white-space: nowrap; pointer-events: none; z-index: 0;
  }}
  .dh-kicker, .dh-main, .dh-label, .dh-claim, .dh-support {{ position: relative; z-index: 1; }}
  .dh-kicker {{ font-size:17px; color: var(--dh-muted); margin-bottom: 4px; }}
  .dh-main {{ display: flex; align-items: baseline; gap: 18px; flex-wrap: wrap; }}
  .dh-value {{
    font-family: var(--font-num); font-size:142px; font-weight: 750;
    line-height: 1.04; letter-spacing: -0.045em; color: var(--dh-ink);
  }}
  .dh-unit {{ font-size:28px; font-weight: 600; color: var(--accent); }}
  .dh-label {{ font-size:18px; color: var(--dh-muted); margin-top: 2px; }}
  .dh-claim {{
    margin-top: 16px; font-size:26px; line-height: 1.5; font-weight: 600;
    color: var(--dh-ink); max-width: 1080px; text-wrap: balance;
  }}
  .dh-support {{
    display: flex; margin-top: 30px; padding-top: 18px;
    border-top: 1px solid var(--dh-line);
  }}
  .dh-sup-item {{ flex: 1; padding: 0 26px; border-right: 1px solid var(--dh-line); }}
  .dh-sup-item:first-child {{ padding-left: 0; }}
  .dh-sup-item:last-child {{ border-right: none; }}
  .dh-sup-val {{ font-family: var(--font-num); font-size:31px; font-weight: 700; color: var(--dh-ink); }}
  .dh-sup-label {{ font-size:14.5px; color: var(--dh-muted); margin-top: 5px; }}
  .dh-sup-note {{ font-size:14px; color: var(--accent); margin-top: 4px; }}
  .data-hero .slide-foot {{ border-top-color: var(--dh-line); color: var(--dh-muted); }}
  .cover-center {{ max-width: 920px; margin: auto 0; }}
  .cover-title {{
    font-size:52px;
    font-weight: 750;
    line-height: 1.24;
    letter-spacing: -0.02em;
    color: var(--hero-ink);
    margin-top: 6px;
    text-wrap: balance;
  }}
  .cover-sub {{
    margin-top: 18px;
    font-size:20px;
    line-height: 1.58;
    color: var(--hero-muted);
    max-width: 880px;
  }}
  .deck-pills {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }}
  .deck-pill {{
    padding: 5px 14px;
    border-radius: 4px;
    background: rgba(255, 255, 255, 0.09);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: var(--hero-ink);
    font-size:14.5px;
  }}
  .slide-head {{
    border-bottom: 1.5px solid var(--border-strong);
    padding-bottom: 9px;
    flex-shrink: 0;
  }}
  .slide-eyebrow {{
    font-size:14.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent-ink);
    margin-bottom: 4px;
  }}
  .slide-title {{
    font-size:33px;
    font-weight: 700;
    line-height: 1.25;
    letter-spacing: -0.015em;
    color: var(--ink);
  }}
  .slide-lead {{ margin-top: 5px; font-size:16px; color: var(--muted); }}
  .slide-body {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-evenly;
    min-height: 0;
    padding: 10px 0;
    zoom: var(--stage-zoom, 1);
  }}
  .slide-foot {{
    flex-shrink: 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    font-size:14px;
    color: var(--ink-soft);
  }}
  .slide-foot.dark-foot {{ border-top-color: rgba(255, 255, 255, 0.15); color: var(--hero-muted); }}
  .slide-foot .pg {{ font-family: var(--font-mono); font-weight: 600; color: var(--muted); margin-left: 16px; white-space: nowrap; }}
  .step-pill {{
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 11.5px;
    color: var(--accent-ink);
    background: var(--accent-soft);
    padding: 1px 7px;
    border-radius: 999px;
    margin-right: 8px;
    vertical-align: middle;
  }}
  .stage-progress {{
    position: absolute;
    left: 0; bottom: 0; height: 2.5px;
    background: var(--accent);
    z-index: 20;
    transition: width 0.26s var(--ease-exec);
  }}
  .float-nav {{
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
  }}
  body.ui-awake .float-nav {{ opacity: 0.95; pointer-events: auto; }}
  .float-nav:hover {{ opacity: 0.98; }}
  .float-nav button {{
    background: transparent;
    border: none;
    color: #CBD5E1;
    padding: 4px 8px;
    border-radius: 999px;
    font-size:12.5px;
    cursor: pointer;
    font-family: inherit;
  }}
  .float-nav button:hover {{ background: rgba(255, 255, 255, 0.14); color: #FFF; }}
  .jump-modal {{
    position: fixed;
    inset: 0;
    background: rgba(8, 15, 26, 0.88);
    backdrop-filter: blur(10px);
    z-index: 80;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 36px;
  }}
  body.jump-open .jump-modal {{ display: flex; }}
  .jump-grid {{
    max-width: 1080px;
    width: 100%;
    max-height: 84vh;
    overflow-y: auto;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
    gap: 11px;
  }}
  .jump-card {{
    text-align: left;
    background: #132236;
    border: 1px solid #263C57;
    border-radius: 6px;
    padding: 12px 14px;
    color: #F1F5F9;
    cursor: pointer;
    font-family: inherit;
    transition: all 0.16s ease;
  }}
  .jump-card:hover, .jump-card.active {{
    border-color: var(--accent);
    background: #192E47;
    transform: translateY(-2px);
  }}
  .jump-num {{ font-size:12px; color: #94A3B8; font-family: var(--font-mono); margin-bottom: 4px; }}
  .jump-title {{ font-size:14px; font-weight: 700; line-height: 1.4; }}

  /* Stage Blackout Curtain (B / . key) & Shortcut Cheatsheet (? / H key) */
  .blackout-curtain {{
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
  }}
  .blackout-hint {{
    font-family: var(--font-mono);
    font-size: 12.5px;
    color: rgba(148, 163, 184, 0.45);
    letter-spacing: 0.06em;
    transition: opacity 0.6s ease;
  }}
  body.blackout-on .blackout-curtain {{ opacity: 1; pointer-events: auto; cursor: none; }}
  body.blackout-settled .blackout-hint {{ opacity: 0; }}

  .help-modal {{
    position: fixed;
    inset: 0;
    background: rgba(6, 11, 20, 0.84);
    backdrop-filter: blur(10px);
    z-index: 85;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 28px;
  }}
  body.help-open .help-modal {{ display: flex; }}
  .help-panel {{
    max-width: 680px;
    width: 100%;
    background: #0E1729;
    border: 1px solid #263C5A;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.10), 0 24px 60px rgba(0,0,0,0.55);
    border-radius: 10px;
    padding: 22px 26px;
    color: #F1F5F9;
  }}
  .help-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 12px;
    margin-bottom: 14px;
    border-bottom: 1px solid #1E2E4A;
  }}
  .help-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px 22px;
    font-size: 13.5px;
  }}
  .help-row {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 5px 0; border-bottom: 1px dashed rgba(148,163,184,0.15); }}
  .help-kbd {{ font-family: var(--font-mono); font-size: 12px; font-weight: 700; color: #7DD3FC; background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.3); padding: 2px 8px; border-radius: 4px; white-space: nowrap; }}

  @media print {{
    html, body {{
      width: 1280px !important;
      height: auto !important;
      overflow: visible !important;
      background: var(--bg) !important;
    }}
    .deck-viewport {{ display: block !important; padding: 0 !important; height: auto !important; }}
    .deck-stage {{
      width: 1280px !important;
      height: auto !important;
      transform: none !important;
      box-shadow: none !important;
    }}
    .slide {{
      position: relative !important;
      width: 1280px !important;
      height: 720px !important;
      opacity: 1 !important;
      transform: none !important;
      pointer-events: auto !important;
      page-break-after: always !important;
      break-after: page !important;
    }}
    .slide:last-child {{ page-break-after: auto !important; break-after: auto !important; }}
    .float-nav, .stage-progress, .jump-modal, .blackout-curtain, .help-modal, .step-pill {{ display: none !important; }}
  }}
{STAGE_CSS}
{navigator.CSS}
{live.CSS}
</style>
<div class="deck-viewport">
  <div class="deck-stage" id="deckStage">
    {"".join(slide_els)}
    <div class="stage-progress no-print" id="stageProgress"></div>
  </div>
</div>
{live.CONTROLS}
<nav class="float-nav no-print">
  <button type="button" onclick="deckGo(-1)" title="上一页 (←)">←</button>
  <button type="button" id="deckPager" onclick="toggleJump()" title="点击或按 G/O 打开目录" style="font-family:var(--font-num);font-weight:700;">01 / {total:02d}</button>
  <button type="button" onclick="deckGo(1)" title="下一页 (→ / Space)">→</button>
  <button type="button" id="readToggle" title="连续阅读 V">阅读 V</button>
  <button type="button" id="inkToggle" title="临时批注 P">画笔 P</button>
  <button type="button" onclick="toggleJump(true)">总览 T</button>
  <button type="button" onclick="toggleJump()">搜索与目录 O</button>
  <button type="button" onclick="window.execReplayMotion && window.execReplayMotion(document.querySelector('.slide.active'))">动效 R</button>
  <button type="button" onclick="document.body.classList.toggle('laser-on')">激光 L</button>
  <button type="button" onclick="togglePresenter()" title="在独立窗口打开演讲者视图 (N)">演讲者视图 N</button>
  <button type="button" onclick="toggleBlackout()" title="一键黑屏控场 (B 或翻页笔 .)">黑屏 B</button>
  <button type="button" onclick="toggleFull()">全屏 F</button>
  <button type="button" id="deckTimer" onclick="toggleTimer()" title="单击计时 · 双击归零" style="font-family:var(--font-mono);">00:00</button>
  <button type="button" onclick="window.print()">PDF</button>
  <button type="button" onclick="toggleHelp()" title="快捷键速查 (?)">?</button>
</nav>
<div class="blackout-curtain no-print" id="deckBlackout" onclick="toggleBlackout()">
  <span class="blackout-hint">STAGE BLACKOUT · 按 B / . 或单击恢复画面</span>
</div>
<div class="help-modal no-print" id="helpModal" onclick="if(event.target===this)toggleHelp()">
  <div class="help-panel">
    <div class="help-head">
      <div>
        <div style="font-family:var(--font-mono);font-size:11.5px;color:#38BDF8;letter-spacing:0.08em;font-weight:700;">KEYNOTE CONTROLS</div>
        <div style="font-size:17px;font-weight:700;margin-top:2px;">现场讲演控场快捷键</div>
      </div>
      <button type="button" onclick="toggleHelp()" style="background:transparent;border:1px solid #2E466D;color:#CBD5E1;border-radius:4px;padding:3px 10px;cursor:pointer;font-size:12.5px;">Esc 关闭</button>
    </div>
    <div class="help-grid">
      <div class="help-row"><span>连续阅读 / 放映</span><span class="help-kbd">V</span></div>
      <div class="help-row"><span>画笔 / 完成批注</span><span class="help-kbd">P</span></div>
      <div class="help-row"><span>下一步 / 下一页</span><span class="help-kbd">→ / Space / PgDn</span></div>
      <div class="help-row"><span>上一步 / 上一页</span><span class="help-kbd">← / PgUp</span></div>
      <div class="help-row"><span>独立演讲者控台</span><span class="help-kbd">N</span></div>
      <div class="help-row"><span>全稿缩略图</span><span class="help-kbd">T</span></div>
      <div class="help-row"><span>搜索正文 / 按页码跳转</span><span class="help-kbd">O · G · /</span></div>
      <div class="help-row"><span>一键黑屏控场（兼容翻页笔）</span><span class="help-kbd">B / .</span></div>
      <div class="help-row"><span>现场红色激光笔</span><span class="help-kbd">L</span></div>
      <div class="help-row"><span>点击模块聚光高亮 / 恢复</span><span class="help-kbd">Click / Esc</span></div>
      <div class="help-row"><span>重播当页入场动效</span><span class="help-kbd">R</span></div>
      <div class="help-row"><span>沉浸式全屏投屏</span><span class="help-kbd">F</span></div>
      <div class="help-row"><span>互动自测勾选 / 重置</span><span class="help-kbd">1–9 / 0</span></div>
    </div>
  </div>
</div>
<div class="jump-modal no-print" id="jumpModal" role="dialog" aria-modal="true" aria-label="搜索与目录" onclick="if(event.target===this)toggleJump()">
  {navigator.PANEL.format(items="".join(jump_items))}
</div>
<script>
(function() {{
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var jumpCards = Array.prototype.slice.call(document.querySelectorAll('.jump-card'));
  var notes = {notes_json};
  var times = {times_json};
  var cur = 0;
  var stage = document.getElementById('deckStage');
  var pager = document.getElementById('deckPager');
  var prog = document.getElementById('stageProgress');
  var deckCss = Array.prototype.map.call(document.querySelectorAll('style'), function(s) {{ return s.textContent; }}).join('\\n');

  /* Per-tab isolated BroadcastChannel so multiple open decks never cross-talk */
  var sessionId = 'hs-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 8);
  var channelName = 'html-showcase-presenter-' + sessionId;
  var presenterWin = null;
  var presenterHTML = {presenter_html_json};
  var isStaticMode = !!(navigator.webdriver || /[?&](export|static)=1/.test(location.search));
  var bc = null;
  try {{ bc = ('BroadcastChannel' in window) ? new BroadcastChannel(channelName) : null; }} catch (e) {{}}

  /* Progressive Step-Build Registry (active only in live interactive presentation) */
  function collectSlideSteps(sl) {{
    if (isStaticMode || sl.getAttribute('data-step-reveal') !== '1') return [];
    var explicit = Array.prototype.slice.call(sl.querySelectorAll('[data-step]'));
    if (explicit.length > 1) return explicit;
    var body = sl.querySelector('.slide-body, .dh-body');
    if (!body) return [];
    var raw = Array.prototype.slice.call(
      body.querySelectorAll('.kpi-card, .spot-item, .card, .media-frame, .table-wrap, .tldr, .dh-sup-item')
    );
    var filtered = raw.filter(function(el) {{
      if (el.classList.contains('card') && el.querySelector('.card, .spot-item, .media-frame')) return false;
      return true;
    }});
    filtered.forEach(function(el) {{ el.classList.add('step-fragment'); }});
    return filtered.length > 1 ? filtered : [];
  }}
  var slideSteps = slides.map(collectSlideSteps);
  var curStep = 0;

  function applyStepVisibility(slIdx) {{
    var steps = slideSteps[slIdx] || [];
    var sl = slides[slIdx];
    var pgEl = sl ? sl.querySelector('.pg') : null;
    if (!steps.length) {{
      if (pgEl) {{
        var oldP = pgEl.querySelector('.step-pill');
        if (oldP) oldP.remove();
      }}
      return;
    }}
    steps.forEach(function(el, i) {{
      el.classList.toggle('step-hidden', i >= curStep);
    }});
    if (pgEl && !isStaticMode) {{
      var pill = pgEl.querySelector('.step-pill');
      if (!pill) {{
        pill = document.createElement('span');
        pill.className = 'step-pill no-print';
        pgEl.insertBefore(pill, pgEl.firstChild);
      }}
      pill.textContent = curStep + '/' + steps.length;
    }}
  }}

  function slideTitleOf(sl) {{
    if (!sl) return '';
    var t = sl.querySelector('.cover-title, .slide-title, .sec-div-title, .dh-kicker, .dh-claim');
    return t ? t.textContent.trim() : '';
  }}
  var agenda = slides.map(function(sl, i) {{
    var t = slideTitleOf(sl);
    var e = sl.querySelector('.slide-eyebrow, .dh-eyebrow, .sec-div-kicker');
    return {{ idx: i, title: t || ('第 ' + (i + 1) + ' 页'), eyebrow: e ? e.textContent.trim() : '' }};
  }});

  function slidePoints(sl) {{
    var out = [];
    sl.querySelectorAll('.bullet-list li').forEach(function(li) {{
      var t = li.textContent.trim(); if (t) out.push(t);
    }});
    if (!out.length) {{
      sl.querySelectorAll('.card-title, .dh-claim, .sec-div-sub').forEach(function(el) {{
        var t = el.textContent.trim(); if (t) out.push(t);
      }});
    }}
    return out.slice(0, 6);
  }}
  var seenPresenterIds = [];
  function handlePresenterMessage(e) {{
    var d = e && e.data;
    if (!d) return;
    if (d.__hsMsgId) {{
      if (seenPresenterIds.indexOf(d.__hsMsgId) !== -1) return;
      seenPresenterIds.push(d.__hsMsgId);
      if (seenPresenterIds.length > 60) seenPresenterIds.shift();
    }}
    if (d.type === 'presenter-ready') {{ pushPresenter(); return; }}
    if (d.type === 'presenter-closed') {{ presenterWin = null; return; }}
    if (d.type === 'laser' || d.type === 'laser-off') {{
      var lz = document.getElementById('execLaser');
      if (!lz) return;
      if (d.type === 'laser-off') {{ document.body.classList.remove('laser-on'); return; }}
      var lr = stage.getBoundingClientRect();
      document.body.classList.add('laser-on');
      lz.style.left = (lr.left + d.x * lr.width) + 'px';
      lz.style.top = (lr.top + d.y * lr.height) + 'px';
      return;
    }}
    if (d.type === 'spot') {{
      var sr = stage.getBoundingClientRect();
      var hit = document.elementFromPoint(sr.left + d.x * sr.width, sr.top + d.y * sr.height);
      var sp = hit && hit.closest ? hit.closest('[data-spotlight]') : null;
      if (!sp) {{
        document.body.classList.remove('has-spotlight');
        document.querySelectorAll('.is-spotlighted').forEach(function(x) {{ x.classList.remove('is-spotlighted'); }});
        return;
      }}
      var wasOn = sp.classList.contains('is-spotlighted');
      document.querySelectorAll('.is-spotlighted').forEach(function(x) {{ x.classList.remove('is-spotlighted'); }});
      if (wasOn) document.body.classList.remove('has-spotlight');
      else {{ document.body.classList.add('has-spotlight'); sp.classList.add('is-spotlighted'); }}
      return;
    }}
    if (d.type !== 'control') return;
    if (d.action === 'next') window.deckGo(1);
    else if (d.action === 'prev') window.deckGo(-1);
    else if (d.action === 'jump') window.deckJump(d.idx);
    else if (d.action === 'timer') window.toggleTimer();
    else if (d.action === 'blackout') window.toggleBlackout();
    else if (d.action === 'reset') {{ window.resetTimer(); }}
  }}
  window.addEventListener('message', handlePresenterMessage);
  if (bc) bc.onmessage = handlePresenterMessage;

  function presenterPayload() {{
    var sl = slides[cur];
    var tEl = sl.querySelector('.cover-title, .slide-title, .sec-div-title');
    var eEl = sl.querySelector('.slide-eyebrow, .dh-eyebrow, .sec-div-kicker');
    var nx = slides[cur + 1];
    var steps = slideSteps[cur] || [];
    return {{
      type: 'state', cur: cur, total: slides.length,
      title: slideTitleOf(sl) || (tEl ? tEl.textContent.trim() : ''),
      eyebrow: eEl ? eEl.textContent.trim() : '',
      notes: notes[cur] || '', time: times[cur] || '',
      nextTitle: slideTitleOf(nx),
      hasNext: !!nx,
      nextNotes: nx ? (notes[cur + 1] || '') : '',
      nextSlideHTML: nx ? nx.outerHTML : '',
      points: slidePoints(sl), agenda: agenda,
      sec: sec, running: running,
      slideSec: Math.max(0, sec - slideStartSec),
      targetSec: targetSec,
      stepCur: curStep, stepTotal: steps.length,
      blackout: document.body.classList.contains('blackout-on'),
      slideHTML: sl.outerHTML, css: deckCss
    }};
  }}
  var pushSeq = 0;
  function pushPresenter(payload) {{
    var d = payload || presenterPayload();
    d.__hsMsgId = 'deck:' + (++pushSeq);
    try {{ if (bc) bc.postMessage(d); }} catch (e) {{}}
    try {{ if (presenterWin && !presenterWin.closed) presenterWin.postMessage(d, '*'); }} catch (e) {{}}
  }}
  window.togglePresenter = function() {{
    if (presenterWin && !presenterWin.closed) {{ presenterWin.close(); presenterWin = null; return; }}
    presenterWin = window.open('', channelName, 'width=760,height=900,menubar=no,toolbar=no');
    if (!presenterWin) return;
    try {{
      presenterWin.__HS_CHANNEL_NAME = channelName;
      presenterWin.document.open();
      presenterWin.document.write(presenterHTML);
      presenterWin.document.close();
    }} catch (e) {{}}
    setTimeout(pushPresenter, 260);
  }};

  function fitStage() {{
    var vw = Math.max(window.innerWidth, 320);
    var vh = Math.max(window.innerHeight, 240);
    var scale = Math.min(vw / 1280, vh / 720);
    stage.style.transform = 'scale(' + scale.toFixed(4) + ')';
  }}

  function initStepCountFor(idx, enterFromBack) {{
    var steps = slideSteps[idx] || [];
    if (!steps.length) return 0;
    if (enterFromBack) return steps.length;
    var initAttr = parseInt(slides[idx].getAttribute('data-step-initial') || '1', 10);
    if (isNaN(initAttr)) initAttr = 1;
    return Math.max(0, Math.min(steps.length, initAttr));
  }}

  function render(triggerMotion, enterFromBack) {{
    slides.forEach(function(el, i) {{ el.classList.toggle('active', i === cur); }});
    jumpCards.forEach(function(el, i) {{ el.classList.toggle('active', i === cur); }});
    redrawInk();
    updateReadPage();
    curStep = initStepCountFor(cur, !!enterFromBack);
    applyStepVisibility(cur);
    var p = (cur + 1 < 10 ? '0' : '') + (cur + 1) + ' / ' + (slides.length < 10 ? '0' : '') + slides.length;
    pager.textContent = p;
    prog.style.width = (((cur + 1) / slides.length) * 100).toFixed(1) + '%';
    document.body.classList.remove('has-spotlight');
    slideStartSec = sec;
    if (history.replaceState) history.replaceState(null, '', '#' + (cur + 1));
    if (triggerMotion && window.execReplayMotion) {{
      window.execReplayMotion(slides[cur]);
      applyStepVisibility(cur);
    }}
    pushPresenter();
  }}

  var blackoutTimer = null;
  window.toggleBlackout = function(forceState) {{
    var on = (typeof forceState === 'boolean') ? forceState : !document.body.classList.contains('blackout-on');
    document.body.classList.toggle('blackout-on', on);
    document.body.classList.remove('blackout-settled');
    clearTimeout(blackoutTimer);
    if (on) {{
      blackoutTimer = setTimeout(function() {{ document.body.classList.add('blackout-settled'); }}, 1800);
    }}
    pushPresenter();
  }};

  window.toggleHelp = function() {{
    document.body.classList.toggle('help-open');
  }};

  window.deckGo = function(delta) {{
    if (document.body.classList.contains('blackout-on')) {{
      window.toggleBlackout(false);
      return;
    }}
    if (reading) {{ window.deckJump(cur + delta); return; }}
    var steps = slideSteps[cur] || [];
    if (delta > 0 && steps.length && curStep < steps.length) {{
      curStep++;
      applyStepVisibility(cur);
      pushPresenter();
      return;
    }}
    if (delta < 0 && steps.length) {{
      var minStep = Math.max(0, parseInt(slides[cur].getAttribute('data-step-initial') || '1', 10) || 0);
      if (curStep > minStep) {{
        curStep--;
        applyStepVisibility(cur);
        pushPresenter();
        return;
      }}
    }}
    var next = Math.max(0, Math.min(slides.length - 1, cur + delta));
    if (next !== cur) {{ cur = next; render(true, delta < 0); }}
  }};

  window.deckJump = function(idx) {{
    cur = Math.max(0, Math.min(slides.length - 1, idx));
    if (document.body.classList.contains('jump-open')) hideNavigator();
    document.body.classList.remove('blackout-on', 'help-open');
    render(!reading, false);
    alignReader();
  }};

  {navigator.SCRIPT}
  {live.SCRIPT}
  window.toggleFull = function() {{
    if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(function(){{}});
    else document.exitFullscreen().catch(function(){{}});
  }};

  var sec = 0, running = false, iv = null;
  var timerBase = 0, secAtStart = 0, slideStartSec = 0;
  var targetSec = {target_sec};
  var timerBtn = document.getElementById('deckTimer');
  function tickPayload() {{ return {{ type: 'tick', sec: sec, running: running, slideSec: Math.max(0, sec - slideStartSec), targetSec: targetSec }}; }}
  function paintTimer() {{
    var m = (Math.floor(sec / 60) < 10 ? '0' : '') + Math.floor(sec / 60);
    var s = (sec % 60 < 10 ? '0' : '') + (sec % 60);
    timerBtn.textContent = m + ':' + s;
    timerBtn.style.color = sec >= targetSec ? '#FBBF24' : '';
    pushPresenter(tickPayload());
  }}
  function tickTimer() {{
    var s = secAtStart + Math.floor((Date.now() - timerBase) / 1000);
    if (s !== sec) {{ sec = s; paintTimer(); }}
  }}
  window.toggleTimer = function() {{
    if (running) {{ clearInterval(iv); iv = null; running = false; }}
    else {{ running = true; secAtStart = sec; timerBase = Date.now(); iv = setInterval(tickTimer, 250); }}
    pushPresenter(tickPayload());
  }};
  window.resetTimer = function() {{
    clearInterval(iv); iv = null; running = false; sec = 0; secAtStart = 0; slideStartSec = 0; paintTimer();
  }};
  if (timerBtn) {{
    timerBtn.addEventListener('dblclick', function() {{ window.resetTimer(); }});
  }}

  window.addEventListener('resize', fitStage);

  /* Floating toolbar: hidden from the audience, wakes on pointer movement */
  var uiTimer = null;
  function wakeUI() {{
    document.body.classList.add('ui-awake');
    clearTimeout(uiTimer);
    uiTimer = setTimeout(function() {{ document.body.classList.remove('ui-awake'); }}, 2200);
  }}
  window.addEventListener('mousemove', wakeUI, {{ passive: true }});
  window.addEventListener('touchstart', wakeUI, {{ passive: true }});

  window.addEventListener('keydown', function(e) {{
    if (e.isComposing || e.keyCode === 229 || e.altKey || e.target.matches?.('input,textarea,select,[contenteditable]')) return;
    if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === 'f') {{
      e.preventDefault(); window.toggleJump(); return;
    }}
    if (e.metaKey || e.ctrlKey) return;
    if (e.key === 'Escape') {{
      document.body.classList.remove('jump-open', 'help-open');
      if (document.body.classList.contains('blackout-on')) window.toggleBlackout(false);
      return;
    }}
    if (e.key === '?' || e.key === 'h' || e.key === 'H') {{ window.toggleHelp(); return; }}
    if (document.body.classList.contains('jump-open') || document.body.classList.contains('help-open')) return;
    if (e.key === 'b' || e.key === 'B' || e.key === '.') {{ window.toggleBlackout(); return; }}
    if (!e.metaKey && !e.ctrlKey && e.key.toLowerCase() === 't') {{ e.preventDefault(); window.toggleJump(true); return; }}
    if (e.key === 'g' || e.key === 'G' || e.key === 'o' || e.key === 'O' || e.key === '/') {{ e.preventDefault(); window.toggleJump(); }}
    else if (e.key === 'f' || e.key === 'F') {{ window.toggleFull(); }}
    else if (e.key === 'Home') {{ window.deckJump(0); }}
    else if (e.key === 'End') {{ window.deckJump(slides.length - 1); }}
    else if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ' || e.key === 'Enter') {{ e.preventDefault(); window.deckGo(1); }}
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{ e.preventDefault(); window.deckGo(-1); }}
    else if (e.key === 'n' || e.key === 'N') {{ window.togglePresenter(); }}
  }});

  var initH = parseInt(location.hash.slice(1), 10);
  if (initH >= 1 && initH <= slides.length) cur = initH - 1;

  fitStage();
  render(false);
  var initialView = new URLSearchParams(location.search).get('view') || '{start_view if start_view in ("scroll","mobile") else "slides"}';
  if (!isStaticMode && (initialView === 'scroll' || (initialView === 'mobile' && innerWidth <= 760))) toggleReading();
}})();
</script>
"""
