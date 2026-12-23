import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.mcp_server import _call_tool
from html_showcase.director import assess, WEIGHTS, pace


class Director(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        data=json.loads((ROOT/"examples/enterprise-ai.json").read_text())
        data["slides"][0]["notes"]="SECRET-NOTE"
        self.call("start_project",data=data,mode="quick",title=data["title"],base_dir=str(ROOT/"examples"))

    def call(self,name,**args):
        return _call_tool(name,dict(project_dir=str(self.root),**args))

    def test_review(self):
        r=self.call("director_review",screenshots=False)
        d=r["director"]
        self.assertEqual([x["page"] for x in d["findings"]],[3,6,9,10,12])
        self.assertEqual(len(d["questions"]),10)
        self.assertEqual(len(set(x["role"] for x in d["questions"])),6)
        self.assertNotIn("SECRET-NOTE",Path(r["report_path"]).read_text())
        self.assertIsNone(d["score"]["total"])
        self.assertEqual(sum(r["seconds"] for r in d["timing"]["rows"]),1200)
        with self.assertRaises(ValueError):
            self.call("director_review",review_id=d["review_id"],ratings={})

    def test_scores(self):
        ratings={k:dict(points=v,notes=[dict(page=1,reason="标题清楚",fix="保留")]) for k,v in WEIGHTS.items()}
        self.assertEqual(assess(ratings,1)["total"],100)
        with self.assertRaises(ValueError):
            assess(ratings,2)
        ratings["商业逻辑"]["points"]=26
        with self.assertRaises(ValueError):
            assess(ratings,1)

    def test_fixed(self):
        deck=json.loads((self.root/"deck.json").read_text())
        deck["slides"][1]["time"]="2 分钟"
        result=pace(deck,{"minutes":12},[])
        self.assertEqual(sum(r["seconds"] for r in result["rows"]),720)
        self.assertEqual(result["rows"][1]["seconds"],120)
        self.assertTrue(pace(deck,{"minutes":1},[])["warning"])

    def test_candidate(self):
        p=self.root/"deck.json"
        original=p.read_text()
        out=self.call("optimize_project",scope="full",patches={"3":{"title":"排队时间占比"}})
        self.assertTrue(Path(out["comparison"]).exists())
        self.assertEqual(original,p.read_text())
        self.call("optimize_project",candidate_id=out["candidate_id"],apply=True)
        self.assertEqual(json.loads(p.read_text())["slides"][2]["title"],"排队时间占比")
        self.assertEqual(json.loads(next((self.root/"versions").glob("*.json")).read_text()),json.loads(original))
        with self.assertRaises(ValueError):
            self.call("optimize_project",candidate_id=out["candidate_id"],apply=True)

    def test_lock(self):
        out=self.call("optimize_project",scope="visual")
        self.call("lock_content",locks=["text","brand","data","notes","order"])
        with self.assertRaises(ValueError):
            self.call("optimize_project",candidate_id=out["candidate_id"],apply=True)
        with self.assertRaises(ValueError):
            self.call("optimize_project",scope="business",patches={"3":{"title":"123"}})
        self.assertFalse(self.call("optimize_project",scope="light")["diff"]["changed"])

    def test_internal_only(self):
        self.call("director_review",screenshots=False)
        packs=self.call("deliver_project",audit=False,pdf=False)["packages"]
        for name,path in packs.items():
            with zipfile.ZipFile(path) as z:
                self.assertEqual(any("模拟答辩" in file for file in z.namelist()),name=="演讲版")
                if name=="客户版":
                    self.assertFalse(any(b"SECRET-NOTE" in z.read(file) for file in z.namelist()))
