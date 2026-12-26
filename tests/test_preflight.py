import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from html_showcase.preflight import evidence, visual, privacy
from html_showcase.workflow import deliver, export_checked
from html_showcase.renderer import render_document
from html_showcase.projects import project


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.deck = dict(title="项目", slides=[
            dict(title="一",layout="data-hero",metric=dict(label="周期",value="12",unit="天")),
            dict(title="二",layout="data-hero",metric=dict(label="周期",value="13",unit="天"))])

    def test_period_and_unit(self):
        def issues():
            return {f["type"]:f["pages"] for f in evidence(self.deck)["findings"]}
        self.assertEqual(issues()["value-conflict"],[2,3])
        second = self.deck["slides"][1]["metric"]
        second["unit"]="小时"
        self.assertIn("unit-conflict",issues())
        for key in ("period","scope","status"):
            second[key]="不同"
            self.assertNotIn("unit-conflict",issues())
            del second[key]

    def test_evidence_dependencies_and_status(self):
        self.deck["facts"] = dict(a=dict(value=1,status="pending"), b=dict(formula="a+2",unit="小时"))
        self.deck["slides"][1]["metric"].update(value="{{b.value}}",status="measured")
        findings={f["type"]:f["pages"] for f in evidence(self.deck)["findings"]}
        for k in ("pending","binding-status","binding-unit"):
            self.assertEqual(findings[k],[3])

    def test_measured_outlier(self):
        rows=[dict(page=i,title=dict(family="slide-title",x=64,y=40,font=36),
                   logo=dict(family="logo",x=22,y=22,width=50,height=18)) for i in range(1,4)]
        rows[1]["title"]["y"]+=12
        rows[1]["logo"]["width"]+=10
        self.assertEqual({f["type"]:f["pages"] for f in visual(rows)["findings"]},
                         {"title-y":[2],"logo-width":[2]})
        self.assertEqual(visual(rows[:1])["status"],"not-comparable")

    def test_private_quote_never_written_or_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"out.html"
            path.write_text("previous")
            secret="原始访谈记录 <内部>"
            self.deck.update(title=secret,facts=dict(a=dict(value=12, quote=secret)))
            result=deliver(dict(template="slide-deck",data=self.deck,no_notes=True,
                          output_path=str(path),no_date_stamp=True,export="pdf",force_export=True))
            self.assertFalse(result["ok"])
            self.assertTrue(result["export_blocked"])
            self.assertNotIn(secret,json.dumps(result,ensure_ascii=False))
            self.assertEqual(path.read_text(),"previous")

    def test_client_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"out.html"
            html=render_document("slide-deck",dict(self.deck,include_notes=False))["html"]
            self.assertEqual(privacy(html)["status"],"pass")
            path.write_text(html.replace('"include_notes":false','"include_notes":false,"cover_notes":"secret"'))
            self.assertTrue(export_checked(dict(html_path=str(path),format="pdf",force_export=True))["export_blocked"])

    def test_internal_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            opts=dict(project_dir=tmp)
            project("start_project",dict(opts,mode="quick",title="项目",data=self.deck))
            result=project("deliver_project",dict(opts,pdf=False,audit=False))
            text=Path(result["preflight_path"]).read_text()
            self.assertIn("第 2、3 页",text)
            self.assertIn("跨页版式 · 未执行",text)
            self.assertIn("客户版脱敏 · 通过",text)
