"""Chrome integration checks for actual artifacts, not only DOM scores."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.decks import operate
from html_showcase.workflow import deliver, export_checked
from html_showcase.mcp_server import _handle_request


def main(tmp):
    def run(name, template, data, **opts):
        return deliver(dict(template=template, data=data, output_path=str(tmp / (name+".html")),
                            no_date_stamp=True, base_dir=str(tmp), **opts))

    args = dict(template="freeform", data={"html": '<img src="missing.png">'}, audit=True,
                export="pdf", output_path=str(tmp / "bad.html"), no_date_stamp=True)
    result = _handle_request({"id": 1, "method": "tools/call", "params": {
        "name": "render_html", "arguments": args}})["result"]
    assert result["isError"] and not (tmp / "bad.pdf").exists(), result
    bad = run("overflow", "freeform", {"html": '<div style="width:5000px">overflow</div>'}, export="pdf")
    assert bad.get("export_blocked") and not (tmp / "overflow.pdf").exists(), bad
    assert export_checked(dict(html_path=bad["output_path"], format="pdf"))["export_blocked"]
    forced = export_checked(dict(html_path=bad["output_path"], format="pdf", force_export=True))
    assert forced["forced"] and not forced["ok"] and Path(forced["output_path"]).read_bytes().startswith(b"%PDF")
    print("PASS missing image, overflow, standalone & forced export")
    items = [f"观点 {i} · 保留每个输入项" for i in range(28)]
    deck = {"title": "排版测试", "slides": [{"title": "长列表", "bullets": items}]}
    fixed = run("deck", "slide-deck", deck, auto_fix=True, export="pdf")
    assert fixed["ok"] and fixed["changes"] and (tmp / "deck.pdf").stat().st_size, fixed
    data = json.loads(Path(fixed["source_path"]).read_text())
    assert [b for slide in data["slides"] for b in slide["bullets"]] == items
    print("PASS automatic repair", fixed["changes"])
    page = operate("preview_slide", dict(data=data, id=data["slides"][0]["id"], output_path=str(tmp / "page.png")))
    assert Path(page["output_path"]).read_bytes().startswith(b"\x89PNG"), page
    assert "slide #2" in page["viewport"]
    print("PASS preview slide")
    doc = run("short", "freeform", {"html": "<p>short</p>"}, export="png")
    assert doc["ok"] and Path(doc["export"]["output_path"]).stat().st_size, doc
    try:
        run("long", "freeform", {"html": '<div style="height:16000px">long</div>'}, export="png")
    except ValueError as exc:
        assert "14000" in str(exc), exc
    else:
        raise AssertionError("long PNG must not be silently clipped")
    print("PASS short PNG and long document limit")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        main(Path(directory))
