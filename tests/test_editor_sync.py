"""Tests for layout tuning parameters, asset-deduped editable source, and HTML->JSON sync."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from html_showcase import cli, mcp_server
from html_showcase.editor_sync import extract_edited_data, sync_edited_html
from html_showcase.projects import project
from html_showcase.renderer import render_document
from html_showcase.workflow import repair


class EditorSyncAndLayoutTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.logo = "data:image/png;base64," + "QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVo=" * 6
        self.deck = {
            "title": "年度汇报",
            "subtitle": "利润与现金流优先",
            "logo": self.logo,
            "cover_notes": "封面私密讲稿",
            "slides": [
                {
                    "id": "s-content",
                    "layout": "content",
                    "title": "核心结论",
                    "lead": "聚焦高毛利标杆",
                    "cards": [
                        {"title": "动作一", "body": "严控定制比例"},
                        {"title": "动作二", "body": "提升自运转率"},
                        {"title": "动作三", "body": "沉淀评测资产"},
                    ],
                    "notes": "第一页内部备注",
                },
                {
                    "id": "s-biz",
                    "layout": "comparison",
                    "title": "改造前后效率对比",
                    "subtitle": "关键指标实测改善",
                    "unit": "小时",
                    "items": [
                        {"title": "改造前", "value": 12},
                        {"title": "改造后", "value": 3},
                    ],
                    "notes": "第二页内部备注",
                },
            ],
        }

    def test_no_base64_duplication_and_asset_restore(self):
        html_path = self.root / "deck.html"
        res = render_document("slide-deck", self.deck, output_path=str(html_path))
        self.assertTrue(res["ok"])
        raw = html_path.read_text(encoding="utf-8")
        self.assertEqual(raw.count(self.logo), 1)
        self.assertNotIn(str(self.root), raw)

        extracted = extract_edited_data(str(html_path))
        self.assertEqual(extracted["data"]["logo"], self.logo)
        self.assertEqual(extracted["data"]["cover_notes"], "封面私密讲稿")
        self.assertEqual(extracted["data"]["slides"][0]["notes"], "第一页内部备注")

    def test_no_notes_privacy_and_safe_master_merge(self):
        client_html = self.root / "client.html"
        client_data = dict(self.deck, include_notes=False)
        render_document("slide-deck", client_data, output_path=str(client_html))
        raw = client_html.read_text(encoding="utf-8")
        self.assertNotIn("封面私密讲稿", raw)
        self.assertNotIn("第一页内部备注", raw)
        self.assertNotIn("第二页内部备注", raw)

        # Simulate user editing a slide title & layout attribute in the client HTML
        edited = raw.replace('"title":"核心结论"', '"title":"更新后的核心结论","compact":true,"title_px":30')
        client_html.write_text(edited, encoding="utf-8")

        master_json = self.root / "master.json"
        master_json.write_text(json.dumps(self.deck, ensure_ascii=False), encoding="utf-8")
        out_json = self.root / "merged.json"

        synced = sync_edited_html(
            str(client_html),
            source_path=str(master_json),
            output_path=str(out_json),
            no_date_stamp=True,
        )
        self.assertTrue(synced["applied"])
        merged = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual(merged["slides"][0]["title"], "更新后的核心结论")
        self.assertTrue(merged["slides"][0]["compact"])
        self.assertEqual(merged["slides"][0]["title_px"], 30)
        # Master speaker notes preserved!
        self.assertEqual(merged["cover_notes"], "封面私密讲稿")
        self.assertEqual(merged["slides"][0]["notes"], "第一页内部备注")
        self.assertNotIn("include_notes", merged)

    def test_editable_false_omits_editor_and_source_script(self):
        html = render_document("slide-deck", dict(self.deck, editable=False))["html"]
        self.assertNotIn('id="hs-text-editor"', html)
        self.assertNotIn('id="hs-source-data"', html)

    def test_layout_parameters_render_on_standard_and_business_slides(self):
        tuned = json.loads(json.dumps(self.deck))
        tuned["slides"][0].update(zoom=0.92, title_px=29, compact=True, cards_layout="2", dark=True)
        tuned["slides"][1].update(zoom=0.96, title_px=36, compact=True, split_ratio="58:42", swap_cols=True)
        res = render_document("slide-deck", tuned)
        self.assertTrue(res["ok"])
        html = res["html"]
        self.assertIn("--stage-zoom:0.92;", html)
        self.assertIn("--slide-title-px:29px;", html)
        self.assertIn('class="grid grid-2"', html)
        self.assertIn('data-hs-split="58:42"', html)
        self.assertIn('data-hs-swap="1"', html)
        self.assertIn("slide biz biz-comparison slide-compact", html)

    def test_business_overflow_repair_uses_compact(self):
        audit = {"ok": False, "errors": [{"type": "vertical-overflow", "page": 3}], "warnings": []}
        candidate = json.loads(json.dumps(self.deck))
        actions = repair(candidate, audit)
        self.assertEqual(actions, [{"page": 3, "id": "s-biz", "action": "compact"}])
        self.assertTrue(candidate["slides"][1]["compact"])

    def test_project_sync_respects_locks_and_allows_layout_tuning(self):
        proj_dir = self.root / "proj"
        project("start_project", {"project_dir": str(proj_dir), "title": "年度汇报", "mode": "design", "data": self.deck})
        # Design mode automatically locks ["text", "data", "order", "notes"]
        html_path = self.root / "design.html"
        render_document("slide-deck", json.loads((proj_dir / "deck.json").read_text()), output_path=str(html_path))

        # 1. Pure layout tuning must NOT violate text/data/order/notes locks!
        raw = html_path.read_text(encoding="utf-8")
        tuned_html = self.root / "tuned.html"
        tuned_html.write_text(
            raw.replace('data-slide-id="s-content"', 'data-slide-id="s-content" data-hs-zoom="0.9" data-hs-title-px="28" data-hs-compact="1"'),
            encoding="utf-8",
        )
        res = mcp_server._call_tool(
            "sync_edited_html",
            {"html_path": str(tuned_html), "project_dir": str(proj_dir), "apply": True},
        )
        self.assertTrue(res["applied"])
        self.assertEqual(res["verify"]["violations"], [])
        saved_deck = json.loads((proj_dir / "deck.json").read_text(encoding="utf-8"))
        self.assertEqual(saved_deck["slides"][0]["zoom"], 0.9)
        self.assertEqual(saved_deck["slides"][0]["title_px"], 28)
        self.assertTrue(saved_deck["slides"][0]["compact"])
        self.assertEqual(len(list((proj_dir / "versions").glob("*.json"))), 1)

        # 2. Modifying locked text returns violation on dry-run and blocks apply
        text_changed = self.root / "text_changed.html"
        text_changed.write_text(raw.replace('"核心结论"', '"擅改锁定标题"'), encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(["sync-html", str(text_changed), "--project", str(proj_dir), "--dry-run"])
        self.assertEqual(code, 1)
        preview = json.loads(buf.getvalue())
        self.assertIn("text", preview["verify"]["violations"])
        self.assertFalse(preview["applied"])


if __name__ == "__main__":
    unittest.main()
