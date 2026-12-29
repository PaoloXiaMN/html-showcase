"""Delivery checks. Structural evidence and measured layout are distinct from human review."""
from collections import defaultdict
from html import unescape
import json
import re
from statistics import median

from .facts import _EXACT_REF_RE, _INTERP_RE, resolve_facts


def references(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ("facts", "_showcase", "notes", "cover_notes", "slides"):
                yield from references(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from references(v)
    elif isinstance(obj, str):
        exact = _EXACT_REF_RE.fullmatch(obj.strip())
        if exact:
            yield exact[1]
        for match in _INTERP_RE.finditer(obj):
            yield match[1]


def evidence(deck):
    """Compare structured values within the same period, scope and evidence class."""
    from .story import needs_source
    view, ledger = resolve_facts(deck)
    entries = {e["id"]: e for e in ledger["entries"]}
    uses = defaultdict(set)
    groups = defaultdict(list)
    findings = []
    offset = int(not deck.get("omit_cover") and deck["slides"][0].get("layout") != "cover")

    def flag(kind, pages, msg):
        findings.append(dict(type=kind, pages=sorted(set(pages)), msg=msg))

    def mark(key, pg):
        if pg in uses[key]:
            return
        uses[key].add(pg)
        for dep in entries.get(key, {}).get("deps", []):
            mark(dep, pg)

    for key in references(deck):
        mark(key, 1)
    for pg, (raw, slide) in enumerate(zip(deck["slides"], view["slides"]), 1 + offset):
        keys = set(references(raw))
        for key in keys:
            mark(key, pg)
        if needs_source(slide) and not view.get("source") and not any(
                e["source"] and pg in uses[k] for k, e in entries.items()):
            flag("missing-source", [pg], "量化页面缺少出处，请注明来源、统计期和样本范围")
        if not entries and any(_INTERP_RE.search(str(v)) for v in raw.values()):
            flag("unresolved", [pg], "发现未解析的账本占位符")
        for name in ("metric", "hero_metric", "metrics", "support"):
            values = slide.get(name) or []
            originals = raw.get(name) or []
            if isinstance(values, dict):
                values, originals = [values], [originals]
            if not isinstance(values, list):
                continue
            for m, original in zip(values, originals):
                if not isinstance(m, dict) or m.get("value") is None:
                    continue
                label = str(m.get("metric_id") or m.get("label") or "").strip()
                if not label:
                    continue
                match = re.fullmatch(r"([+-]?[\d,]+(?:\.\d+)?)\s*([^\d\s]*)",str(m["value"]).strip())
                if not match:
                    continue
                try:
                    value = float(match[1].replace(",", ""))
                except ValueError:
                    continue
                ref = next(references(original.get("value")), None)
                entry = entries.get(ref, {})
                unit = str(m.get("unit") or match[2] or entry.get("unit") or "")
                if entry.get("unit") and unit != entry["unit"]:
                    flag("binding-unit", [pg], f"{label} 的显示单位与账本不一致")
                status = m.get("status") or entry.get("status") or slide.get("status", "")
                if entry.get("status") and status != entry["status"]:
                    flag("binding-status", [pg], f"{label} 的实测、目标或测算分类与账本不一致")
                key = tuple(str(m.get(k) or slide.get(k) or "") for k in ("period","scope"))
                groups[(label, str(status), *key)].append((pg, unit, value))
        for chart in (raw, raw.get("chart") or {}, raw.get("diagram") or {}):
            if not isinstance(chart,dict) or not chart.get("unit"):
                continue
            for item in chart.get("items") or []:
                if isinstance(item, dict):
                    ref = next(references(item.get("value")), None)
                    unit = entries.get(ref,{}).get("unit")
                    if unit and unit != chart["unit"]:
                        flag("binding-unit", [pg], f"{ref} 的图表单位与账本不同，请核对换算")
    for (label, *_), rows in groups.items():
        pages = {row[0] for row in rows}
        if len(pages) < 2:
            continue
        if len({r[1] for r in rows}) > 1:
            flag("unit-conflict", pages, f"{label} 的单位不一致，请核对换算")
        elif len({r[2] for r in rows}) > 1:
            flag("value-conflict", pages, f"{label} 的数值不同，请核对统计期和范围")
    for kind, message in (("pending","待核实"), ("missing_source","缺少来源"), ("needs_review","改数后待复核")):
        for key in ledger[kind]:
            if uses[key]:
                flag(kind, uses[key], f"{key} {message}")
    return dict(status="review" if findings else "pass", findings=findings,
                pages=len(deck["slides"])+offset, referenced=len(uses.keys() & entries.keys()),
                total=ledger["total"], note="仅检查结构化指标与标注，未核实原始凭证或自由文本中的数字")


def privacy(html, master=None):
    """Inspect the actual client artifact. Never copy private material into the report."""
    from .editor_sync import _SOURCE_SCRIPT_RE
    issues = set()
    tag = _SOURCE_SCRIPT_RE.search(html)
    if tag:
        payload = json.loads(tag[1])
        data = payload.get("data") or {}
        if any(k in payload for k in ("ledger","bindings")) or "facts" in data:
            issues.add("ledger")
        if re.search(r'"(?:file:/{2,}|/Users/|/home/|[a-zA-Z]:[\\/])', tag[1], re.I):
            issues.add("local-path")
        if "_showcase" in data:
            issues.add("project-metadata")
        if data.get("cover_notes") or any(s.get("notes") for s in data.get("slides", [])):
            issues.add("embedded-notes")
    script = re.search(r'var notes = (\[.*?\]);/\*HS_NOTES\*/', html, re.S)
    if script and any(json.loads(script[1])):
        issues.add("presenter-notes")
    if re.search(r'(?:src|href)=["\'](?:file:|/Users/|/home/|[a-zA-Z]:[\\/])', html, re.I):
        issues.add("local-path")
    if master:
        view, ledger = resolve_facts(master)
        texts = [("speaker-note", s.get("notes")) for s in view["slides"]]
        texts.append(("speaker-note", view.get("cover_notes")))
        texts.extend(("private-quote", e["quote"]) for e in ledger["entries"])
        decoded = unescape(html)
        for kind, text in texts:
            if isinstance(text, str) and len(text.strip()) >= 6 and (
                    text.strip() in decoded or json.dumps(text.strip(),ensure_ascii=False)[1:-1] in html):
                issues.add(kind)
    return dict(status="blocked" if issues else "pass", issues=sorted(issues), compared_source=bool(master))


def visual(metrics):
    """Compare peers only. Allow intentional section, cover and hero layouts to differ."""
    groups = defaultdict(list)
    findings = []
    for row in metrics:
        for role in ("title","logo"):
            box = row.get(role)
            if box:
                groups[(role,box["family"])].append((row["page"],box))
    for (role,family), rows in groups.items():
        if len(rows) < 2:
            continue
        for attr in (("x","y","font") if role=="title" else ("x","y","width","height")):
            values = [box[attr] for _,box in rows]
            tol = 1 if attr=="font" else 4
            if max(values)-min(values) <= tol:
                continue
            ref = median(values)
            outliers = [pg for pg,b in rows if abs(b[attr]-ref)>tol]
            if not outliers or len(outliers)==len(rows):
                outliers = [pg for pg,_ in rows]
            findings.append(dict(type=role+"-"+attr, family=family, pages=outliers,
                                 measurements={str(pg):b[attr] for pg,b in rows},
                                 msg=f"{family} 的 {attr} 相差 {max(values)-min(values):.1f}px，请核对版式"))
    compared = sum(len(rows) for rows in groups.values() if len(rows)>1)
    return dict(status="review" if findings else "pass" if compared else "not-comparable",
                compared=compared, findings=findings)


def inspect_saved(source):
    """A saved client file cannot be compared with the original private quotes."""
    from .editor_sync import _SOURCE_SCRIPT_RE
    tag = _SOURCE_SCRIPT_RE.search(source)
    if not tag:
        return {}
    payload = json.loads(tag[1])
    data = payload.get("data", {})
    if payload.get("template") != "slide-deck" or not data.get("slides"):
        return {}
    from .visual_director import review
    from .editorial import review_copy
    if data.get("include_notes") is False:
        images=review(data)
        blocked=any(f["type"] in ("missing-photo","ai-evidence") for f in images["findings"])
        return {"copy":review_copy(data), "privacy": privacy(source), "images": images, "blocked_images": blocked}
    return {"copy":review_copy(data), "evidence": evidence(data), "images":review(data)}


def markdown(checks):
    lines = ["# 交付检查（内部）", "", "请对照原始凭证核实数字，并查看实际画面。"]
    for label, report in checks.items():
        lines.extend(["", "## " + label])
        for key, title in (("evidence","数据与出处"),("visual","跨页版式"),("copy","文案复读与套话"),("images","图片与来源"),("privacy","客户版脱敏")):
            if key=="privacy" and label!="客户版":
                continue
            check = report.get(key,{})
            state = {"pass":"通过", "review":"待复核", "blocked":"阻止交付",
                     "not-comparable":"无同类页面可比较"}.get(check.get("status"),"未执行")
            lines.extend(["", f"### {title} · {state}"])
            if key=="evidence" and check:
                lines.append(f'共 {check["pages"]} 页，使用 {check["referenced"]}/{check["total"]} 条账本记录。')
            if key=="images" and check:
                lines.append(f'图像页 {check["illustrated"]}/{check["pages"]}。请人工核对图片内容与使用授权。')
            for item in check.get("findings", []):
                pages = "、".join(map(str,item["pages"]))
                lines.append(f'- 第 {pages} 页　{item["msg"]}')
    return "\n".join(lines)+"\n"
