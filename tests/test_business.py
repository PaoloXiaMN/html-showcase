import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.business import LAYOUTS, metric
from html_showcase.advisor import directions, questions
from html_showcase.renderer import render_document


class Business(unittest.TestCase):
    def setUp(self):
        self.deck=json.loads((ROOT/"examples/enterprise-ai.json").read_text())

    def test_layouts(self):
        self.assertEqual(set(LAYOUTS), {s["layout"] for s in self.deck["slides"]})
        html=render_document("slide-deck", self.deck)["html"]
        self.assertEqual(html.count('class="slide biz '),12)
        self.assertIn("+50.0%",html)
        self.assertIn("-83.3%",html)

    def test_guard(self):
        for n in [0, -1, True, "bad"]:
            with self.assertRaises(ValueError):
                metric(dict(layout="impact",calculate="roi",cost=n,benefit=11),[])
        self.deck["slides"][2]["items"][0]["value"]=-3
        with self.assertRaises(ValueError):
            render_document("slide-deck",self.deck)

    def test_interview(self):
        b=dict(title="企业客户",audience="董事会",goal="试点",minutes=15)
        q=questions(dict(brief=b,mode="consultant",skipped=[]))
        self.assertEqual([x["key"] for x in q],["pain","decision","baseline"])
        self.assertEqual(directions(b)[0],"executive-tech")
        self.assertEqual(directions(dict(b,visual="架构"))[0],"engineering-blueprint")

    def test_escape(self):
        self.deck["slides"][4]["items"][0]["desc"]="<bad>"
        self.assertIn("&lt;bad&gt;",render_document("slide-deck",self.deck,base_dir=str(ROOT/"examples"))["html"])

    def test_walkthrough(self):
        html=render_document("slide-deck",self.deck,base_dir=str(ROOT/"examples"))["html"]
        self.assertEqual(html.count('class="walk-context"'),3)
        self.assertIn("prefers-reduced-motion",html)
        self.assertIn("data:image/svg+xml;base64,",html)
        self.assertIn("最终审批仍在原系统完成",html)
        self.deck["slides"][5]["items"][0]["detail"]=""
        with self.assertRaises(ValueError):
            render_document("slide-deck",self.deck)

    def test_pins(self):
        slide=self.deck["slides"][7]
        slide["image"]="assets/preview.jpg"
        for it in slide["items"]:
            it.update(x=30,y=40)
        html=render_document("slide-deck",self.deck,base_dir=str(ROOT))["html"]
        self.assertIn('src="data:image/jpeg;base64,',html)
        slide["items"][0]["x"]="0; color:red"
        with self.assertRaises(ValueError):
            render_document("slide-deck",self.deck)
