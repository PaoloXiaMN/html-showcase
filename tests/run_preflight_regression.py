"""Validate cross-slide measurements on real Chrome output."""
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from html_showcase.workflow import deliver

with tempfile.TemporaryDirectory() as tmp:
    data=dict(title="测量",slides=[dict(layout="content",title="标题",bullets=["短句"],title_px=size)
                                for size in (34,42,34)])
    result=deliver(dict(template="slide-deck",data=data,output_path=str(Path(tmp)/"check.html"),
                        audit=True,no_notes=True))
    report=result["preflight"]
    assert result["ok"] and report["privacy"]["status"]=="pass",report
    assert any(f["type"]=="title-font" and f["pages"]==[3] for f in report["visual"]["findings"]),report
    print("PASS Chrome identifies title size on page 3",report["visual"])
