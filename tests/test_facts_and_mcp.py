"""Tests for v1.9.3 Traceable Evidence Ledger (facts), AST formulas, and consolidated MCP surface."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from html_showcase import director, mcp_server
from html_showcase.editor_sync import sync_edited_html
from html_showcase.facts import resolve_facts
from html_showcase.renderer import render_document


class FactsAndMcpTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.deck = {
            "title": "规格书核对效率提升方案",
            "subtitle": "核对耗时从 {{hours_before}} 降至 {{hours_after}}（{{drop_pct}}）",
            "facts": {
                "hours_before": {
                    "value": 12,
                    "unit": "小时",
                    "label": "改造前单份耗时",
                    "status": "measured",
                    "source": "技术部访谈纪要 #L42",
                    "quote": "平均每份非标规格书核对需要 12 小时",
                },
                "hours_after": {
                    "value": 2.4,
                    "unit": "小时",
                    "label": "人机接力目标耗时",
                    "status": "target",
                    "source": "一期共创测算 v2",
                },
                "drop_pct": {
                    "formula": "(hours_after - hours_before) / hours_before",
                    "format": "+.0%",
                    "label": "耗时降幅",
                },
                "cost_base": {"value": 80, "unit": "万元", "source": "财务基线"},
                "benefit_target": {"value": 200, "unit": "万元", "source": "测算表"},
                "tbd_metric": {"value": "待补充", "status": "pending", "note": "待财务确认"},
            },
            "slides": [
                {
                    "id": "s-hero",
                    "layout": "data-hero",
                    "title": "核心效率跃迁",
                    "metric": {"value": "{{drop_pct}}", "label": "单份规格书耗时变化"},
                    "claim": "从 {{hours_before}} 压缩至 {{hours_after}}（待补项：{{tbd_metric}}）",
                    "source": "{{hours_before.source}}",
                },
                {
                    "id": "s-roi",
                    "layout": "impact",
                    "title": "首年净收益回报",
                    "subtitle": "成本 {{cost_base}}，预期收益 {{benefit_target}}",
                    "calculate": "roi",
                    "cost": "@cost_base",
                    "benefit": "@benefit_target",
                    "source": "财务测算",
                },
                {
                    "id": "s-chart",
                    "layout": "content",
                    "title": "耗时柱状对比",
                    "chart": {
                        "type": "bar",
                        "unit": "h",
                        "items": [
                            {"label": "改造前", "value": "@hours_before"},
                            {"label": "改造后", "value": "@hours_after"},
                        ],
                    },
                    "source": "{{hours_before.source}}",
                },
            ],
        }

    def test_single_point_cascade_and_pending_warnings(self):
        res = render_document("slide-deck", self.deck)
        self.assertTrue(res["ok"])
        html = res["html"]
        self.assertIn("-80%", html)
        self.assertIn("12小时", html)
        self.assertIn("2.4小时", html)
        self.assertIn("+150.0%", html)  # (200 - 80) / 80
        self.assertIn("技术部访谈纪要 #L42", html)
        self.assertTrue(any("tbd_metric" in w for w in res["warnings"]))

    def test_formula_security_and_error_guards(self):
        for bad_facts, msg in [
            ({"a": {"formula": "b + 1"}, "b": {"formula": "a + 1"}}, "循环引用"),
            ({"a": {"value": 5}, "b": {"formula": "a / 0"}}, "除数为零"),
            ({"a": {"formula": "__import__('os').system('echo x')"}}, "未定义|不支持"),
            ({"a": {"formula": "(1).__class__"}}, "不支持"),
        ]:
            with self.assertRaisesRegex(ValueError, msg):
                resolve_facts({"title": "t", "facts": bad_facts, "slides": [{"title": "{{a}}"}]})

        with self.assertRaisesRegex(ValueError, "missing_key"):
            resolve_facts({"title": "{{missing_key}}", "facts": {"ok": 1}, "slides": [{"title": "A"}]})

    def test_no_notes_strips_internal_ledger_and_sync_preserves_master_facts(self):
        client_path = self.root / "client.html"
        render_document("slide-deck", dict(self.deck, include_notes=False), output_path=str(client_path))
        raw = client_path.read_text(encoding="utf-8")
        self.assertNotIn("平均每份非标规格书核对需要 12 小时", raw)
        self.assertNotIn('"facts":', raw)

        master_path = self.root / "master.json"
        master_path.write_text(json.dumps(self.deck, ensure_ascii=False), encoding="utf-8")
        out_path = self.root / "synced.json"
        sync_edited_html(str(client_path), source_path=str(master_path), output_path=str(out_path), no_date_stamp=True)
        merged = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertIn("facts", merged)
        self.assertEqual(merged["facts"]["hours_before"]["quote"], "平均每份非标规格书核对需要 12 小时")

    def test_project_update_facts_locks_and_facts_md(self):
        proj_dir = str(self.root / "proj")
        mcp_server._call_tool(
            "manage_project",
            {"operation": "start_project", "project_dir": proj_dir, "title": "项目测试", "mode": "quick", "data": self.deck},
        )
        self.assertTrue((Path(proj_dir) / "FACTS.md").is_file())

        # Director inspect flags pending tbd_metric
        findings = director.inspect(self.deck, {"goal": "验证"})
        self.assertTrue(any("tbd_metric" in f["fix"] for f in findings))

        # Update hours_before from 12 -> 15 via manage_project -> update_facts
        upd = mcp_server._call_tool(
            "manage_project",
            {
                "operation": "update_facts",
                "project_dir": proj_dir,
                "facts": {
                    "hours_before": {**self.deck["facts"]["hours_before"], "value": 15},
                    "tbd_metric": {"value": 36, "unit": "万", "status": "measured", "source": "财务核定单"},
                },
            },
        )
        self.assertEqual(upd["facts_summary"]["pending"], [])
        saved_deck = json.loads((Path(proj_dir) / "deck.json").read_text(encoding="utf-8"))
        html = render_document("slide-deck", saved_deck)["html"]
        self.assertIn("-84%", html)  # (2.4 - 15) / 15 = -84%
        self.assertIn("36万", html)

        # Locking "data" blocks further fact mutations
        mcp_server._call_tool("manage_project", {"operation": "lock_content", "project_dir": proj_dir, "locks": ["data"]})
        with self.assertRaisesRegex(ValueError, "data"):
            mcp_server._call_tool(
                "manage_project",
                {"operation": "update_facts", "project_dir": proj_dir, "facts": {"cost_base": {"value": 999, "source": "x"}}},
            )

    def project(self, operation, **kw):
        return mcp_server._call_tool("manage_project", {
            "operation": operation, "project_dir": str(self.root / "proj"), **kw})

    def start(self):
        self.project("start_project", title="测试", mode="quick", data=self.deck)
        return self.root / "proj"

    def test_patch_preserves_evidence_until_explicit_review(self):
        root = self.start()
        result = self.project("update_facts", facts={"hours_before": {"value": 15}})
        saved = json.loads((root / "deck.json").read_text())
        self.assertEqual(saved["facts"]["hours_before"],
                         dict(self.deck["facts"]["hours_before"], value=15, needs_review=True))
        self.assertEqual(result["facts_summary"]["needs_review"], ["hours_before"])
        self.assertIn("待复核", (root / "FACTS.md").read_text())
        self.assertTrue(any("复核" in f["issue"] for f in director.inspect(saved, {})))
        verified = self.project("update_facts", facts={"hours_before": {"needs_review": False}})
        self.assertEqual(verified["facts_summary"]["needs_review"], [])
        with self.assertRaises(ValueError):
            self.project("update_facts", merge=False, facts={})

    def test_lock_on_formula_only_page(self):
        hero = self.deck["slides"][0]
        hero.pop("claim")
        hero.pop("source")
        self.start()
        self.project("lock_content", locks=["page:s-hero"])
        with self.assertRaisesRegex(ValueError, "page:s-hero"):
            self.project("update_facts", facts={"hours_after": 3})

    def test_page_lock_catches_transitive_changes_only(self):
        root = self.start()
        self.project("lock_content", locks=["page:s-hero"])
        self.project("update_facts", facts={"cost_base": 95})
        original = (root / "deck.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "page:s-hero"):
            self.project("update_facts", facts={"hours_after": 3})
        self.assertEqual(original, (root / "deck.json").read_bytes())
        changed = json.loads(original)
        changed["facts"]["hours_before"]["value"] = 15
        checked = self.project("verify_changes", data=changed, apply=False)
        self.assertIn("page:s-hero", checked["violations"])
        self.assertEqual(set(checked["pages"]), {"s-hero", "s-chart"})

    def test_delivery_resolves_storyboard_notes_and_private_sources(self):
        import zipfile
        self.deck["cover_notes"] = "开场 {{hours_before}}"
        self.deck["slides"][0]["notes"] = "降幅 {{drop_pct}}"
        root = self.start()
        self.project("update_facts", facts={"hours_before": 15})
        storyboard = (root / "STORYBOARD.md").read_text()
        self.assertNotIn("{{", storyboard)
        self.assertIn("技术部访谈纪要 #L42", storyboard)
        packages = self.project("deliver_project", audit=False, pdf=False)["packages"]
        with zipfile.ZipFile(packages["演讲版"]) as archive:
            notes = archive.read(next(k for k in archive.namelist() if k.endswith("演讲稿.md"))).decode()
            self.assertIn("开场 15小时", notes)
            self.assertIn("降幅 -84%", notes)
            self.assertNotIn("{{", notes)
        with zipfile.ZipFile(packages["客户版"]) as archive:
            client = archive.read(archive.namelist()[0]).decode()
            self.assertNotIn("开场 15小时", client)
            self.assertNotIn(self.deck["facts"]["hours_before"]["quote"], client)
            self.assertNotIn("hours_before", client)

    def test_public_roundtrip_preserves_newer_master_and_references(self):
        html = self.root / "public.html"
        src = self.root / "master.json"
        render_document("slide-deck", dict(self.deck, include_notes=False), output_path=str(html))
        self.deck["facts"]["hours_before"]["value"] = 15
        src.write_text(json.dumps(self.deck))
        result = sync_edited_html(str(html), source_path=str(src), apply=False)
        self.assertTrue(result["ok"])
        self.assertEqual(result["data"]["slides"], self.deck["slides"])
        resolved, summary = resolve_facts(result["data"])
        self.assertIn("15小时", resolved["subtitle"])
        self.assertIn("-84%", resolved["subtitle"])
        self.assertEqual(summary["unused"], [])

    def test_client_conflict_never_overwrites_master_or_output(self):
        import re
        html = self.root / "public.html"
        src = self.root / "master.json"
        render_document("slide-deck", dict(self.deck, include_notes=False), output_path=str(html))
        raw = html.read_text()
        match = re.search(r'<script id="hs-source-data"[^>]*>(.*?)</script>', raw, re.S)
        payload = json.loads(match[1])
        payload["data"]["slides"][2]["chart"]["items"][0]["value"] = 99
        html.write_text(raw[:match.start(1)] + json.dumps(payload) + raw[match.end(1):])
        original = json.dumps(self.deck)
        src.write_text(original)
        result = sync_edited_html(str(html), source_path=str(src), output_path=str(src), no_date_stamp=True)
        self.assertFalse(result["applied"])
        self.assertFalse(result["ok"])
        self.assertIn(["slides","s-chart","chart","items",0,"value"], result["binding_conflicts"])
        self.assertEqual(src.read_text(), original)

    def test_consolidated_mcp_surface_and_legacy_compatibility(self):
        listed = mcp_server._handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
        names = {t["name"] for t in listed}
        self.assertEqual(len(names), 12)
        self.assertIn("manage_project", names)
        self.assertIn("deck_studio", names)
        self.assertIn("sync_edited_html", names)

        # Consolidated deck_studio call works identically to legacy plan_deck
        via_new = mcp_server._call_tool(
            "deck_studio",
            {"operation": "plan_deck", "title": "测试", "outline": ["一", "二"]},
        )
        via_old = mcp_server._call_tool(
            "plan_deck",
            {"title": "测试", "outline": ["一", "二"]},
        )
        self.assertEqual(len(via_new["data"]["slides"]), len(via_old["data"]["slides"]))


if __name__ == "__main__":
    unittest.main()
