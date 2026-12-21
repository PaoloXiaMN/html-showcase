"""Zero-dependency unittest suite for html_showcase."""

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from html_showcase import exporter, mcp_server, renderer, themes
from html_showcase.templates import TEMPLATE_REGISTRY


class TestExamplesAndTemplates(unittest.TestCase):
    def test_all_8_templates_have_examples_and_render_cleanly(self):
        ex_dir = ROOT / "examples"
        tpl_map = {
            "kpi-dashboard.json": "kpi-dashboard",
            "comparison-matrix.json": "comparison-matrix",
            "client-full-showcase.json": "client-proposal",
            "client-proposal.json": "client-proposal",
            "diagnostic-report.json": "diagnostic-report",
            "executive-brief.json": "executive-brief",
            "roadmap-blueprint.json": "roadmap-blueprint",
            "freeform.json": "freeform",
            "slide-deck.json": "slide-deck",
            "digital-employee-keynote.json": "slide-deck",
            "visual-hammer-reel.json": "slide-deck",
            "tech-keynote-v07.json": "slide-deck",
        }
        covered_templates = set()
        for fname, tpl in tpl_map.items():
            path = ex_dir / fname
            self.assertTrue(path.exists(), f"Missing example: {fname}")
            data = json.loads(path.read_text(encoding="utf-8"))
            theme = "tech-keynote" if "v07" in fname else "consulting-navy"
            res = renderer.render_document(tpl, data, theme=theme, base_dir=str(ex_dir))
            self.assertTrue(res["ok"], f"{fname} failed validation: {res['errors']}")
            self.assertEqual(res["errors"], [])
            covered_templates.add(tpl)

        self.assertEqual(covered_templates, set(TEMPLATE_REGISTRY.keys()))

    def test_slide_deck_channel_isolation_and_dynamic_target_sec(self):
        data = {
            "title": "隔离测试",
            "duration": "10 分钟",
            "slides": [{"title": "第一页", "bullets": ["要点 A", "要点 B"]}],
        }
        res = renderer.render_document("slide-deck", data, theme="tech-keynote")
        html_out = res["html"]
        self.assertIn("html-showcase-presenter-' + sessionId", html_out)
        self.assertIn("targetSec: targetSec", html_out)
        self.assertIn("var targetSec = 600;", html_out)
        self.assertNotIn("new BroadcastChannel('html-showcase-presenter')", html_out)


class TestRendererSecurityAndAssets(unittest.TestCase):
    def test_extra_css_cannot_break_out_of_style_tag(self):
        res = renderer.render_document(
            "freeform",
            {
                "title": "CSS Guard",
                "html": "<p>Safe</p>",
                "extra_css": "body { color: red; }</style><script>alert(1)</script><style>",
            },
        )
        self.assertTrue(res["ok"])
        self.assertNotIn("</style><script>alert(1)</script>", res["html"])

    def test_validate_catches_svg_external_image(self):
        bad_html = '<!DOCTYPE html><html><head><title>T</title></head><body><svg><image href="https://example.com/a.png"/></svg></body></html>'
        res = renderer.validate_html(bad_html)
        self.assertFalse(res["ok"])
        self.assertTrue(any("外部资源" in e for e in res["errors"]))

    def test_embed_local_images_covers_img_svg_and_css_url_and_warns_on_large(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            tiny_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
            (p / "icon.png").write_bytes(tiny_png)
            big_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * (renderer.LARGE_IMAGE_WARN_BYTES + 10)
            (p / "huge.png").write_bytes(big_png)

            sample = (
                '<img src="icon.png"/>'
                '<svg><image xlink:href="icon.png"/></svg>'
                '<div style="background:url(huge.png)"></div>'
            )
            res = renderer.embed_local_images(sample, base_dir=tmp)
            self.assertEqual(res["embedded_count"], 3)
            self.assertNotIn('src="icon.png"', res["html"])
            self.assertNotIn('xlink:href="icon.png"', res["html"])
            self.assertNotIn("url(huge.png)", res["html"])
            self.assertTrue(any("体积较大" in w for w in res["warnings"]))


class TestThemesAndExporter(unittest.TestCase):
    def test_brand_theme_wcag_contrast_light_and_dark(self):
        light_t = themes.synthesize_brand_theme("#FACC15", base_theme="consulting-navy")
        self.assertGreaterEqual(themes.contrast_ratio(light_t["accent_ink"], "#FFFFFF"), 4.5)

        dark_t = themes.synthesize_brand_theme("#1E3A8A", base_theme="tech-keynote")
        self.assertGreaterEqual(themes.contrast_ratio(dark_t["accent"], dark_t["surface"]), 4.5)

    def test_find_chrome_handles_permission_error(self):
        with mock.patch("html_showcase.exporter.Path.exists", side_effect=PermissionError("denied")):
            self.assertIsNone(exporter.find_chrome())

    def test_export_html_rejects_invalid_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "a.html"
            f.write_text("<html><body></body></html>", encoding="utf-8")
            with self.assertRaises(ValueError):
                exporter.export_html(str(f), fmt="png", page=0)


class TestMcpServer(unittest.TestCase):
    def test_tools_list_includes_doctor_and_render_audit_export_params(self):
        resp = mcp_server._handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = {t["name"]: t for t in resp["result"]["tools"]}
        self.assertIn("doctor", tools)
        render_props = tools["render_html"]["inputSchema"]["properties"]
        self.assertIn("audit", render_props)
        self.assertIn("export", render_props)
        export_props = tools["export_asset"]["inputSchema"]["properties"]
        self.assertIn("page", export_props)
        self.assertIn("all_slides", export_props)

    def test_stdio_recovers_from_malformed_json_and_reordered_headers(self):
        body_ok = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"}).encode("utf-8")
        # 1) Malformed newline JSON, 2) Content-Type before Content-Length frame
        raw_in = (
            b"{bad json\n"
            + b"Content-Type: application/vscode-jsonrpc; charset=utf-8\r\n"
            + f"Content-Length: {len(body_ok)}\r\n\r\n".encode("ascii")
            + body_ok
        )
        out_buf = io.BytesIO()
        mcp_server.serve_stdio(stdin=io.BytesIO(raw_in), stdout=out_buf)
        output = out_buf.getvalue().decode("utf-8")
        self.assertIn('"-32700"' if False else "-32700", output)
        self.assertIn('"id": 7', output)


class TestNewDiagramsAndMotion(unittest.TestCase):
    def test_span_compare_and_review_gate_render_and_infer(self):
        data = {
            "title": "新图示与动效回归",
            "slides": [
                {
                    "title": "管理跨度对比",
                    "diagram": {
                        "left": {"title": "传统：1→8", "count": 8},
                        "right": {"title": "混合：1→5+30AI", "humans": 5, "ai_per_human": 6},
                    },
                },
                {
                    "title": "多源变更审阅门",
                    "diagram": {
                        "sources": ["单元 A", "单元 B", "夜间 AI"],
                        "gate_title": "标准变更审阅单",
                        "items": [
                            {"text": "1. 生成初稿"},
                            {"text": "2. 引用制度"},
                            {"text": "3. 异常标红项", "highlight": True},
                        ],
                        "outcome_title": "进入正式执行",
                        "outcome_lines": ["批注自动沉淀", "转为公司规则"],
                    },
                },
            ],
        }
        res = renderer.render_document("slide-deck", data, theme="tech-keynote")
        self.assertTrue(res["ok"], res["errors"])
        out = res["html"]
        self.assertIn("传统：1→8", out)
        self.assertIn("混合：1→5+30AI", out)
        self.assertIn("anim-sweep", out)
        self.assertIn("anim-arrow-nudge", out)
        self.assertIn("anim-score-pop", out)
        self.assertIn("html.static-export .anim-sweep", out)


if __name__ == "__main__":
    unittest.main()
