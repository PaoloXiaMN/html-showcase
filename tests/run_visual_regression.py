#!/usr/bin/env python3
"""Run Chrome Headless visual & layout audit gate regression across the bundled examples (all 8 templates)."""

import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from html_showcase.exporter import audit_html, chrome_launch_diagnostics, find_chrome
from html_showcase.renderer import render_document

CASES = [
    ("../tests/projection-example.json", "slide-deck", "consulting-navy"),
    ("visual-hammer-reel.json", "slide-deck", "consulting-navy"),
    ("digital-employee-keynote.json", "slide-deck", "consulting-navy"),
    ("tech-keynote-v07.json", "slide-deck", "tech-keynote"),
    ("slide-deck.json", "slide-deck", "consulting-navy"),
    ("client-full-showcase.json", "client-proposal", "consulting-navy"),
    ("client-proposal.json", "client-proposal", "editorial"),
    ("diagnostic-report.json", "diagnostic-report", "consulting-navy"),
    ("roadmap-blueprint.json", "roadmap-blueprint", "consulting-navy"),
    ("comparison-matrix.json", "comparison-matrix", "editorial"),
    ("kpi-dashboard.json", "kpi-dashboard", "executive-dark"),
    ("executive-brief.json", "executive-brief", "editorial"),
    ("freeform.json", "freeform", "tech-keynote"),
]


def main() -> int:
    chrome = find_chrome()
    if not chrome:
        print("未检测到本机 Chrome / Edge / Chromium，请安装或设置 HTML_SHOWCASE_CHROME。", file=sys.stderr)
        return 2
    diag = chrome_launch_diagnostics(chrome)
    if not diag["launch_ok"]:
        print(f"Chrome 无头启动失败：{diag['detail']}", file=sys.stderr)
        return 2

    ex_dir = ROOT / "examples"
    all_ok = True
    summary = []
    t_start = time.time()

    with tempfile.TemporaryDirectory(prefix="hs-visual-reg-") as tmp:
        for fname, tpl, theme in CASES:
            t0 = time.time()
            data = json.loads((ex_dir / fname).read_text(encoding="utf-8"))
            out_html = Path(tmp) / f"{Path(fname).stem}.html"
            r = render_document(tpl, data, theme=theme, output_path=str(out_html), base_dir=str(ex_dir))
            a = audit_html(str(out_html))
            ok = r["ok"] and a["ok"]
            if not ok:
                all_ok = False
            row = {
                "file": fname,
                "template": tpl,
                "theme": theme,
                "ok": ok,
                "score": a["score"],
                "pages": a["pages_audited"],
                "errors": len(a["errors"]),
                "warnings": len(a["warnings"]),
                "elapsed_s": round(time.time() - t0, 2),
                "error_details": a["errors"],
                "warning_details": a["warnings"],
            }
            summary.append(row)
            status = "PASS" if ok else "FAIL"
            print(
                f"[{status}] {fname:<30} ({tpl:<17} / {theme:<15}) "
                f"score={a['score']:>3} pages={a['pages_audited']:>2} "
                f"err={len(a['errors'])} warn={len(a['warnings'])} ({row['elapsed_s']}s)"
            )
            for e in a["errors"]:
                print(f"   ERROR: {e.get('msg', e)}")
            for w in a["warnings"]:
                print(f"   WARN : {w.get('msg', w)}")

    print(f"\n完成 {len(summary)} 份样例回归，总耗时 {time.time() - t_start:.1f}s，结果：{'全部通过' if all_ok else '存在门禁报错'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
