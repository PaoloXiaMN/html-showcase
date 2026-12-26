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
        self.assertEqual(len(DESIGNS), 15)
        self.assertEqual(len({design_css(n) for n in DESIGNS}), 15)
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

    def test_optional_layout_css(self):
        deck = {"title": "Test", "slides": [{"title": "A"}]}
        basic = render_document("slide-deck", deck)["html"]
        for block in (".media-frame {", ".slide-section {", ".data-hero {",
                      "window.execToggleCheck =", "window.execSwitchTab =", ".doc-footer {"):
            self.assertNotIn(block, basic)
        self.assertIn(".hero-confidential {", basic)
        self.assertIn("html.static-export .slide", basic)
        self.assertIn("prefers-reduced-motion", basic)
        chapter = dict(layout="chapter", title="Chapter")
        metric = dict(layout="hero-metric", title="Metric", metric={"value": "1"})
        media = dict(title="Photo", media={"src": "data:image/png;base64,AAAA"})
        deck.update(slides=[chapter, metric, media], design_map={"section": "swiss-grid"})
        html = render_document("slide-deck", deck)["html"]
        for block in (".media-frame {", ".slide-section {", ".data-hero {"):
            self.assertIn(block, html)

    def test_widget_dependencies(self):
        for file, template, tabs, checklist in (
            ("examples/client-full-showcase.json", "client-proposal", True, False),
            ("tests/projection-example.json", "slide-deck", False, True),
            ("examples/freeform.json", "freeform", True, True),
        ):
            html = render_document(template, json.loads((ROOT/file).read_text()))["html"]
            self.assertEqual("window.execSwitchTab =" in html, tabs)
            self.assertEqual(".exec-tab-btn {" in html, tabs)
            self.assertEqual("window.execToggleCheck =" in html, checklist)
            self.assertEqual("function updateChecklist(" in html, checklist)
            self.assertEqual(".exec-chk-box {" in html, checklist)

    def test_gallery_shares_assets_and_preserves_source(self):
        logo = "data:image/png;base64," + "QUJD" * 128
        preview_designs(dict(self.deck, logo=logo), self.out, gallery=True)
        html = self.out.read_text()
        self.assertEqual(html.count(logo), 1)
        payload = html.split("const [pages,designs,lines]=", 1)[1]
        (pages, entries, lines), _ = json.JSONDecoder().raw_decode(payload)
        self.assertEqual(len(entries), len(DESIGNS))
        for name, _, _, ids in entries:
            frame = "".join(lines[i] for i in ids)
            self.assertIn(logo, frame)
            self.assertIn(design_css(name), frame)
            self.assertEqual(frame.count('<section class="slide'), len(pages))
            self.assertNotIn("<script>", frame)

    def test_gallery(self):
        r = preview_designs(self.deck, self.out, gallery=True)
        self.assertEqual(r["designs"], list(DESIGNS))
        self.assertTrue(validate_html(self.out.read_text())["ok"])
