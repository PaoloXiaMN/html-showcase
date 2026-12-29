"""Zero-dependency headless Chrome/Edge exporter, visual layout auditor, and brand color extractor."""

import base64
import colorsys
import json
import mimetypes
import os
import platform
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .themes import _hex_to_rgb, _normalize_hex, format_design_md, synthesize_brand_theme

VIEWPORT_PRESETS: Dict[str, Tuple[int, int]] = {
    "desktop": (1200, 1600),
    "mobile": (520, 1800),
    "slide": (1280, 720),
    "card": (820, 1200),
}

_DOC_HEIGHT_RE = re.compile(r'data-doc-height="(\d+)"')
_SLIDE_SECTION_RE = re.compile(r'<section\b[^>]*\bclass="[^"]*\bslide\b', re.IGNORECASE)


def _safe_exists(path_str: str) -> bool:
    try:
        return Path(path_str).exists()
    except OSError:
        return False


def find_chrome() -> Optional[str]:
    """Detect locally installed Chrome / Edge / Chromium binary (zero downloads)."""
    env_bin = os.environ.get("HTML_SHOWCASE_CHROME") or os.environ.get("CHROME_BIN")
    if env_bin and _safe_exists(env_bin):
        return env_bin

    system = platform.system()
    candidates: List[str] = []
    if system == "Darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    elif system == "Windows":
        local = os.environ.get("LOCALAPPDATA", "")
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        candidates = [
            rf"{pf}\Google\Chrome\Application\chrome.exe",
            rf"{pf86}\Google\Chrome\Application\chrome.exe",
            rf"{local}\Google\Chrome\Application\chrome.exe",
            rf"{pf}\Microsoft\Edge\Application\msedge.exe",
            rf"{pf86}\Microsoft\Edge\Application\msedge.exe",
        ]
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
            found = shutil.which(name)
            if found:
                candidates.append(found)

    for c in candidates:
        if _safe_exists(c):
            return c
    return None


_CHROME_SANDBOX_CACHE: Dict[str, bool] = {}


def _try_chrome(cmd: List[str], timeout_sec: int = 12) -> Tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout_sec
        )
        return proc.returncode == 0, (proc.stderr or proc.stdout or "").strip()[:400]
    except Exception as exc:
        return False, str(exc)[:400]


def chrome_launch_diagnostics(chrome: str) -> Dict[str, Any]:
    """Verify Chrome can really launch headless; binary presence alone yields false positives."""
    with tempfile.TemporaryDirectory(prefix="html-showcase-doctor-") as d:
        base = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-networking",
            "--disable-sync",
            "--disable-crash-reporter",
            f"--user-data-dir={d}",
            "--dump-dom",
            "about:blank",
        ]
        ok, err = _try_chrome(base)
        if ok:
            _CHROME_SANDBOX_CACHE[chrome] = False
            return {"launch_ok": True, "no_sandbox_fallback": False, "detail": ""}
        # Containers / restricted hosts cannot initialise Chrome's own sandbox.
        ok2, err2 = _try_chrome([base[0], "--no-sandbox"] + base[1:])
        _CHROME_SANDBOX_CACHE[chrome] = ok2
        return {
            "launch_ok": ok2,
            "no_sandbox_fallback": ok2,
            "detail": "" if ok2 else (err or err2)[:300],
        }


def _needs_no_sandbox(chrome: str) -> bool:
    if chrome not in _CHROME_SANDBOX_CACHE:
        chrome_launch_diagnostics(chrome)
    return _CHROME_SANDBOX_CACHE.get(chrome, False)


def chrome_base_args(chrome: str, user_data_dir: str) -> List[str]:
    """Single source of truth for headless Chrome flags, incl. sandbox fallback."""
    args = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-networking",
        "--disable-sync",
        "--disable-crash-reporter",
        f"--user-data-dir={user_data_dir}",
    ]
    if _needs_no_sandbox(chrome):
        args.insert(1, "--no-sandbox")
    return args


def _probe_document_height(chrome: str, file_url: str, width: int, user_data_dir: str) -> Optional[int]:
    """Measure exact rendered scrollHeight via Chrome --dump-dom so full-page PNG never clips or pads."""
    cmd = chrome_base_args(chrome, user_data_dir) + [
        f"--window-size={width},800",
        "--virtual-time-budget=1200",
        "--dump-dom",
        file_url,
    ]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
        if proc.returncode == 0 and proc.stdout:
            m = _DOC_HEIGHT_RE.search(proc.stdout)
            if m:
                measured = int(m.group(1))
                # Add tiny bottom breathing safety (+24px) and clamp
                return measured + 24 if measured > 0 else None
    except Exception:
        pass
    return None


def export_html(
    html_path: str,
    fmt: str = "pdf",
    output_path: Optional[str] = None,
    preset: str = "desktop",
    width: Optional[int] = None,
    height: Optional[int] = None,
    scale: float = 2.0,
    timeout_sec: int = 45,
    page: Optional[int] = None,
    all_slides: bool = False,
) -> Dict[str, Any]:
    """Export an HTML file to PDF or full-height PNG (including per-slide PNG for slide-deck) via local Chrome/Edge."""
    src = Path(html_path).expanduser().resolve()
    if not src.exists():
        raise FileNotFoundError(f"HTML 文件不存在：{src}")

    fmt = fmt.lower().strip()
    if fmt not in ("pdf", "png"):
        raise ValueError("fmt 仅支持 'pdf' 或 'png'。")

    raw_html = src.read_text(encoding="utf-8", errors="ignore")
    is_slide_deck = 'data-layout="slide-deck"' in raw_html[:600]
    if page is not None or all_slides:
        if not is_slide_deck or fmt != "png":
            raise ValueError("page / all_slides 仅支持演示稿 PNG")
        if page is not None and all_slides:
            raise ValueError("page 与 all_slides 互斥")
        total_slides = len(_SLIDE_SECTION_RE.findall(raw_html))
        if not total_slides or (page is not None and (type(page) is not int or not 1 <= page <= total_slides)):
            raise ValueError(f"页码应在 1–{total_slides} 之间")
    if scale <= 0 or any(x is not None and x <= 0 for x in (width, height)):
        raise ValueError("尺寸和缩放必须为正数")

    chrome = find_chrome()
    if not chrome:
        raise RuntimeError(
            "未在本机检测到 Google Chrome / Edge / Chromium。"
            "请安装 Chrome，或通过环境变量 HTML_SHOWCASE_CHROME 指定浏览器可执行路径。"
        )

    out = (
        Path(output_path).expanduser().resolve()
        if output_path
        else src.with_suffix(f".{fmt}")
    )
    out.parent.mkdir(parents=True, exist_ok=True)

    if is_slide_deck and preset == "desktop" and width is None and height is None:
        preset = "slide"

    preset_w, preset_h = VIEWPORT_PRESETS.get(preset, VIEWPORT_PRESETS["desktop"])
    w = int(width or preset_w)
    h = int(height or preset_h)
    auto_measured = False

    base_file_url = src.as_uri() + "?export=1"

    # Multi-slide PNG export for slide-deck
    if fmt == "png" and is_slide_deck and all_slides:
        out_dir = out if out.suffix.lower() != ".png" else out.parent
        stem = src.stem if out.suffix.lower() != ".png" else out.stem
        out_dir.mkdir(parents=True, exist_ok=True)
        exported_paths: List[str] = []
        total_bytes = 0
        with tempfile.TemporaryDirectory(prefix="html-showcase-chrome-") as user_data_dir:
            try:
                from .cdp import capture_all_slides_cdp
                cdp_res = capture_all_slides_cdp(
                    chrome_base_args(chrome, user_data_dir),
                    user_data_dir,
                    base_file_url,
                    total_slides,
                    out_dir,
                    stem,
                    w,
                    h,
                    scale,
                    timeout_sec=timeout_sec,
                )
                exported_paths = cdp_res["exported_paths"]
                total_bytes = cdp_res["total_bytes"]
            except Exception:
                exported_paths = []
                total_bytes = 0
                for idx in range(1, total_slides + 1):
                    slide_out = out_dir / f"{stem}-{idx:02d}.png"
                    cmd = chrome_base_args(chrome, user_data_dir) + [
                        "--hide-scrollbars",
                        f"--force-device-scale-factor={scale}",
                        "--virtual-time-budget=1600",
                        f"--window-size={w},{h}",
                        f"--screenshot={slide_out}",
                        f"{base_file_url}#{idx}",
                    ]
                    proc = subprocess.run(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        timeout=timeout_sec,
                    )
                    if proc.returncode != 0 or not slide_out.exists():
                        err = (proc.stderr or proc.stdout or "").strip()
                        raise RuntimeError(
                            f"Chrome 导出第 {idx} 页 PNG 失败（exit={proc.returncode}）：{err[:500]}"
                        )
                    exported_paths.append(str(slide_out))
                    total_bytes += slide_out.stat().st_size

        return {
            "ok": True,
            "format": "png",
            "source_html": str(src),
            "output_path": exported_paths[0],
            "output_paths": exported_paths,
            "pages_exported": len(exported_paths),
            "bytes": total_bytes,
            "chrome_binary": chrome,
            "viewport": f"{w}x{h} ({len(exported_paths)} slides)",
        }

    file_url = f"{base_file_url}#{page}" if (fmt == "png" and is_slide_deck and page is not None) else base_file_url

    with tempfile.TemporaryDirectory(prefix="html-showcase-chrome-") as user_data_dir:
        if fmt == "png" and height is None and preset != "slide" and not is_slide_deck:
            probed = _probe_document_height(chrome, file_url, w, user_data_dir)
            if not probed:
                raise RuntimeError("无法测量文档高度，请改用 PDF 或显式指定截图高度")
            if probed > 14000:
                raise ValueError(f"文档需要 {probed}px，超出单张 PNG 的 14000px 限制，请改用 PDF 或拆分文档")
            h = probed
            auto_measured = True

        cmd = chrome_base_args(chrome, user_data_dir) + [
            "--hide-scrollbars",
            f"--force-device-scale-factor={scale}",
            "--virtual-time-budget=2000",
        ]

        if fmt == "pdf":
            cmd.extend([
                "--no-pdf-header-footer",
                f"--print-to-pdf={out}",
                file_url,
            ])
        else:
            cmd.extend([
                f"--window-size={w},{h}",
                f"--screenshot={out}",
                file_url,
            ])

        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_sec,
        )

    if proc.returncode != 0 or not out.exists():
        err = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"Chrome 导出 {fmt.upper()} 失败（exit={proc.returncode}）：{err[:500]}")

    return {
        "ok": True,
        "format": fmt,
        "source_html": str(src),
        "output_path": str(out),
        "bytes": out.stat().st_size,
        "chrome_binary": chrome,
        "viewport": (
            f"{w}x{h}" + (" (auto-height)" if auto_measured else (f" (slide #{page})" if page else ""))
        )
        if fmt == "png"
        else ("16:9-slides" if is_slide_deck else "A4-portrait"),
    }


_AUDIT_MARKER_RE = re.compile(r'<script id="__hs_audit_out" type="application/json">(.*?)</script>', re.S)
_BRAND_MARKER_RE = re.compile(r'<script id="__hs_brand_out" type="application/json">(.*?)</script>', re.S)
_CSS_HEX_RE = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_META_THEME_RE = re.compile(
    r"""<meta[^>]+name\s*=\s*["']theme-color["'][^>]+content\s*=\s*["']([^"']+)["']""",
    re.I,
)


def _chrome_dump_dom(chrome: str, url: str, width: int, height: int, user_data_dir: str, budget_ms: int = 1800, timeout_sec: int = 30) -> str:
    cmd = chrome_base_args(chrome, user_data_dir) + [
        f"--window-size={width},{height}",
        f"--virtual-time-budget={budget_ms}",
        "--dump-dom",
        url,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout_sec)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"Chrome DOM 检测失败（exit={proc.returncode}）：{err[:400]}")
    return proc.stdout or ""


def audit_html(html_path: str, preset: str = "desktop", timeout_sec: int = 30) -> Dict[str, Any]:
    """Run Chrome Headless visual & layout audit gate (overflow, orphan CJK chars, broken images, SVG scale)."""
    src = Path(html_path).expanduser().resolve()
    if not src.exists():
        raise FileNotFoundError(f"HTML 文件不存在：{src}")

    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("未检测到本机 Chrome/Edge，无法执行视觉门禁巡检。")

    raw_html = src.read_text(encoding="utf-8", errors="ignore")
    is_slide_deck = 'data-layout="slide-deck"' in raw_html[:800]
    w, h = (1280, 720) if is_slide_deck else VIEWPORT_PRESETS.get(preset, (1200, 1600))

    from .photo_audit import PROBE
    probe_js = r"""
<script>
(function(){
""" + PROBE + r"""
  function orphanCheck(el){
    if (!el) return null;
    var txt = (el.innerText || '').trim();
    if (txt.length < 8) return null;
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    var lines = [];
    var node;
    while ((node = walker.nextNode())) {
      var val = node.nodeValue || '';
      for (var i = 0; i < val.length; i++) {
        var ch = val[i];
        if (/\s/.test(ch)) continue;
        var rng = document.createRange();
        rng.setStart(node, i);
        rng.setEnd(node, i + 1);
        var rect = rng.getBoundingClientRect();
        if (!rect || rect.width === 0) continue;
        var y = Math.round(rect.top / 6) * 6;
        var cur = lines.length ? lines[lines.length - 1] : null;
        if (!cur || Math.abs(cur.y - y) > 10) {
          lines.push({ y: y, chars: ch });
        } else {
          cur.chars += ch;
        }
      }
    }
    if (lines.length >= 2) {
      var last = lines[lines.length - 1].chars.replace(/[，。！？：；、”’）》」】\.\,\!\?\:]/g, '');
      if (last.length > 0 && last.length <= 2) {
        return { title: txt, last_line: lines[lines.length - 1].chars, line_count: lines.length };
      }
    }
    return null;
  }

  function svgTextIssues(scope){
    var bad = [];
    scope.querySelectorAll('svg text').forEach(function(t){
      var r = t.getBoundingClientRect();
      var txt = (t.textContent || '').trim();
      if (!txt || r.height === 0) return;
      // 旋转文字（轴标签等）的包围盒宽高互换，取较短边作为渲染字号高度
      var ctm = t.getScreenCTM ? t.getScreenCTM() : null;
      var rotated = ctm ? Math.abs(Math.atan2(ctm.b, ctm.a)) > 0.05 : false;
      var hpx = rotated ? r.width : r.height;
      if (hpx > 25) bad.push({ text: txt.slice(0, 18), px: Math.round(hpx), issue: 'oversized' });
      else if (hpx < 8.5) bad.push({ text: txt.slice(0, 18), px: Math.round(hpx * 10) / 10, issue: 'undersized' });
    });
    return bad.slice(0, 4);
  }

  function smallTextIssues(scope){
    var body = scope.querySelector('.slide-body, .biz-main');
    var bodyZoom = 1;
    if (body) { try { bodyZoom = parseFloat(getComputedStyle(body).zoom) || 1; } catch(e){} }
    var min = 99, count = 0, sample = '';
    scope.querySelectorAll('*').forEach(function(el){
      if (el.closest && el.closest('svg')) return;   // SVG text has its own gate
      var hasText = false;
      for (var i = 0; i < el.childNodes.length; i++) {
        var n = el.childNodes[i];
        if (n.nodeType === 3 && (n.nodeValue || '').trim().length > 0) { hasText = true; break; }
      }
      if (!hasText) return;
      var cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
      // Only elements inside .slide-body are scaled by --stage-zoom; header/footer stay at 1.0x.
      var scale = (body && body.contains(el)) ? bodyZoom : 1;
      var fs = parseFloat(cs.fontSize) * scale;
      if (!fs) return;
      if (fs < 12.5) { count++; if (fs < min) { min = fs; sample = (el.textContent || '').trim().slice(0, 16); } }
    });
    return { min: Math.round(min * 10) / 10, count: count, sample: sample };
  }

  function runAudit(){
    var isDeck = document.documentElement.getAttribute('data-layout') === 'slide-deck';
    var errors = [];
    var warnings = [];
    var metrics = [];

    if (isDeck) {
      var stage = document.querySelector('.deck-stage');
      if (stage) stage.style.transform = 'none';
      var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
      slides.forEach(function(sl, idx){
        var pg = idx + 1;
        var prevCss = sl.getAttribute('style') || '';
        sl.classList.add('active');
        sl.style.opacity = '1';
        sl.style.transform = 'none';
        sl.style.pointerEvents = 'auto';

        var vOverflow = Math.max(0, sl.scrollHeight - sl.clientHeight);
        var hOverflow = Math.max(0, sl.scrollWidth - sl.clientWidth);
        var body = sl.querySelector('.slide-body, .biz-main, .dh-body, .sec-div-body');
        var foot = sl.querySelector('.slide-foot');
        var bodyOverflow = body ? Math.max(0, body.scrollHeight - body.clientHeight) : 0;
        var footOverlap = 0;
        if (body && foot) {
          var footTop = foot.getBoundingClientRect().top;
          Array.prototype.slice.call(body.children).forEach(function(ch){
            var b = ch.getBoundingClientRect().bottom;
            if (b > footTop + 2) footOverlap = Math.max(footOverlap, Math.round(b - footTop));
          });
        }
        var maxV = Math.max(vOverflow, bodyOverflow, footOverlap);
        if (maxV > 3) {
          errors.push({ page: pg, type: 'vertical-overflow', overflow_px: maxV, msg: '第 ' + pg + ' 页纵向溢出 ' + maxV + 'px（16:9 舞台可能裁切）' });
        }
        if (hOverflow > 4) {
          errors.push({ page: pg, type: 'horizontal-overflow', overflow_px: hOverflow, msg: '第 ' + pg + ' 页横向溢出 ' + hOverflow + 'px' });
        }

        sl.querySelectorAll('img').forEach(function(im){
          if (!im.complete || im.naturalWidth === 0) {
            errors.push({ page: pg, type: 'broken-image', msg: '第 ' + pg + ' 页存在裂图或未加载图片' });
          }
        });

        var titleEl = sl.querySelector('.ph-title, .cover-title, .slide-title, .sec-div-title, .biz-title');
        var orph = orphanCheck(titleEl);
        if (orph) {
          warnings.push({ page: pg, type: 'orphan-title', last_line: orph.last_line, msg: '第 ' + pg + ' 页标题出现孤字换行（末行仅“' + orph.last_line + '”）' });
        }

        var svgBad = svgTextIssues(sl);
        if (svgBad.length) {
          warnings.push({ page: pg, type: 'svg-text-scale', details: svgBad, msg: '第 ' + pg + ' 页 SVG 文字渲染字号偏大/偏小（' + svgBad[0].text + ': ' + svgBad[0].px + 'px）' });
        }

        var charCount = ((body ? body.innerText : sl.innerText) || '').replace(/\s+/g, '').length;
        if (charCount > 380) {
          warnings.push({ page: pg, type: 'high-density', chars: charCount, msg: '第 ' + pg + ' 页正文密度偏高（' + charCount + ' 字），建议拆分为两页或提炼为图表' });
        }

        var smallTxt = smallTextIssues(sl);
        if (smallTxt.count) {
          if (smallTxt.min < 11) {
            errors.push({ page: pg, type: 'tiny-text', px: smallTxt.min, sample: smallTxt.sample, msg: '第 ' + pg + ' 页有 ' + smallTxt.count + ' 处文字字号过小（最小 ' + smallTxt.min + 'px 等效：' + smallTxt.sample + '）' });
          } else {
            warnings.push({ page: pg, type: 'tiny-text', px: smallTxt.min, sample: smallTxt.sample, msg: '第 ' + pg + ' 页有 ' + smallTxt.count + ' 处文字偏小（最小 ' + smallTxt.min + 'px 等效：' + smallTxt.sample + '）' });
          }
        }

        function box(el, family) {
          if (!el) return null;
          var b=el.getBoundingClientRect(), origin=sl.getBoundingClientRect();
          if (!b.width || !b.height) return null;
          return {family:family, x:Math.round(b.left-origin.left), y:Math.round(b.top-origin.top),
                  width:Math.round(b.width), height:Math.round(b.height), font:parseFloat(getComputedStyle(el).fontSize)};
        }
        var heading=sl.matches('[data-layout=closing],[data-layout=cover]') ? null : sl.querySelector('.slide-title,.biz-head .biz-title');
        var logo=sl.querySelector('img[alt*="logo" i],img[class*="logo"]');
        var family=heading && heading.matches('.biz-title') ? 'biz-title' : 'slide-title';
        metrics.push({ page: pg, photos:photoQuality(sl,pg,errors,warnings), overflow_v: maxV, overflow_h: hOverflow, chars: charCount,
          title:box(heading, family), logo:box(logo,logo && (logo.className || 'logo')) });
        sl.setAttribute('style', prevCss);
        if (idx !== 0) sl.classList.remove('active');
      });
    } else {
      var docH = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
      var hOver = Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth);
      if (hOver > 4) {
        errors.push({ type: 'horizontal-overflow', overflow_px: hOver, msg: '页面横向溢出 ' + hOver + 'px' });
      }
      document.querySelectorAll('img').forEach(function(im){
        if (!im.complete || im.naturalWidth === 0) {
          errors.push({ type: 'broken-image', msg: '存在未加载或裂图：' + (im.getAttribute('alt') || '') });
        }
      });
      document.querySelectorAll('.hero h1, .section-title').forEach(function(h){
        var orph = orphanCheck(h);
        if (orph) warnings.push({ type: 'orphan-heading', last_line: orph.last_line, msg: '标题孤字换行（末行“' + orph.last_line + '”）：' + orph.title.slice(0, 24) });
      });
      var svgBad = svgTextIssues(document);
      if (svgBad.length) warnings.push({ type: 'svg-text-scale', details: svgBad, msg: 'SVG 文字渲染字号异常（' + svgBad[0].text + ': ' + svgBad[0].px + 'px）' });
      metrics.push({ doc_height_px: docH, est_a4_pages: Math.max(1, Math.ceil(docH / 1040)) });
    }

    var score = Math.max(0, 100 - errors.length * 18 - warnings.length * 4);
    var out = document.createElement('script');
    out.id = '__hs_audit_out';
    out.type = 'application/json';
    out.textContent = JSON.stringify({
      ok: errors.length === 0,
      layout: isDeck ? 'slide-deck' : 'document',
      pages_audited: isDeck ? metrics.length : 1,
      score: score,
      errors: errors,
      warnings: warnings,
      metrics: metrics
    });
    document.body.appendChild(out);
  }

  if (document.readyState === 'complete') runAudit();
  else window.addEventListener('load', runAudit);
})();
</script>
"""

    injected = raw_html.replace("</body>", probe_js + "\n</body>") if "</body>" in raw_html else (raw_html + probe_js)

    with tempfile.TemporaryDirectory(prefix="html-showcase-audit-") as tmpdir:
        tmp_html = Path(tmpdir) / "audit_target.html"
        if not re.search(r"<base\b", injected, re.I):
            injected = re.sub(r"(<head\b[^>]*>)", lambda m: m[1] + f'<base href="{src.as_uri()}">', injected, count=1, flags=re.I)
        tmp_html.write_text(injected, encoding="utf-8")
        dom = _chrome_dump_dom(chrome, tmp_html.as_uri() + "?export=1", w, h, str(Path(tmpdir) / "profile"), budget_ms=2200, timeout_sec=timeout_sec)

    m = _AUDIT_MARKER_RE.search(dom)
    if not m:
        raise RuntimeError("视觉门禁脚本未返回测量结果，请检查 HTML 结构是否完整。")

    res = json.loads(m.group(1))
    if is_slide_deck:
        from .preflight import visual
        res["consistency"] = visual(res.get("metrics", []))
        for warning in res["warnings"]:
            if warning["type"].startswith("photo-"):
                res["consistency"]["findings"].append(dict(type=warning["type"],pages=[warning["page"]],msg=warning["msg"]))
                res["consistency"]["status"]="review"
    res["source_html"] = str(src)
    return res


def _is_vibrant_brand_color(hx: str) -> Tuple[bool, float, float]:
    r, g, b = (c / 255.0 for c in _hex_to_rgb(hx))
    _h, l, s = colorsys.rgb_to_hls(r, g, b)
    return (s >= 0.18 and 0.14 <= l <= 0.72), s, l


def _pick_brand_colors_from_hex_counter(counts: Counter) -> Tuple[str, Optional[str]]:
    vibrant: List[Tuple[float, str]] = []
    darks: List[Tuple[float, str]] = []
    for raw_hex, cnt in counts.items():
        hx = _normalize_hex(raw_hex)
        if not hx:
            continue
        is_vib, s, l = _is_vibrant_brand_color(hx)
        if is_vib:
            vibrant.append((cnt * (0.6 + s * 1.4), hx))
        elif 0.05 <= l <= 0.24 and s >= 0.08:
            darks.append((cnt, hx))
    vibrant.sort(reverse=True)
    darks.sort(reverse=True)
    accent = vibrant[0][1] if vibrant else "#1D4ED8"
    hero_bg = darks[0][1] if darks else None
    return accent, hero_bg


def extract_brand_theme(
    source: Optional[str] = None,
    accent: Optional[str] = None,
    secondary: Optional[str] = None,
    hero_bg: Optional[str] = None,
    base_theme: str = "consulting-navy",
    name: str = "客户定制品牌主题",
) -> Dict[str, Any]:
    """Extract client brand palette from an image/logo, local HTML, URL, or explicit hex and synthesize WCAG-safe tokens."""
    detected_colors: List[str] = []
    src_desc = source or (f"hex:{accent}" if accent else "default")

    if accent and _normalize_hex(accent):
        chosen_accent = _normalize_hex(accent)
        chosen_hero = _normalize_hex(hero_bg)
    elif source:
        p = Path(source).expanduser()
        is_url = source.lower().startswith(("http://", "https://"))

        if not is_url and p.exists() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
            chrome = find_chrome()
            if not chrome:
                raise RuntimeError("从图片提取品牌色需要本机 Chrome/Edge。")
            mime, _ = mimetypes.guess_type(str(p))
            mime = mime or "image/png"
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            probe_html = f"""<!DOCTYPE html><html><body>
<img id="srcImg" src="data:{mime};base64,{b64}" />
<canvas id="cv" width="96" height="96"></canvas>
<script>
window.addEventListener('load', function(){{
  var img = document.getElementById('srcImg');
  var cv = document.getElementById('cv');
  var ctx = cv.getContext('2d');
  ctx.drawImage(img, 0, 0, 96, 96);
  var d = ctx.getImageData(0, 0, 96, 96).data;
  var buckets = {{}};
  for (var i = 0; i < d.length; i += 4) {{
    if (d[i+3] < 180) continue;
    var r = Math.round(d[i] / 16) * 16; if (r > 255) r = 255;
    var g = Math.round(d[i+1] / 16) * 16; if (g > 255) g = 255;
    var b = Math.round(d[i+2] / 16) * 16; if (b > 255) b = 255;
    var hx = '#' + ((1<<24) + (r<<16) + (g<<8) + b).toString(16).slice(1).toUpperCase();
    buckets[hx] = (buckets[hx] || 0) + 1;
  }}
  var s = document.createElement('script');
  s.id = '__hs_brand_out';
  s.type = 'application/json';
  s.textContent = JSON.stringify(buckets);
  document.body.appendChild(s);
}});
</script></body></html>"""
            with tempfile.TemporaryDirectory(prefix="html-showcase-brand-") as tmpdir:
                tf = Path(tmpdir) / "probe.html"
                tf.write_text(probe_html, encoding="utf-8")
                dom = _chrome_dump_dom(chrome, tf.as_uri(), 320, 320, str(Path(tmpdir) / "profile"), budget_ms=1200)
            m = _BRAND_MARKER_RE.search(dom)
            counts = Counter(json.loads(m.group(1))) if m else Counter()
            chosen_accent, chosen_hero = _pick_brand_colors_from_hex_counter(counts)
            detected_colors = [hx for hx, _ in counts.most_common(8)]
        else:
            if is_url:
                chrome = find_chrome()
                if not chrome:
                    raise RuntimeError("从网页 URL 提取品牌色需要本机 Chrome/Edge。")
                with tempfile.TemporaryDirectory(prefix="html-showcase-brand-") as tmpdir:
                    dom = _chrome_dump_dom(chrome, source, 1280, 900, str(Path(tmpdir) / "profile"), budget_ms=2500)
            elif p.exists():
                dom = p.read_text(encoding="utf-8", errors="ignore")
            else:
                raise FileNotFoundError(f"未找到品牌参考源：{source}")

            counts = Counter()
            meta_m = _META_THEME_RE.search(dom)
            if meta_m:
                mh = _normalize_hex(meta_m.group(1))
                if mh:
                    counts[mh] += 50
            for raw_h in _CSS_HEX_RE.findall(dom):
                nh = _normalize_hex(raw_h)
                if nh:
                    counts[nh] += 1
            chosen_accent, chosen_hero = _pick_brand_colors_from_hex_counter(counts)
            detected_colors = [hx for hx, _ in counts.most_common(8)]
    else:
        raise ValueError("请至少提供 --accent 色值或 --source（图片/HTML/网址）。")

    if hero_bg and _normalize_hex(hero_bg):
        chosen_hero = _normalize_hex(hero_bg)

    tokens = synthesize_brand_theme(
        accent=chosen_accent,
        secondary=secondary,
        hero_bg=chosen_hero,
        base_theme=base_theme,
        name=name,
    )
    brand_override = {
        "name": name,
        "base": base_theme,
        "accent": tokens["accent"],
        "secondary": tokens["secondary"],
        "hero_bg": tokens["hero_bg"],
    }
    return {
        "ok": True,
        "source": src_desc,
        "detected_palette": detected_colors,
        "brand_theme": brand_override,
        "resolved_tokens": tokens,
        "design_md": format_design_md(tokens, source=src_desc),
    }
