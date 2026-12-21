"""Regenerate the GitHub gallery using only the fictional sample deck."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.designs import DESIGNS
from html_showcase.exporter import export_html, audit_html
from html_showcase.renderer import render_document
from html_showcase.studio import preview_designs


def build():
    data = json.loads((ROOT / "examples/studio.json").read_text(encoding="utf8"))
    out = ROOT / "docs/gallery"
    out.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / "demo_output"
    tmp.mkdir(exist_ok=True)
    preview_designs(data, out/"index.html", gallery=True)
    lines = ["# HTML Showcase · 设计画廊 / Design gallery", "",
             "[中文指南](../../README.md) · [English](../../README.en.md) · [示例 / JSON](../../examples/studio.json)", "",
             "展开封面下方的详情查看数据页与图表页。所有数据均为虚构。使用下列参数渲染自己的演示。", "",
             "Expand each entry for the metric and chart slides. All examples use the same fictional data.", "",
             "```sh", "python3 bin/html-showcase render -t slide-deck -d examples/studio.json --design swiss-grid -o demo.html", "```", ""]
    for key, (label, theme, use) in DESIGNS.items():
        path = tmp / (key + ".html")
        result = render_document("slide-deck", dict(data, design=key, include_notes=False), theme, str(path))
        if not result["ok"]:
            raise RuntimeError(result["errors"])
        audit = audit_html(str(path), preset="slide")
        if not audit["ok"]:
            raise RuntimeError((key, audit["errors"]))
        print(key, audit["score"], audit.get("warnings", []), flush=True)
        res = export_html(str(path), "png", str(out/(key+".png")), preset="slide", scale=1, all_slides=True)
        if not res["ok"]:
            raise RuntimeError(res)
        lines.extend([f"## {label} · {use}", "", f"`--design {key}`", "",
                      f"![{label} / Cover]({key}-01.png)", "",
                      "<details><summary>展开数据页与图表页 / View both slides</summary>", "",
                      f"![{label} / Metric]({key}-02.png)", "", f"![{label} / Chart]({key}-03.png)", "", "</details>", ""])
    (out/"README.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    build()
