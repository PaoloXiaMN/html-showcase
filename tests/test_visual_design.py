import json
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.decks import operate
from html_showcase.designs import DESIGNS, design_css
from html_showcase.mcp_server import _call_tool
from html_showcase.renderer import render_document, validate_html
from html_showcase.studio import sample, preview_designs
from html_showcase.workflow import deliver


class DesignTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)/"demo.html"
        self.deck = json.loads((ROOT/"examples/studio.json").read_text())

    def test_catalog(self):
        self.assertEqual(len(DESIGNS), 10)
        self.assertEqual(len({design_css(n) for n in DESIGNS}), 10)
        self.assertEqual(_call_tool("list_templates", {})["designs"], DESIGNS)
        for name, (_, theme, _) in DESIGNS.items():
            r = deliver(dict(template="slide-deck", data=self.deck, output_path=str(self.out),
                             design=name, no_date_stamp=True))
            self.assertTrue(r["ok"])
            self.assertEqual(r["theme"], theme)
            self.assertIn(design_css(name), self.out.read_text())
        self.assertNotIn("design", self.deck)

    def test_theme_and_source(self):
        args = dict(template="slide-deck", data=self.deck, output_path=str(self.out),
                    design="swiss-grid", theme="editorial", save_source=True)
        r = _call_tool("render_html", args)
        self.assertEqual(r["theme"], "editorial")
        src = json.loads(Path(r["source_path"]).read_text())
        self.assertEqual(src["design"], "swiss-grid")
        self.assertEqual(src["_showcase"]["theme"], "editorial")
        self.assertNotIn("studio-pair", render_document("slide-deck", self.deck)["html"])

    def test_omit_notes_and_choose_evidence(self):
        self.deck["cover_notes"] = "private-1"
        self.deck["slides"][0]["notes"] = "private-2"
        self.deck["slides"].insert(1, {"title":"我的观点","bullets":["A","B"]})
        original = deepcopy(self.deck)
        r = _call_tool("preview_designs", dict(data=self.deck, output_path=str(self.out)))
        self.assertEqual(len(r["designs"]), 3)
        self.assertEqual(r["pages"], [1,2,3])
        text = Path(r["output_path"]).read_text()
        self.assertNotIn("private-", text)
        self.assertNotIn("下一站，把夜读带到地铁口", text)
        self.assertTrue(validate_html(text)["ok"])
        self.assertEqual(original, self.deck)

    def test_no_fabricated_pages(self):
        self.deck["slides"] = [{"title":"only"}]
        self.deck["omit_cover"] = True
        self.assertEqual(sample(self.deck)[1], [1])
        self.deck["slides"].insert(0, {"layout":"cover","title":"explicit"})
        self.assertEqual(sample(self.deck)[1], [1,2])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            preview_designs(self.deck, self.out, ["swiss-grid"] * 3)
        with self.assertRaises(ValueError):
            preview_designs(self.deck, self.out.with_suffix(".json"))
        with self.assertRaises(ValueError):
            render_document("slide-deck", dict(self.deck, design="missing"))
        self.assertFalse(self.out.exists())

    def test_review_run_and_density(self):
        self.deck["slides"] = [{"title":"观点", "cards":[{"body":"短"}], "notes":"x"*900} for _ in range(4)]
        self.deck["slides"][2]["cards"][0]["body"] = "信息"*180
        self.deck["slides"].append({"title":"结束","bullets":["go"]})
        v = operate("review_deck", dict(data=self.deck))["visual_review"]
        self.assertEqual([i["kind"] for i in v["issues"]], ["repeat","density"])
        self.assertEqual((v["issues"][0]["start"],v["issues"][0]["end"]), (2,5))
        self.assertEqual(v["issues"][1]["page"],4)

    def test_gallery(self):
        r = preview_designs(self.deck, self.out, gallery=True)
        self.assertEqual(r["designs"], list(DESIGNS))
        self.assertTrue(validate_html(self.out.read_text())["ok"])
