import json
import sys
import tempfile
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.mcp_server import _call_tool


class Advisor(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.data=json.loads((ROOT/"examples/studio.json").read_text())
        self.data["cover_notes"]="SECRET-COVER"
        self.data["slides"][0]["notes"]="SECRET-NOTE"

    def call(self,name,**args):
        return _call_tool(name,dict(args,project_dir=str(self.root)))

    def start(self,**args):
        return self.call("start_project",title="夜读计划",**args)

    def test_interview(self):
        self.start(brief={"audience":"客户","minutes":20})
        q=self.call("interview_brief")["questions"]
        self.assertEqual(len(q),3)
        self.assertNotIn("audience",[i["key"] for i in q])
        self.call("update_brief",brief={"goal":"培训"},skip=["boundary"])
        self.assertEqual(self.call("suggest_narrative")["narrative"]["style"],"workshop")
        self.assertEqual(self.call("update_brief",defaults=True)["questions"],[])
        self.assertIn("培训",(self.root/"BRIEF.md").read_text())
        r=self.call("create_storyboard",outline=["准备","练习","复盘"])
        self.assertEqual(r["data"]["duration"],"1200 秒")
        with self.assertRaises(ValueError):
            self.start()

    def test_three_gates(self):
        self.start(data=self.data)
        with self.assertRaises(ValueError):
            self.call("propose_design")
        self.call("approve_stage",stage="outline")
        p=self.call("propose_design",design="swiss-grid",design_map={"cover":"ai-future"})
        for path in (p["selected"],p["preview"]["output_path"]):
            self.assertNotIn("SECRET-",Path(path).read_text())
        self.assertIn('data-design="ai-future"',Path(p["selected"]).read_text())
        with self.assertRaises(ValueError):
            self.call("review_project")
        self.call("approve_stage",stage="design")
        r=self.call("review_project")
        self.assertIn("data",r["review"])
        with self.assertRaises(ValueError):
            self.call("deliver_project",pdf=False,audit=False)
        self.call("approve_stage",stage="final")
        packages=self.call("deliver_project",pdf=False,audit=False)["packages"]
        with zipfile.ZipFile(packages["客户版"]) as z:
            self.assertEqual(len(z.namelist()),1)
            self.assertNotIn(b"SECRET-",z.read(z.namelist()[0]))
        with zipfile.ZipFile(packages["演讲版"]) as z:
            self.assertEqual(len(z.namelist()),2)
            self.assertTrue(all(b"SECRET-NOTE" in z.read(n) for n in z.namelist()))
        d=self.call("resume_project")["data"]
        d["title"]="修改"
        self.call("verify_changes",data=d,apply=True)
        self.assertEqual(self.call("resume_project")["approved"],[])

    def test_locks(self):
        self.start(mode="design",data=self.data)
        deck=self.call("resume_project")["data"]
        changed=deepcopy(deck)
        changed["slides"][0]["metric"]["value"]="99"
        report=self.call("verify_changes",data=changed)
        self.assertIn("data",report["violations"])
        with self.assertRaises(ValueError):
            self.call("verify_changes",data=changed,apply=True)
        self.assertEqual(self.call("resume_project")["data"],deck)
        self.call("lock_content",locks=["page:"+deck["slides"][0]["id"],"order"])
        changed["slides"].reverse()
        self.assertEqual(len(self.call("verify_changes",data=changed)["violations"]),2)

    def test_external_edits(self):
        self.start(mode="quick",data=self.data)
        p=self.root/"deck.json"
        d=json.loads(p.read_text())
        d["title"]="外部改稿"
        p.write_text(json.dumps(d))
        self.assertTrue(self.call("resume_project")["deck_file_changed"])
        with self.assertRaises(ValueError):
            self.call("deliver_project",audit=False,pdf=False)
        self.call("verify_changes",apply=True)
        self.assertEqual(self.call("resume_project")["data"]["title"],"外部改稿")

    def test_five_pages(self):
        self.data["slides"].insert(0,{"layout":"section","title":"开场"})
        self.data["slides"].append({"layout":"closing","title":"感谢"})
        self.start(mode="autonomous",data=self.data)
        self.assertEqual(self.call("propose_design")["preview"]["pages"],[1,2,3,4,5])
        self.assertFalse(self.call("resume_project")["questions"])

    def test_brand_and_numeric_claim(self):
        self.data["slides"][0]["title"]="38% 的新访客"
        self.start(mode="quick",data=self.data)
        self.call("lock_content",locks=["brand","data"])
        d=self.call("resume_project")["data"]
        d["slides"][0]["title"]="83% 的新访客"
        d["design"]="product-launch"
        self.assertEqual(set(self.call("verify_changes",data=d)["violations"]),{"brand","data"})

    def test_custom_mix_does_not_change_source(self):
        self.start(mode="design",data=self.data)
        selected=self.call("propose_design",design="chinese-modern",design_map={"data-hero":"premium-black"})
        html=Path(selected["selected"]).read_text()
        self.assertIn('data-design="premium-black"',html)
        self.assertIn('data-design="chinese-modern"',html)
        self.assertEqual(self.call("resume_project")["data"]["cover_notes"],"SECRET-COVER")
