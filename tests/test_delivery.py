"""Data fidelity, stable editing and delivery policy regression tests."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase import cli, exporter, mcp_server
from html_showcase.decks import operate, normalize, STYLES
from html_showcase.diagrams import render_review_gate_diagram, render_review_slip_diagram, render_span_compare_diagram
from html_showcase.renderer import render_document
from html_showcase.workflow import deliver


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.html = self.tmp / "deck.html"
        self.data = {"title": "测试", "slides": [{"title": "A"}, {"title": "B"}]}

    def test_catalog_compatibility(self):
        for schema in (False, True):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(cli.main(["templates"] + (["--schema"] if schema else [])), 0)
            local = json.loads(output.getvalue())
            remote = mcp_server._call_tool("list_templates", {"include_schema": schema})
            self.assertIn("chrome_binary", remote)
            self.assertEqual(local["chart_types"], remote["chart_types"])
            for key, template in remote["templates"].items():
                self.assertEqual("schema" in template, schema)
                self.assertEqual(local["templates"][key], {"schema": None, **template})

    def test_shared_audit_keeps_failure_and_metrics(self):
        self.html.write_text("<html><title>Test</title><body></body></html>")
        visual = dict(ok=False, score=65, errors=["overflow"], warnings=[], metrics=[{"page": 1}])
        output = io.StringIO()
        with patch("html_showcase.checks.audit_html", return_value=visual):
            with redirect_stdout(output):
                self.assertEqual(cli.main(["audit", str(self.html)]), 1)
            report = mcp_server._call_tool("audit_html", {"html_path": str(self.html)})
        self.assertEqual(json.loads(output.getvalue()), report)
        self.assertEqual(report["visual_errors"], visual["errors"])
        self.assertEqual(report["metrics"], visual["metrics"])

    def test_doctor_without_browser(self):
        output = io.StringIO()
        with patch("html_showcase.checks.find_chrome", return_value=None):
            with redirect_stdout(output):
                self.assertEqual(cli.main(["doctor"]), 2)
            report = mcp_server._call_tool("doctor", {})
        self.assertFalse(report["ok"])
        self.assertEqual(json.loads(output.getvalue())["chrome_error"], report["chrome_error"])

    def test_resolve_once_and_keep_fragment_api(self):
        from html_showcase import themes
        from html_showcase.templates import render_slide_deck
        data = dict(self.data, brand_theme={"accent": "#004488"})
        with patch.object(themes, "synthesize_brand_theme", wraps=themes.synthesize_brand_theme) as build:
            result = render_document("slide-deck", data)
            self.assertEqual(build.call_count, 1)
        self.assertIn(render_slide_deck(data, "editorial"), result["html"])

    def test_chart_aliases_keep_width_and_rendering(self):
        from html_showcase.charts import render_chart, WIDE_DIAGRAM_TYPES
        for alias, kind in [("contrast", "before-after"), ("handoff", "swimlane"),
                            ("layers", "architecture"), ("cycle", "flywheel"),
                            ("matrix-2x2", "quadrant"), ("self-test", "checklist"),
                            ("slip", "review-slip"), ("org-span", "span-compare"),
                            ("approval-gate", "review-gate"), ("bullet", "bullet-target")]:
            spec = dict(left={"count": 2}, right={"humans": 1, "ai_per_human": 2},
                        sources=[{"title": "A"}], items=[{"text": "A", "label": "A", "value": 5}])
            colors = ["#101010", "#DD4422"]
            self.assertEqual(alias in WIDE_DIAGRAM_TYPES, kind in WIDE_DIAGRAM_TYPES)
            self.assertEqual(render_chart(dict(spec, type=alias), colors),
                             render_chart(dict(spec, type=kind), colors))

    def test_large_team(self):
        text = render_span_compare_diagram({"left": {"count": 15}, "right": {"humans": 10, "ai_per_human": 1}})
        for value in ("15 位", "10 位", "10 个 AI"):
            self.assertIn(value, text)
        with self.assertRaises(ValueError):
            render_span_compare_diagram({"left": {"count": -1}})

    def test_review_requires_inputs(self):
        with self.assertRaises(ValueError):
            render_review_gate_diagram({"gate_title": "测试"})
        text = render_review_slip_diagram({"before_value": 0})
        self.assertIn(">0<", text)
        for sample in ("420 条", "1,200", "2,400", "触碰阈值"):
            self.assertNotIn(sample, text)

    def test_review_capacity(self):
        for key, count in [("sources", 5), ("items", 6), ("outcome_lines", 3)]:
            spec = {"sources": ["A"], "items": ["B"], key: ["C"] * count}
            with self.assertRaisesRegex(ValueError, key):
                render_review_gate_diagram(spec)

    def test_schema_path(self):
        with self.assertRaisesRegex(ValueError, r"slides\[0\].bullets"):
            render_document("slide-deck", {"title": "x", "slides": [{"bullets": "oops"}]})

    def test_page_range_and_format(self):
        render_document("slide-deck", self.data, output_path=str(self.html))
        for fmt, page, all_slides in [("png", 4, False), ("png", 1, True), ("pdf", 1, False), ("pdf", None, True)]:
            with self.assertRaises(ValueError):
                exporter.export_html(str(self.html), fmt, page=page, all_slides=all_slides)

    def test_audit_error_mcp(self):
        args = dict(template="slide-deck", data=self.data, export="pdf", output_path=str(self.html))
        with patch("html_showcase.workflow.audit_html", return_value={"ok": False}), patch("html_showcase.workflow.export_html") as export:
            res = mcp_server._handle_request({"id": 2, "method": "tools/call", "params": {"name": "render_html", "arguments": args}})
            self.assertTrue(res["result"]["isError"])
            export.assert_not_called()

    def test_repair_cap(self):
        self.data["slides"][0]["bullets"] = [str(i) for i in range(40)]
        audit = {"ok": False, "errors": [{"type": "vertical-overflow", "page": 2}], "warnings": []}
        with patch("html_showcase.workflow.audit_html", return_value=audit) as checker:
            result = deliver(dict(template="slide-deck", data=self.data, auto_fix=True, export="pdf", output_path=str(self.html)))
            self.assertEqual(checker.call_count, 4)
            self.assertTrue(result["export_blocked"])
            self.assertEqual(len(self.data["slides"]), 2)

    def test_plan_styles_and_evidence(self):
        for style in STYLES:
            planned = operate("plan_deck", {"title": "议题", "outline": ["第一节", {"title": "结果", "metric": {"value": 0}}], "style": style})
            slides = planned["data"]["slides"]
            self.assertEqual(planned["needs_evidence"], [slides[2]["id"]])
            self.assertEqual(slides[2]["layout"], "data-hero")
            self.assertTrue(render_document("slide-deck", planned["data"])["ok"])

    def test_edit_and_diff(self):
        deck = normalize(self.data)
        a, b = [s["id"] for s in deck["slides"]]
        copy = operate("update_slide", dict(data=deck, id=a, patch={"title": "C"}))["data"]
        copy = operate("insert_slide", dict(data=copy, after_id=a, slide={"id": "new", "title": "new"}))["data"]
        self.assertEqual(copy["slides"][1]["id"], "new")
        copy = operate("reorder_slides", dict(data=copy, order=[b, a, "new"]))["data"]
        result = operate("compare_versions", dict(data=deck, other=copy))
        self.assertEqual(result["changed"], {a: ["title"]})
        self.assertEqual(result["added"], ["new"])
        self.assertTrue(result["reordered"])
        self.assertEqual(deck["slides"][0]["title"], "A")
        with self.assertRaises(ValueError):
            operate("reorder_slides", dict(data=deck, order=[a, a]))

    def test_brand_filename(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["brand", "--accent", "#2255AA", "-o", str(self.tmp/"theme.json"),
                                       "--design-md", str(self.tmp/"DESIGN.md")]), 0)
        self.assertEqual(len(list(self.tmp.glob("????-??-?? *"))), 2)

    def test_source_round_trip(self):
        args = dict(template="slide-deck", data=self.data, output_path=str(self.html), save_source=True)
        saved = deliver(dict(args, theme="tech-keynote"))
        data = json.loads(Path(saved["source_path"]).read_text())
        again = deliver(dict(args, data=data))
        self.assertEqual(again["theme"], "tech-keynote")
        self.assertNotEqual(again["source_path"], saved["source_path"])

    def test_config_matches_tools(self):
        tools = {t["name"] for t in mcp_server.TOOLS}
        config = json.loads((ROOT/"mcp_config.template.json").read_text())
        self.assertEqual(set(config["mcpServers"]["html-showcase"]["tools"]), tools)
