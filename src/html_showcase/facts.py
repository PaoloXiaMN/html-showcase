"""Traceable Evidence Ledger (facts) with safe AST formulas and single-point deck-wide binding."""

import ast
import math
import operator
import re
from copy import deepcopy
from typing import Any, Dict, List, Set, Tuple

VALID_STATUSES = ("measured", "estimated", "target", "derived", "pending")
_KEY_RE = re.compile(r"^[A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff-]{0,63}$")
_INTERP_RE = re.compile(
    r"\{\{\s*([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff-]{0,63})(?:\.(value|raw|unit|source|label|status))?\s*\}\}"
)
_EXACT_REF_RE = re.compile(
    r"^@([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff-]{0,63})(?:\.(raw|value))?$"
)
_PENDING_TEXT_RE = re.compile(r"(待补|待核|待确认|TBD|TODO)", re.I)

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_SAFE_FUNCS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
}


def _eval_formula(expr: str, env: Dict[str, float]) -> Tuple[float, Set[str]]:
    """Safely evaluate arithmetic formula over numeric facts without Python eval()."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"证据账本公式语法错误 '{expr}': {exc}") from exc

    deps: Set[str] = set()

    def _walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Num):  # Python 3.9 compatibility
            return float(node.n)
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = _walk(node.left)
            right = _walk(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ValueError(f"证据账本公式除数为零：'{expr}'")
            return float(_BIN_OPS[type(node.op)](left, right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return float(_UNARY_OPS[type(node.op)](_walk(node.operand)))
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise ValueError(f"公式 '{expr}' 引用了不存在或非数值的条目：{node.id}")
            deps.add(node.id)
            return float(env[node.id])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            if node.keywords:
                raise ValueError(f"公式函数不支持关键字参数：'{expr}'")
            fn = _SAFE_FUNCS[node.func.id]
            args = [_walk(a) for a in node.args]
            if node.func.id == "round" and len(args) == 2:
                return float(round(args[0], int(args[1])))
            return float(fn(*args))
        raise ValueError(f"证据账本公式包含不支持的语法：'{expr}'")

    val = _walk(tree)
    if not math.isfinite(val):
        raise ValueError(f"证据账本公式结果非有限数值：'{expr}'")
    return val, deps


def formula_program(expr):
    """Serialize a validated expression as data for the offline interpreter."""
    def compile_node(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return ["ref", node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            return [type(node.op).__name__, compile_node(node.left), compile_node(node.right)]
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return [type(node.op).__name__, compile_node(node.operand)]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            return [node.func.id, *map(compile_node, node.args)]
        raise ValueError("不支持的公式")
    return compile_node(ast.parse(expr, mode="eval").body)


def _format_scalar(val: Any, fmt: str = "") -> str:
    if val is None:
        return ""
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if fmt:
            try:
                return format(val, fmt)
            except ValueError as exc:
                raise ValueError(f"无效的数值格式 '{fmt}': {exc}") from exc
        if isinstance(val, int) or float(val).is_integer():
            return str(int(val))
        return f"{val:.2f}".rstrip("0").rstrip(".")
    return str(val)


def evaluate_ledger(raw_facts: Any) -> Dict[str, Dict[str, Any]]:
    """Validate and resolve all entries and formulas in a facts dictionary."""
    if not raw_facts:
        return {}
    if not isinstance(raw_facts, dict):
        raise ValueError("data.facts 必须是对象字典")

    normalized: Dict[str, Dict[str, Any]] = {}
    for key, spec in raw_facts.items():
        k = str(key).strip()
        if not _KEY_RE.match(k):
            raise ValueError(f"无效的证据账本键名 '{key}'（仅支持中英文、数字、下划线和连字符）")
        if isinstance(spec, dict):
            entry = deepcopy(spec)
        else:
            entry = {"value": spec}

        status = str(entry.get("status") or "").strip().lower()
        has_formula = bool(str(entry.get("formula") or "").strip())
        raw_val = entry.get("value")
        if not status:
            if has_formula:
                status = "derived"
            elif raw_val is None or raw_val == "" or _PENDING_TEXT_RE.search(str(raw_val)):
                status = "pending"
            elif str(entry.get("source") or "").strip() or str(entry.get("quote") or "").strip():
                status = "measured"
            else:
                status = "estimated"
        if status not in VALID_STATUSES:
            raise ValueError(f"facts.{k}.status 不支持 '{status}'，可选：{', '.join(VALID_STATUSES)}")
        entry["status"] = status
        normalized[k] = entry

    resolved: Dict[str, Dict[str, Any]] = {}
    numeric_env: Dict[str, float] = {}
    visiting: Set[str] = set()

    def _resolve_one(k: str) -> Dict[str, Any]:
        if k in resolved:
            return resolved[k]
        if k in visiting:
            raise ValueError(f"证据账本公式存在循环引用：{k}")
        visiting.add(k)
        entry = normalized[k]
        formula = str(entry.get("formula") or "").strip()
        deps: Set[str] = set()

        if formula:
            # Pre-resolve any referenced fact identifiers in the AST
            try:
                names = {
                    n.id for n in ast.walk(ast.parse(formula, mode="eval"))
                    if isinstance(n, ast.Name) and n.id not in _SAFE_FUNCS
                }
            except SyntaxError as exc:
                raise ValueError(f"证据账本公式语法错误 '{formula}': {exc}") from exc
            for dep in names:
                if dep not in normalized:
                    raise ValueError(f"facts.{k} 公式引用了未定义的条目：{dep}")
                _resolve_one(dep)
            num_val, deps = _eval_formula(formula, numeric_env)
            raw_val: Any = int(num_val) if float(num_val).is_integer() and not entry.get("format") else num_val
            numeric_env[k] = float(num_val)
        else:
            raw_val = entry.get("value")
            if isinstance(raw_val, (int, float)) and not isinstance(raw_val, bool):
                if not math.isfinite(raw_val):
                    raise ValueError(f"facts.{k}.value 必须是有限数值")
                numeric_env[k] = float(raw_val)

        unit = str(entry.get("unit") or "")
        fmt = str(entry.get("format") or "")
        val_str = _format_scalar(raw_val, fmt)
        display = f"{val_str}{unit}" if (val_str and unit and not val_str.endswith(unit)) else val_str
        if not display and entry["status"] == "pending":
            display = "待补充"
            val_str = "待补充"

        out = {
            "id": k,
            "label": str(entry.get("label") or k),
            "raw": raw_val,
            "value_str": val_str,
            "unit": unit,
            "display": display,
            "format": fmt,
            "formula": formula,
            "status": entry["status"],
            "source": str(entry.get("source") or ""),
            "quote": str(entry.get("quote") or ""),
            "note": str(entry.get("note") or ""),
            "deps": sorted(deps),
            "needs_review": bool(entry.get("needs_review")),
        }
        visiting.remove(k)
        resolved[k] = out
        return out

    for key in normalized:
        _resolve_one(key)
    return resolved


def resolve_facts(data: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Expand all '{{fact}}' and '@fact' bindings in data and return (resolved_data, report)."""
    if not isinstance(data, dict) or not data.get("facts"):
        return data, {
            "total": 0,
            "counts": {},
            "pending": [], "needs_review": [],
            "missing_source": [],
            "unused": [],
            "entries": [],
        }

    ledger = evaluate_ledger(data["facts"])
    used_direct: Set[str] = set()

    def _lookup(key: str) -> Dict[str, Any]:
        if key not in ledger:
            raise ValueError(f"未在 facts 证据账本中找到引用：{key}")
        used_direct.add(key)
        return ledger[key]

    def _expand(obj: Any) -> Any:
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                if k in ("facts", "_showcase"):
                    out[k] = deepcopy(v)
                else:
                    out[k] = _expand(v)
            return out
        if isinstance(obj, list):
            return [_expand(v) for v in obj]
        if isinstance(obj, str):
            m_exact = _EXACT_REF_RE.match(obj.strip())
            if m_exact:
                item = _lookup(m_exact.group(1))
                prop = m_exact.group(2)
                if prop == "value":
                    return item["value_str"]
                if isinstance(item["raw"], (int, float)) and not isinstance(item["raw"], bool):
                    return item["raw"]
                return item["display"]

            if "{{" in obj:
                def _sub(match: re.Match) -> str:
                    item = _lookup(match.group(1))
                    prop = match.group(2)
                    if prop == "value":
                        return item["value_str"]
                    if prop == "raw":
                        return "" if item["raw"] is None else str(item["raw"])
                    if prop == "unit":
                        return item["unit"]
                    if prop == "source":
                        return item["source"] or "来源待补充"
                    if prop == "label":
                        return item["label"]
                    if prop == "status":
                        return item["status"]
                    return item["display"]

                return _INTERP_RE.sub(_sub, obj)
        return obj

    expanded = _expand(data)

    # Transitively mark formula dependencies of used facts as used
    used_all = set(used_direct)
    stack = list(used_direct)
    while stack:
        cur = stack.pop()
        for dep in ledger[cur]["deps"]:
            if dep not in used_all:
                used_all.add(dep)
                stack.append(dep)

    counts: Dict[str, int] = {}
    for item in ledger.values():
        counts[item["status"]] = counts.get(item["status"], 0) + 1

    pending = [k for k, v in ledger.items() if v["status"] == "pending"]
    missing_source = [
        k for k, v in ledger.items()
        if v["status"] not in ("derived", "pending") and not v["source"]
    ]
    unused = [k for k in ledger if k not in used_all]

    summary = {
        "total": len(ledger),
        "counts": counts,
        "pending": pending,
        "needs_review": [k for k,v in ledger.items() if v["needs_review"]],
        "missing_source": missing_source,
        "unused": unused,
        "entries": list(ledger.values()),
    }
    return expanded, summary


def facts_report(data: Dict[str, Any]) -> Dict[str, Any]:
    return resolve_facts(data)[1]


def format_facts_markdown(data: Dict[str, Any]) -> str:
    """Render human-readable FACTS.md for guided presentation projects."""
    data, report = resolve_facts(data)
    if not report["total"]:
        return "# 证据账本（Facts Ledger）\n\n当前项目尚未配置 `facts` 条目。\n"
    status_labels = {
        "measured": "实测已核",
        "estimated": "测算假设",
        "target": "目标值",
        "derived": "公式推导",
        "pending": "待核实",
    }
    lines = [
        f"# 证据账本 · {data.get('title', '演示项目')}",
        "",
        f"- 条目总数：{report['total']}　|　待核实：{len(report['pending'])}　|　缺来源标注：{len(report['missing_source'])}",
        "",
        "| 键名 | 指标说明 | 当前值 | 状态 | 公式 / 来源出处 | 原文摘录 / 备注 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for e in report["entries"]:
        st = "待复核" if e["needs_review"] else status_labels.get(e["status"], e["status"])
        src = f"`={e['formula']}`" + (f" ({e['source']})" if e["source"] else "") if e["formula"] else (e["source"] or "—")
        quote = (e["quote"] or e["note"] or "—").replace("\n", " ").replace("|", "\\|")
        lines.append(
            f"| `{e['id']}` | {e['label']} | **{e['display']}** | {st} | {src} | {quote} |"
        )
    return "\n".join(lines) + "\n"
