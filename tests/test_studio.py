import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.decks import operate
from html_showcase.mcp_server import _call_tool
from html_showcase.workflow import deliver


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.params = dict(title="复盘", style="executive", goal="确认试点范围", audience="管理层",
                           duration_sec=180, outline=[{"title": "核心数据", "time": "1 分钟", "metric": {"value": 0}},
                                                      {"title": "行动", "bullets": ["A", "B", "C"]}])
        self.plan = operate("plan_deck", self.params)
        self.deck = self.plan["data"]
        self.key = self.deck["slides"][-1]["id"]

    def test_timing(self):
        self.assertEqual(self.plan["total_sec"], 180)
        self.assertEqual(self.plan["storyboard"][1]["seconds"], 60)
        self.assertEqual(self.plan["needs_evidence"], [self.deck["slides"][1]["id"]])
        self.assertEqual(self.plan["storyboard"][-1]["role"], "确认行动")
        self.assertEqual(operate("review_deck", {"data": self.deck})["warnings"], [])

    def test_compound_time(self):
        self.params["outline"][0]["time"] = "1 分 15 秒"
        plan = operate("plan_deck", self.params)
        self.assertEqual(plan["storyboard"][1]["seconds"], 75)
        self.assertEqual(plan["total_sec"], 180)

    def test_split_timing(self):
        result = operate("split_slide", dict(data=self.deck, id=self.key, cut=2))
        self.assertEqual(operate("review_deck", {"data": result["data"]})["total_sec"], 180)

    def test_short_budget(self):
        with self.assertRaises(ValueError):
            operate("plan_deck", dict(self.params, duration_sec=61))

    def test_markdown(self):
        deck = operate("plan_deck", dict(self.params, outline="## 问题\n- 第一项\n- 第二项\n## 决策"))["data"]
        self.assertEqual(deck["slides"][1]["bullets"], ["第一项", "第二项"])

    def test_snapshots(self):
        args = dict(project_dir=str(self.root))
        version = operate("save_version", dict(args, data=self.deck, label="第一稿"))
        second = operate("save_version", dict(args, data=self.deck))
        self.assertNotEqual(version["version_id"], second["version_id"])
        self.assertEqual(len(operate("list_versions", args)["versions"]), 2)
        opts = dict(args, version_id=version["version_id"], output_path=str(self.root / "restored.json"))
        result = operate("restore_version", opts)
        self.assertEqual(json.loads(Path(result["output_path"]).read_text()), self.deck)
        with self.assertRaises(ValueError):
            operate("restore_version", opts)

    def test_edit(self):
        args = dict(data=self.deck, id=self.key)
        split = operate("split_slide", dict(args, cut=1))["data"]["slides"]
        self.assertEqual(split[-2]["bullets"] + split[-1]["bullets"], ["A", "B", "C"])
        self.assertNotEqual(split[-2]["id"], split[-1]["id"])
        dup = operate("duplicate_slide", args)["data"]
        self.assertNotEqual(dup["slides"][-1]["id"], self.key)
        self.assertEqual(operate("delete_slide", dict(data=dup, id=dup["slides"][-1]["id"]))["data"], self.deck)

    def test_brand(self):
        kit = _call_tool("extract_brand_theme", dict(accent="#005037", logo=str(ROOT / "assets/logo.svg")))["brand_kit"]
        res = deliver(dict(template="slide-deck", data=self.deck, brand_kit=kit,
                           output_path=str(self.root/"deck.html"), save_source=True))
        self.assertTrue(res["ok"])
        self.assertIn("data:image/svg+xml;base64,", Path(res["output_path"]).read_text())
        self.assertEqual(json.loads(Path(res["source_path"]).read_text())["brand_theme"], kit["brand_theme"])

    def test_comparison(self):
        new = operate("delete_slide", dict(data=self.deck, id=self.key))["data"]
        report = operate("compare_versions", dict(data=self.deck, other=new, report_path=str(self.root/"test.html")))
        self.assertIn('data-left="3" data-right="0"', Path(report["report_path"]).read_text())
        self.assertEqual(report["removed"], [self.key])
