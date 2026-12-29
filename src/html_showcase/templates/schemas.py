"""Registry and JSON Schemas for all 8 business & tech-keynote HTML templates."""

from ..designs import DESIGNS
from ..charts import SUPPORTED_CHART_TYPES
from .documents import (
    render_client_proposal,
    render_comparison_matrix,
    render_diagnostic_report,
    render_executive_brief,
    render_freeform,
    render_kpi_dashboard,
    render_roadmap_blueprint,
)
from .slide_deck import render_slide_deck

TEMPLATE_REGISTRY = {
    "client-proposal": {
        "name": "client-proposal",
        "title": "对外客户共创方案 / 商业建议书",
        "description": "面向外部客户的正式提案专版：含呈送客户抬头、核心价值承诺卡、预期 ROI 指标、支持交互式阶段 Tab 切换、带浏览器/毛玻璃框的产品实机截图（media/image）、全套 20 类图表，以及甲乙双方协同分工双栏卡与启动里程碑。",
        "renderer": render_client_proposal,
        "schema": {
            "type": "object",
            "required": ["title"],
            "properties": {
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "client": {"type": "string", "description": "呈送客户名称"},
                "author": {"type": "string"},
                "date": {"type": "string"},
                "version": {"type": "string"},
                "tag": {"type": "string"},
                "confidentiality": {"type": "string"},
                "logo": {"type": "string", "description": "封面 Logo：本地图片路径或 data URI（深色封面建议用反白版），自动内联为 base64"},
                "client_logo": {"type": "string", "description": "客户方 Logo，效果同 logo"},
                "source": {"type": "string", "description": "数据口径/来源脚注，显示在页脚"},
                "value_proposition": {"type": "string", "description": "核心价值承诺"},
                "metrics": {"type": "array", "items": {"type": "object"}},
                "sections": {"type": "array", "items": {"type": "object"}, "description": "支持 diagram/chart (20种类型)、media/image (截图框)、tabs、cards、table、bullets"},
                "cooperation": {
                    "type": "object",
                    "properties": {
                        "provider_title": {"type": "string"},
                        "provider_items": {"type": "array", "items": {"type": "string"}},
                        "client_title": {"type": "string"},
                        "client_items": {"type": "array", "items": {"type": "string"}},
                    },
                },
                "actions": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    "slide-deck": {
        "name": "slide-deck",
        "title": "16:9 商务与科技发布会演示胶片（带逐点揭示、双预览控台与聚光灯）",
        "description": "1280x720 确定性缩放演示稿：含全幅数据页 data-hero、篇章过场页 section-divider、带浏览器/毛玻璃壳的产品截图页 media-split、可选逐点揭示 step_reveal、点击聚光灯、G/O 目录快跳、L 激光笔、B/. 一键黑屏、? 快捷键浮层、N 独立演讲者控台（当前页+下一页双画面预览/远程激光/备注/计时），导出原生 16:9 矢量 PDF。",
        "renderer": render_slide_deck,
        "schema": {
            "type": "object",
            "required": ["title", "slides"],
            "properties": {
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "client": {"type": "string"},
                "tag": {"type": "string"},
                "pills": {"type": "array", "items": {"type": "string"}},
                "author": {"type": "string"},
                "date": {"type": "string"},
                "confidentiality": {"type": "string"},
                "logo": {"type": "string", "description": "封面 Logo：本地图片路径或 data URI（建议使用白色/反白版以适配深色封面）；渲染时自动内联为 base64"},
                "show_subtitle": {"type": "boolean", "description": "控制自动封面副标题显示，保留原稿"},
                "design": {"type":"string","enum":list(DESIGNS)},
                "start_view": {"type":"string", "enum":["slides","scroll","mobile"], "description":"放映、连续阅读或仅窄屏自动阅读"},
                "include_notes": {"type": "boolean", "description": "设为 false 时生成的演示 HTML 不写入封面和各页讲者备注，源 JSON 仍保留。"},
                "cover_logo": {"type": "string", "description": "仅封面使用的 Logo，优先级高于 logo"},
                "source": {"type": "string", "description": "数据口径/来源脚注"},
                "duration": {"type": "string", "description": "全场目标时长（如 '3 分钟' / '45 分钟'），驱动计时器预警与演讲者视图目标；缺省时自动汇总各页 time 字段"},
                "step_reveal": {"type": "boolean", "description": "是否全局开启现场逐点揭示（按 →/Space 逐块亮出卡片/节点，导出 PDF/PNG 与门禁巡检自动全展开）"},
                "slides": {
                    "type": "array",
                    "description": "每页支持 layout：cover | section（篇章过场页，别名 section-divider/chapter）| data-hero（全幅数据页）| media-split（产品截图图文页）| content | dark（深色顿挫页）| closing。",
                    "items": {
                        "type": "object",
                        "properties": {
                            "layout": {"type": "string", "enum": ["cover", "section", "section-divider", "data-hero", "media-split", "content", "dark", "closing"]},
                            "eyebrow": {"type": "string"},
                            "title": {"type": "string"},
                            "lead": {"type": "string"},
                            "dark": {"type": "boolean"},
                            "step_reveal": {"type": "boolean", "description": "单页开启/关闭逐点揭示"},
                            "step_initial": {"type": "integer", "description": "进入该页时默认先亮几块（默认 1）"},
                            "section_num": {"type": "string", "description": "section 过场页章节号，如 '01'"},
                            "chapters": {"type": "array", "description": "section 过场页底部篇章进度条（有多个 section 页时可自动生成）"},
                            "metric": {"type": "object", "description": "data-hero 主指标：{value, unit, label, delta, tone}"},
                            "kicker": {"type": "string"},
                            "claim": {"type": "string"},
                            "support": {"type": "array", "items": {"type": "object"}},
                            "media": {"type": "object", "description": "产品截图/架构图展示框：{src, alt, caption, frame: 'browser'|'glass'|'plain', url_bar, badge}（也可直接传字符串路径）"},
                            "media_position": {"type": "string", "enum": ["right", "left"]},
                            "diagram": {"type": "object", "description": f"{len(SUPPORTED_CHART_TYPES)}类图表之一：{', '.join(SUPPORTED_CHART_TYPES)}"},
                            "chart": {"type": "object", "description": "flow 支持 icons、wrap 和步骤的 icon、current、forecast。"},
                            "cards": {"type": "array", "description": "卡片支持 signal (green/amber/red) 和 wrap (auto/off)。", "items": {"type": "object"}},
                            "show_subtitle": {"type": "boolean", "description": "控制显式封面副标题显示"},
                            "cards_layout": {"type": "string"},
                            "metrics": {"type": "array", "items": {"type": "object"}},
                            "bullets": {"type": "array", "items": {"type": "string"}},
                            "table": {"type": "object"},
                            "hero_quote": {"type": "string"},
                            "hero_sub": {"type": "string"},
                            "callout": {"type": "string"},
                            "callout_bottom": {"type": "boolean"},
                            "foot_point": {"type": "string"},
                            "time": {"type": "string"},
                            "notes": {"type": "string"},
                        },
                    },
                },
            },
        },
    },
    "diagnostic-report": {
        "name": "diagnostic-report",
        "title": "客户业务体检 / 卡点诊断评估报告",
        "description": "售前认知启蒙与现场调研后的体检报告：含综合就绪度评分仪、红黄绿严重度卡点与处方清单、雷达图/行业水位对标及速赢切入建议。",
        "renderer": render_diagnostic_report,
        "schema": {
            "type": "object",
            "required": ["title"],
            "properties": {
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "client": {"type": "string"},
                "score": {"type": "string", "description": "就绪度评分，如 '76 / 100'"},
                "grade": {"type": "string", "description": "评级标签，如 '具备一期速赢条件'"},
                "verdict": {"type": "string", "description": "核心诊断结论"},
                "metrics": {"type": "array", "items": {"type": "object"}},
                "findings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                            "impact": {"type": "string"},
                            "prescription": {"type": "string"},
                        },
                    },
                },
                "sections": {"type": "array", "items": {"type": "object"}},
                "actions": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    "roadmap-blueprint": {
        "name": "roadmap-blueprint",
        "title": "项目实施作战蓝图（Stage-Gate + 甘特排期）",
        "description": "立项与交付启动专版：含阶段门禁（Stage-Gates）、项目里程碑甘特图（gantt）、关键风险预案护栏表及近期行动表。",
        "renderer": render_roadmap_blueprint,
        "schema": {
            "type": "object",
            "required": ["title"],
            "properties": {
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "client": {"type": "string"},
                "summary": {"type": "string"},
                "gates": {"type": "array", "items": {"type": "object"}},
                "gantt": {"type": "object"},
                "sections": {"type": "array", "items": {"type": "object"}},
                "risks": {"type": "array", "items": {"type": "object"}},
                "actions": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    "executive-brief": {
        "name": "executive-brief",
        "title": "单页商务汇报 / 决策简报",
        "description": "通用高层汇报与复盘简报：含密级角标、TL;DR 核心结论、KPI 指标条、支持交互式 Tab 与 20 类图表、责任矩阵。",
        "renderer": render_executive_brief,
        "schema": {
            "type": "object",
            "required": ["title"],
            "properties": {
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "summary": {"type": "string"},
                "metrics": {"type": "array", "items": {"type": "object"}},
                "sections": {"type": "array", "items": {"type": "object"}},
                "actions": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    "comparison-matrix": {
        "name": "comparison-matrix",
        "title": "多方案对比 / 决策矩阵",
        "description": "方案选型与商业路线评估：含推荐结论、权重对比矩阵、可选雷达图对标、各方案收益与代价（Trade-offs）拆解。",
        "renderer": render_comparison_matrix,
        "schema": {
            "type": "object",
            "required": ["title", "options"],
            "properties": {
                "title": {"type": "string"},
                "recommendation": {"type": "string"},
                "options": {"type": "array", "items": {"type": "object"}},
                "criteria": {"type": "array", "items": {"type": "object"}},
                "chart": {"type": "object", "description": f"支持 {', '.join(SUPPORTED_CHART_TYPES)}"},
                "decision_notes": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    "kpi-dashboard": {
        "name": "kpi-dashboard",
        "title": "核心经营指标看板",
        "description": "经营与现金流监控看板：含顶部色彩编码 KPI 卡、多维 SVG 图表网格、数值右对齐明细表及管理层洞察。",
        "renderer": render_kpi_dashboard,
        "schema": {
            "type": "object",
            "required": ["title"],
            "properties": {
                "title": {"type": "string"},
                "summary": {"type": "string"},
                "kpis": {"type": "array", "items": {"type": "object"}},
                "charts": {"type": "array", "items": {"type": "object"}},
                "table": {"type": "object"},
                "insights": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    "freeform": {
        "name": "freeform",
        "title": "自由片段商务壳（兜底）",
        "description": "预设模板无法覆盖时的自定义 HTML 片段兜底（仍享受商务主题、动效聚光灯与零外链校验）。",
        "renderer": render_freeform,
        "schema": {
            "type": "object",
            "required": ["html"],
            "properties": {
                "title": {"type": "string"},
                "html": {"type": "string"},
                "extra_css": {"type": "string"},
            },
        },
    },
}

# Keep the aliases already supported by the deck renderer.
_slide = TEMPLATE_REGISTRY["slide-deck"]["schema"]["properties"]["slides"]["items"]["properties"]
from ..business import LAYOUTS
from ..photos import COMPOSITIONS
_slide["layout"]["enum"].extend([*LAYOUTS,"photo"])
_slide["composition"]={"type":"string","enum":list(COMPOSITIONS)}
_slide["photos"]={"type":"array","items":{"type":"object"},"description":"图片页按顺序提供 src, alt, credit, origin, caption, x, y, zoom, opacity, mask"}
_slide["walkthrough"] = {"type":"boolean","description":"stack/process/value-chain/workspace/product-focus，2–5 项 title + detail，截图需 x,y 百分比"}
_slide["items"] = {"type":"array", "description":"商务构图用 1–5 条 title / desc / label，条形图使用数值 value"}
_slide.update(calculate={"type":"string","enum":["roi","change"]},cost={"type":"number"},benefit={"type":"number"})
_slide["screen_title"] = {"type":"string"}
_slide["layout"]["enum"].extend(["chapter", "divider", "full-data", "hero-metric"])
_slide["media"]["type"] = ["object", "string"]
_slide["id"] = {"type": "string"}
_slide["compact"] = {"type": "boolean"}
_slide["light"] = {"type": "boolean", "description": "深色版式切换浅色底"}
_slide["zoom"] = {"type": "number", "description": "单页内容区缩放倍率（如 0.85–1.25）"}
_slide["title_px"] = {"type": "integer", "description": "单页主标题字号（px）微调"}
_slide["split_ratio"] = {"type": "string", "description": "双栏宽度比，如 50:50 / 58:42 / 65:35 / 42:58"}
_slide["swap_cols"] = {"type": "boolean", "description": "双栏构图左右互换"}
for _tpl in TEMPLATE_REGISTRY.values():
    _tpl["schema"]["properties"]["editable"] = {"type": "boolean", "description": "是否注入离线编辑与排版面板（默认 true）"}
    _tpl["schema"]["properties"]["facts"] = {
        "type": "object",
        "description": "可溯源证据账本：集中定义基线、目标、AST 公式与来源摘录，全稿用 {{key}} 或 '@key' 单点联动",
    }


def validate_input(value, schema, path="data"):
    """Validate the subset of JSON Schema used by the template registry."""
    kinds = {"object": dict, "array": list, "string": str, "integer": int,
             "boolean": bool, "number": (int, float)}
    types = schema.get("type", [])
    if isinstance(types, str):
        types = [types]
    if types and not any(isinstance(value, kinds[t]) and
                         (t == "boolean" or type(value) is not bool) for t in types):
        raise ValueError(f"{path} 应为 {' / '.join(types)}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{path} 不支持 {value!r}，可选 {schema['enum']}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value or value[key] in (None, "", []) or (isinstance(value[key], str) and not value[key].strip()):
                raise ValueError(f"{path}.{key} 必填")
        for key, rule in schema.get("properties", {}).items():
            if key in value:
                validate_input(value[key], rule, f"{path}.{key}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            validate_input(item, schema["items"], f"{path}[{i}]")
