import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.director import WEIGHTS
from html_showcase.mcp_server import _call_tool


class Cycle(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.deck=dict(title="提案",omit_cover=True,slides=[dict(title="成本 24 万元",bullets=["原始资料"])])
        _call_tool("start_project",dict(project_dir=tmp.name,title="提案",data=self.deck))
        def screenshot(path,*args,**kwargs):
            image=Path(path).with_suffix(".png")
            image.touch()
            return {"output_paths":[str(image)]}
        for method,kwargs in [("export_html",dict(side_effect=screenshot)),("audit_html",dict(return_value={"score":100,"ok":True}))]:
            mock=patch("html_showcase.exporter."+method,**kwargs)
            mock.start()
            self.addCleanup(mock.stop)
        self.id=None

    def run_step(self,action,**kw):
        if action!="start":
            kw.setdefault("cycle_id",self.id)
        result=_call_tool("quality_cycle",dict(project_dir=str(self.root),action=action,**kw))
        if action=="apply":
            return result
        r=result["cycle"]
        self.id=r["id"]
        self.review=r["review_id"]
        return r

    def score(self,loss,**kw):
        ratings={k:dict(points=v,notes=[dict(page=1,reason="证据待核实",fix="补正式报价")]) for k,v in WEIGHTS.items()}
        ratings["商业逻辑"]["points"]-=loss
        return self.run_step("score",review_id=self.review,ratings=ratings,**kw)

    def test_best_and_limit(self):
        original=(self.root/"deck.json").read_bytes()
        r=self.run_step("start")
        self.assertEqual(r["target"],90)
        self.score(20)
        self.score(13,scope="business",patches={"1":{"title":"计划成本 24 万元"}})
        self.score(18,scope="business",patches={"1":{"title":"预算 24 万元"}})
        r=self.score(13)
        self.assertEqual((r["best"],r["status"]),(1,"limit"))
        self.assertEqual(original,(self.root/"deck.json").read_bytes())
        self.assertTrue(Path(r["report"]).exists())
        with self.assertRaises(ValueError):
            self.run_step("apply",review_id=self.review)
        self.run_step("apply",review_id=r["best_id"])
        self.assertEqual(json.loads(Path(r["best_data"]).read_text()),json.loads((self.root/"deck.json").read_text()))

    def test_guard_and_resume(self):
        self.run_step("start")
        with self.assertRaises(ValueError):
            self.score(17,scope="business",patches={"1":{"title":"成本 18 万元"}})
        self.assertEqual(self.run_step("status")["status"],"ready")
        with self.assertRaises(ValueError):
            self.run_step("next",target=80)
        r=self.run_step("stop",stop_reason="缺报价")
        self.assertEqual(r["best"],0)

    def test_no_rescore(self):
        self.run_step("start")
        self.assertEqual(self.score(10)["status"],"reached")
        with self.assertRaises(ValueError):
            self.score(5)

    def test_stale(self):
        self.run_step("start")
        _call_tool("lock_content",dict(project_dir=str(self.root),locks=["text"]))
        with self.assertRaises(ValueError):
            self.score(12)

    def test_invalid_target(self):
        for opts in [dict(max_rounds=4),dict(target=101),dict(target=True)]:
            with self.assertRaises(ValueError):
                self.run_step("start",**opts)
