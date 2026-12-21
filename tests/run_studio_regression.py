"""Check the review page in Chrome, optionally save a demonstration."""
import json
from pathlib import Path
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.decks import operate
from html_showcase.exporter import export_html, _chrome_dump_dom, find_chrome
from html_showcase.workflow import deliver


def run(dest, tmp):
    args = json.loads((ROOT / "tests/studio-example.json").read_text())
    data = operate("plan_deck", args)["data"]
    revised = operate("update_slide", dict(data=data, id="choices", patch={
        "title": "把验收标准提前到项目启动阶段", "bullets": [], "notes": "请团队确认每个阶段的验收责任人。",
        "cards": [{"title": "启动会", "body": "客户和交付团队共同列出验收条件。"},
                  {"title": "交付前", "body": "逐项核对结果，记录未达标原因。"},
                  {"title": "复盘时", "body": "比较返工次数和交付周期。"}]}))["data"]
    diff = operate("compare_versions", dict(data=data, other=revised, report_path=str(dest/"版本对比示例.html")))
    report = Path(diff["report_path"])
    probe = report.read_text().replace("</body>", """<script>
window.addEventListener("load",()=>{
 let ok=true;
 document.querySelectorAll('button').forEach((b,i)=>{
   b.click();
   document.querySelectorAll('iframe').forEach(f=>{
     const s=f.contentDocument.querySelector('.slide.active');
     if (!s||Number(s.dataset.index)!==i) ok=false;
   });
 });
 document.querySelector('input').click();
 if(ok && document.querySelectorAll('button:not([hidden])').length===1)
   document.body.setAttribute('data-tested','passed');
});
</script></body>""")
    target = tmp / "test.html"
    target.write_text(probe)
    html = _chrome_dump_dom(find_chrome(), target.as_uri(), 1280, 900, str(tmp/"profile"))
    assert 'data-tested="passed"' in html, "review navigation failed"
    print("PASS compare navigation & changed pages filter")
    export_html(str(report), "png", str(tmp/"preview.png"), width=1280, height=850, scale=1)
    out = deliver(dict(template="slide-deck", data=revised, output_path=str(dest/"季度交付复盘示例.html"),
                       auto_fix=True, export="pdf"))
    assert out["ok"] and out["audit"]["pages_audited"]==4, out
    print("PASS planned deck PDF", out["audit"]["score"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        dest = Path(sys.argv[1]) if len(sys.argv) > 1 else folder
        run(dest, folder)
        if len(sys.argv) > 1:
            (dest/"preview.png").write_bytes((folder/"preview.png").read_bytes())
