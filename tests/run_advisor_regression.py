"""End-to-end mixed design, audit, PDF, notes and delivery check."""
from pathlib import Path
import json
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.projects import project


def check(folder):
    def run(name, **opts):
        return project(name, dict(project_dir=str(folder),**opts))
    deck=json.loads((ROOT/"examples/studio.json").read_text())
    deck["cover_notes"]="PRIVATE-SPEAKER-NOTE"
    deck["slides"].insert(0,dict(layout="section",title="夜晚的两小时",subtitle="四周试点观察"))
    deck["slides"].append(dict(layout="closing",title="让更多人赶得上最后一本书"))
    run("start_project",title=deck["title"],brief=dict(audience="社区书店",goal="试点复盘",minutes=10))
    run("update_brief",defaults=True)
    run("create_storyboard",data=deck)
    run("approve_stage",stage="outline")
    run("propose_design",design="strategy-consulting",design_map={"cover":"product-launch","section":"ai-future","closing":"executive-minimal"})
    run("approve_stage",stage="design")
    review=run("review_project",audit=True)
    assert review["review"]["audit"]["pages_audited"]==5
    run("approve_stage",stage="final")
    result=run("deliver_project")
    with zipfile.ZipFile(result["packages"]["客户版"]) as z:
        assert len(z.namelist())==2
        assert any(z.read(f).startswith(b"%PDF") for f in z.namelist())
        assert all(b"PRIVATE-SPEAKER-NOTE" not in z.read(f) for f in z.namelist())
    print("PASS 5 slides / Chrome audit / client PDF / separate archives")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(tmp))
