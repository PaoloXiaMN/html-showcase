import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.decks import operate
from html_showcase.workflow import deliver
from html_showcase.projection import clauses, signal
from html_showcase.renderer import render_document


class Projection(unittest.TestCase):
    def setUp(self):
        self.deck = json.loads((ROOT / "tests/projection-example.json").read_text())

    def render(self):
        return render_document("slide-deck", self.deck, "consulting-navy")["html"]

    def test_static_slide_transition(self):
        self.assertIn("html.static-export .slide { transition: none !important; }", self.render())

    def test_breaks(self):
        self.assertEqual(clauses("核对；再签发。", 16), "核对；<br>再签发。")
        self.assertEqual(clauses("核对；再签发。", 16, "off"), "核对；再签发。")
        self.assertEqual(clauses("<a>\n&", 9), "&lt;a&gt;<br>&amp;")
        self.assertEqual(clauses("企业 AI 2.0", 7), "企业 AI 2.0")

    def test_render(self):
        html = self.render()
        self.assertNotIn('<p class="cover-sub">', html)
        self.assertIn('真实需求；<br>交付负责人', html)
        self.assertIn('负责人确认。', html)
        self.assertIn('class="phase-icon"', html)
        self.assertIn('data-phase="forecast"', html)
        self.assertIn('data-size="roomy"', html)
        self.assertEqual(html.count('class="dh-sup-item"'), 2)
        for color in ("green", "amber", "red"):
            self.assertIn('class="card" data-signal="' + color + '"', html)

    def test_review_preserves_source(self):
        self.deck["show_subtitle"] = True
        self.deck["slides"][1]["support"].append({"value":"3","label":"其他"})
        snapshot = json.dumps(self.deck)
        result = operate("review_deck", {"data":self.deck})
        self.assertEqual(len(result["layout_tips"]), 2)
        self.assertIn("第 3 页", result["layout_tips"][1])
        self.assertEqual(self.render().count('class="dh-sup-item"'), 3)
        self.assertEqual(snapshot, json.dumps(self.deck))

    def test_explicit_cover_and_guided_flow(self):
        self.deck["slides"].insert(0, {"layout":"cover", "title":"试点", "show_subtitle":False, "subtitle":"不展示"})
        self.deck["slides"][3]["callout"] = "结论"
        html = self.render()
        self.assertNotIn('<p class="cover-sub">', html)
        self.assertIn('data-size="guided"', html)
        self.assertEqual(signal({"eyebrow":"REDWOOD"}), "")
        self.assertEqual(signal({"signal":"green","eyebrow":"RED"}), "green")

    def test_audience_html(self):
        self.deck.pop("include_notes")
        self.deck["cover_notes"] = "PRIVATE_COVER_72"
        self.deck["slides"][0]["notes"] = "PRIVATE_SLIDE_72"
        self.assertIn("PRIVATE_COVER_72", self.render())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audience.html"
            result = deliver(dict(template="slide-deck", data=self.deck, no_notes=True,
                                  save_source=True, no_date_stamp=True, output_path=str(path)))
            self.assertTrue(result["ok"])
            self.assertFalse(result["notes_included"])
            self.assertNotIn("PRIVATE_", path.read_text())
            self.assertIn("PRIVATE_SLIDE_72", Path(result["source_path"]).read_text())
            self.assertNotIn("include_notes", self.deck)
            self.assertIn("模拟基线", path.read_text())

    def test_explicit_cover_notes(self):
        self.deck["slides"].insert(0, dict(layout="cover",title="客户版",notes="PRIVATE_42"))
        self.assertNotIn("PRIVATE_42", self.render())
        self.deck["include_notes"] = True
        self.assertIn("PRIVATE_42", self.render())

    def test_reading_options(self):
        for mode in ("slides", "scroll", "mobile"):
            self.deck["start_view"] = mode
            html = self.render()
            self.assertIn("get('view') || '" + mode + "'", html)
            self.assertIn('id="readToggle"', html)
            self.assertIn('id="inkUndo"', html)
