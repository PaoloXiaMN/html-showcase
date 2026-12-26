"""Offline design sampler and structural review for slide decks."""
import json
import re
import unicodedata
from pathlib import Path

from .designs import DESIGNS

DEFAULTS = ("strategy-consulting", "product-launch", "chinese-modern")


def _units(value):
    """Approximate visible width in half-width characters, ignoring private fields."""
    if isinstance(value, list):
        return sum(map(_units, value))
    if isinstance(value, dict):
        return sum(_units(v) for k, v in value.items() if k not in {
            "id", "notes", "cover_notes", "src", "logo", "qr_image", "image", "url",
            "layout", "time", "type", "tone", "icon", "color", "role", "signal", "style"})
    if isinstance(value, bool) or value is None or str(value).startswith("data:"):
        return 0
    return sum(2 if unicodedata.east_asian_width(c) in "FW" else 1
               for c in str(value) if not c.isspace())


def visual_review(slides, offset):
    pages, issues = [], []
    last, run, repeat = None, 0, None
    for page, slide in enumerate(slides, 1 + offset):
        layout = slide.get("layout", "content")
        chart = slide.get("chart") or slide.get("diagram") or {}
        parts = [layout, chart.get("type", "chart") if isinstance(chart, dict) and chart else ""]
        for key in ("metrics", "cards", "table", "bullets", "image", "media", "hero_quote", "callout"):
            if slide.get(key):
                parts.append(key + (str(len(slide[key])) if key in ("metrics", "cards") else ""))
        for key in ("chart_position", "cards_layout", "dark"):
            if slide.get(key):
                parts.append(str(slide[key]))
        signature = "/".join(filter(None, parts))
        run = run + 1 if signature == last else 1
        last = signature
        if run == 3:
            repeat = dict(kind="repeat", start=page-2, end=page, signature=signature,
                          advice="连续三页以上结构相同，可将关键结论改为数据页或引语页。")
            issues.append(repeat)
        elif run > 3:
            repeat["end"] = page
        width = _units(slide)
        limit = 260 if layout in ("cover", "section", "closing", "data-hero") else 640
        blocks = sum(len(slide.get(k) or []) for k in ("metrics", "cards", "bullets"))
        dense = width > limit or blocks > 8
        pages.append(dict(page=page, signature=signature, text_units=width, limit=limit,
                          blocks=blocks, dense=dense))
        if dense:
            issues.append(dict(kind="density", page=page, text_units=width, blocks=blocks,
                               advice="拆分列表或将补充说明移入讲稿，并用 audit 复核实际排版。"))
    return {"pages": pages, "issues": issues}


def sample(data):
    """Pick cover, evidence and argument, without synthesizing missing claims."""
    slides = data["slides"]
    auto = slides[0].get("layout") != "cover" and not data.get("omit_cover")
    chosen = [] if auto else [0]
    for evidence in (True, False):
        for i, s in enumerate(slides):
            is_data = s.get("layout") in ("insight","impact","comparison") or any(s.get(k) for k in ("chart", "metric", "metrics", "table", "diagram"))
            if i not in chosen and is_data == evidence and s.get("layout") not in ("cover", "section", "closing"):
                chosen.append(i)
                break
    chosen.extend(i for i in range(len(slides)) if i not in chosen)
    chosen = chosen[:3-int(auto)]
    pages = ([1] if auto else []) + [i+1+int(auto) for i in chosen]
    return dict(data, slides=[slides[i] for i in chosen], include_notes=False, start_view="slides"), pages


def preview_designs(data, output_path, designs=None, base_dir=None, gallery=False, five=False):
    from .decks import normalize
    from .renderer import render_document

    names = list(DESIGNS) if gallery else list(DEFAULTS if designs is None else designs)
    if not gallery and designs is None and data.get("design"):
        names=list(dict.fromkeys([data["design"]]+names))[:3]
    if not gallery and (len(names) != 3 or len(set(names)) != 3 or any(k not in DESIGNS for k in names)):
        raise ValueError("请选择三个不同的有效设计风格")
    out = Path(output_path).expanduser().resolve()
    if out.suffix.lower() != ".html" or ".showcase" in out.parts:
        raise ValueError("请指定历史版本目录外的 .html 文件")
    deck, pages = sample(normalize(data))
    if five:
        original = normalize(data)
        source = original["slides"]
        offset = int(not original.get("omit_cover") and source[0].get("layout") != "cover")
        picks = []
        for key in ("cover","section","data-hero","chart","closing"):
            aliases = {"cover":"hero-stage","section":"thesis","data-hero":"insight","chart":"stack","closing":"decision"}
            if key == "cover" and offset:
                continue
            for i,slide in enumerate(source):
                if i not in picks and (slide.get("layout") in (key,aliases[key]) or
                        key=="chart" and (slide.get("chart") or slide.get("table") or slide.get("diagram"))):
                    picks.append(i)
                    break
        picks.extend(i for i in range(len(source)) if i not in picks)
        picks = sorted(picks[:5-offset])
        pages = ([1] if offset else []) + [i+offset+1 for i in picks]
        deck["slides"] = [source[i] for i in picks]
    # Store identical markup (including embedded assets) once across all designs.
    # Preserve line endings so each sandboxed preview reconstructs the exact HTML.
    lines = {}
    entries = []
    for name in names:
        label, theme, use = DESIGNS[name]
        selected = dict(deck, design=name)
        if name != deck.get("design"):
            selected.pop("design_map",None)
        result = render_document("slide-deck", selected, theme, base_dir=base_dir)
        if not result["ok"]:
            raise ValueError("; ".join(result["errors"]))
        # Static copies carry no presenter script, navigation state or private notes.
        markup = re.sub(r"<script\b[^>]*>.*?</script>", "", result["html"], flags=re.S | re.I)
        markup = markup.replace('<html lang=', '<html class="static-export" lang=', 1)
        indices = [lines.setdefault(line, len(lines)) for line in markup.splitlines(keepends=True)]
        entries.append([name, label, use, indices])
    shell = Path(__file__).with_name("studio.html").read_text(encoding="utf8")
    payload = json.dumps([pages, entries, list(lines)], ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(shell.replace("/*PAYLOAD*/", payload), encoding="utf8")
    return dict(ok=True, output_path=str(out), designs=names, pages=pages)
