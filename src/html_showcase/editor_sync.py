"""Bidirectional sync between editable self-contained HTML and structured JSON sources."""

import json
import re
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional

from .decks import changed, normalize, save_json
from .templates.schemas import TEMPLATE_REGISTRY, validate_input
from .utils import production_dated_path

ASSET_PLACEHOLDER = "__HS_EMBEDDED_ASSET__"
_SOURCE_SCRIPT_RE = re.compile(
    r'<script\b[^>]*\bid=["\']hs-source-data["\'][^>]*>(.*?)</script>',
    re.S | re.I,
)
_IMG_DATA_URI_RE = re.compile(r'\bsrc=["\'](data:image/[^"\']+)["\']', re.I)


def _strip_large_data_uris(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_large_data_uris(v) for k, v in obj.items() if k != "_showcase"}
    if isinstance(obj, list):
        return [_strip_large_data_uris(v) for v in obj]
    if isinstance(obj, str) and obj.startswith("data:") and len(obj) > 64:
        return ASSET_PLACEHOLDER
    return obj


def _restore_assets(target: Any, original: Any, fallback_uris: List[str]) -> Any:
    if isinstance(target, dict):
        orig_dict = original if isinstance(original, dict) else {}
        return {
            k: _restore_assets(v, orig_dict.get(k), fallback_uris)
            for k, v in target.items()
        }
    if isinstance(target, list):
        orig_list = original if isinstance(original, list) else []
        return [
            _restore_assets(v, orig_list[i] if i < len(orig_list) else None, fallback_uris)
            for i, v in enumerate(target)
        ]
    if target == ASSET_PLACEHOLDER:
        if isinstance(original, str) and original:
            return original
        if fallback_uris:
            return fallback_uris[0]
        return ""
    return target


def _binding_paths(raw, view, path=()):
    """Index only public, resolved leaves, using slide ids across reorders."""
    from .facts import _EXACT_REF_RE, _INTERP_RE
    if isinstance(raw, dict) and isinstance(view, dict):
        for k in sorted(raw.keys() & view.keys()):
            if k not in ("facts", "_showcase"):
                yield from _binding_paths(raw[k], view[k], path + (k,))
    elif isinstance(raw, list) and isinstance(view, list):
        for i, (item, visible) in enumerate(zip(raw, view)):
            key = item.get("id") if path == ("slides",) and isinstance(item, dict) else None
            yield from _binding_paths(item, visible, path + (key or i,))
    elif isinstance(raw, str) and (_EXACT_REF_RE.fullmatch(raw.strip()) or _INTERP_RE.search(raw)):
        yield path, raw, view


def _restore_bindings(master, edited, baseline):
    from .facts import resolve_facts
    view, _ = resolve_facts(master)
    previous = {tuple(path): v for path, v in baseline}
    conflicts = []
    for path, template, current in _binding_paths(master, view):
        parent = edited
        for part in path[:-1]:
            if isinstance(parent, list) and isinstance(part, str):
                parent = next((s for s in parent if isinstance(s, dict) and s.get("id") == part), None)
            elif isinstance(parent, list) and part < len(parent):
                parent = parent[part]
            elif isinstance(parent, dict):
                parent = parent.get(part)
            else:
                parent = None
                break
        k = path[-1]
        if not ((isinstance(parent, dict) and k in parent) or
                (isinstance(parent, list) and isinstance(k, int) and k < len(parent))):
            if path[-1] not in ("notes", "cover_notes"):
                conflicts.append(list(path))
            continue
        if parent[k] in (template, previous.get(path, current), current):
            parent[k] = template
        else:
            conflicts.append(list(path))
    return conflicts


def mark_text_bindings(raw, resolved, templates):
    """Wrap resolved strings in a render-only marker. Numeric inputs stay numeric."""
    from .facts import _INTERP_RE, _EXACT_REF_RE
    if isinstance(raw, dict):
        out = {}
        for key, value in resolved.items():
            if key in ("facts", "_showcase", "notes", "cover_notes", "id", "layout", "time", "duration"):
                out[key] = value
            elif key == "html" and isinstance(raw[key], str) and raw.get("facts"):
                # Freeform fragments may contain several independent text nodes.
                from .facts import resolve_facts
                tokens = list(dict.fromkeys(m[0] for m in _INTERP_RE.finditer(raw[key])))
                expanded, _ = resolve_facts({"facts": raw["facts"], "tokens": tokens})
                marked = dict(zip(tokens, mark_text_bindings(tokens, expanded["tokens"], templates)))
                out[key] = _INTERP_RE.sub(lambda m: marked[m[0]], raw[key])
            else:
                out[key] = mark_text_bindings(raw[key], value, templates)
        return out
    if isinstance(raw, list):
        return [mark_text_bindings(a,b,templates) for a,b in zip(raw,resolved)]
    if isinstance(raw, str) and isinstance(resolved, str) and resolved and raw != resolved and (
            _INTERP_RE.search(raw) or _EXACT_REF_RE.fullmatch(raw.strip())):
        templates.append(raw)
        # Private-use characters keep numeric watermark extraction unchanged.
        return "\ue000" + chr(0xf0000 + len(templates)-1) + resolved + "\ue001"
    return resolved


def attach_text_bindings(body, templates):
    """Record templates beside text nodes only. Never put editor markup in attributes."""
    from html import unescape
    pattern = re.compile(r"\ue000([\U000f0000-\U000ffffd])(.*?)\ue001", re.S)
    bindings = []
    def annotate(match):
        text = match[0]
        if text.startswith("<") or "\ue000" not in text:
            return text
        def original(token):
            index = ord(token[1]) - 0xf0000
            return templates[index] if index < len(templates) else token[2]
        if not pattern.search(text):
            return text
        bindings.append(pattern.sub(original, unescape(text)))
        return f"<!--hs-bind:{len(bindings)-1}-->" + text
    body = re.sub(r"<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<[^>]*>|[^<]+", annotate, body, flags=re.S | re.I)
    body = pattern.sub(r"\2", body)
    return body, bindings


def _client_paths(value):
    """Keep local absolute asset paths out of the client source skeleton."""
    if isinstance(value,dict):
        return {k:_client_paths(v) for k,v in value.items()}
    if isinstance(value,list):
        return [_client_paths(v) for v in value]
    if isinstance(value,str) and re.match(r"^(?:file:|/|~/|[a-zA-Z]:[\\/])",value) and re.search(
            r"\.(?:png|gif|webp|svg|jpe?g|avif|bmp)$",value,re.I):
        return ASSET_PLACEHOLDER
    return value


def pack_editable_source(template: str, data: Dict[str, Any], theme: str, bindings=None) -> str:
    """Serialize compact source skeleton for in-browser JSON export & lossless round-trip.

    Never duplicates base64 assets, never includes local filesystem paths (_showcase),
    and strips all speaker notes & internal facts ledger when include_notes is False.
    """
    from .facts import resolve_facts
    is_public = isinstance(data, dict) and data.get("include_notes") is False
    if is_public:
        resolved_copy, _ = resolve_facts(data)
        cleaned = _client_paths(_strip_large_data_uris(resolved_copy))
        cleaned.pop("facts", None)
        cleaned.pop("cover_notes", None)
        for slide in cleaned.get("slides") or []:
            if isinstance(slide, dict):
                slide.pop("notes", None)
        ledger_entries: List[Dict[str, Any]] = []
    else:
        _, ledger_summary = resolve_facts(data)
        cleaned = _strip_large_data_uris(deepcopy(data))
        ledger_entries = ledger_summary["entries"]
    if template=="slide-deck":
        slides = cleaned.get("slides") or []
        start = int(bool(slides and slides[0].get("layout")!="cover" and not cleaned.get("omit_cover")))
        if is_public:
            if not start:
                cleaned.pop("cover_inset",None)
            for item in [cleaned.get("cover_inset")]+[s.get("inset_photo") for s in slides]:
                if item:
                    for key in list(item):
                        if key not in ("src","origin","credit","alt","caption","x","y","zoom","mask","opacity"):
                            del item[key]
        if start and (cleaned.get("cover_inset") or {}).get("src"):
            cleaned["cover_inset"]["src"]="__HS_PHOTO_0-0__"
        for idx, slide in enumerate(slides,start):
            if (slide.get("inset_photo") or {}).get("src"):
                slide["inset_photo"]["src"]=f"__HS_PHOTO_{idx}-0__"
            if is_public:
                slide.pop("image_brief",None)
                if slide.get("layout") not in ("photo","cover"):
                    slide.pop("photos",None)
            if slide.get("layout")=="photo" or (slide.get("layout")=="cover" and slide.get("photos")):
                slide["photos"] = slide.get("photos") or [{}]
                for n, photo in enumerate(slide["photos"]):
                    if photo.get("src"):
                        photo["src"]=f"__HS_PHOTO_{idx}-{n}__"
                    if is_public:
                        for key in list(photo):
                            if key not in ("src","origin","credit","alt","caption","x","y","zoom","mask","opacity"):
                                del photo[key]
    payload: Dict[str, Any] = {"template": template, "theme": theme, "data": cleaned}
    if bindings and not is_public:
        payload["bindings"] = bindings
    if is_public and data.get("facts"):
        payload["baseline"] = [[path, v] for path, _, v in _binding_paths(data, cleaned)]
    if ledger_entries:
        from .facts import formula_program
        payload["ledger"] = [dict(e, program=formula_program(e["formula"])) if e["formula"] else e
                             for e in ledger_entries]
    encoded = (
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace("url(", r"url\u0028")
    )
    return f'<script id="hs-source-data" type="application/json">{encoded}</script>'


class _SlideDOMExtractor(HTMLParser):
    """Fallback DOM inspector when HTML was hand-edited outside the in-browser save button."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.doc_title: Optional[str] = None
        self._in_doc_title = False
        self.slides: List[Dict[str, Any]] = []
        self.photos = {}
        self._cur_slide: Optional[Dict[str, Any]] = None
        self._slide_depth = 0
        self._capture_key: Optional[str] = None
        self._capture_depth = 0
        self._buf: List[str] = []
        self._in_bullet_list = False
        self._bullet_depth = 0
        self._card_depth = 0

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        ad = dict(attrs)
        if tag=="img":
            if ad.get("data-hs-photo"):
                self.photos[ad["data-hs-photo"]]=ad.get("src","")
            return
        cls = set((ad.get("class") or "").split())

        if tag == "title" and self._cur_slide is None:
            self._in_doc_title = True
            self._buf = []
            return

        if tag == "section" and "slide" in cls and self._cur_slide is None:
            self._cur_slide = {
                "index": int(ad.get("data-index") or len(self.slides)),
                "id": ad.get("data-slide-id") or "",
                "layout": ad.get("data-layout") or "",
                "classes": cls,
                "attrs": ad,
                "bullets": [],
            }
            self._slide_depth = 1
            return

        if self._cur_slide is None:
            return

        self._slide_depth += 1

        if "data-split-grid" in ad:
            if ad.get("data-hs-swap") in ("0", "1"):
                self._cur_slide["swap_cols"] = ad["data-hs-swap"] == "1"
            if ad.get("data-hs-split"):
                self._cur_slide["split_ratio"] = ad["data-hs-split"]

        if "data-card-grid" in ad and ad.get("data-hs-cols"):
            self._cur_slide["cards_layout"] = ad["data-hs-cols"]

        if "card" in cls and self._card_depth == 0 and "bullet-list" not in cls:
            # Track card nesting so card-internal bullets aren't confused when cards exist
            self._card_depth = 1
        elif self._card_depth > 0:
            self._card_depth += 1

        if tag == "ul" and "bullet-list" in cls and not self._in_bullet_list:
            self._in_bullet_list = True
            self._bullet_depth = 1
        elif self._in_bullet_list:
            self._bullet_depth += 1

        if self._capture_key is not None:
            self._capture_depth += 1
            if tag == "br":
                self._buf.append("\n")
            return

        for cname, field in (
            ("cover-title", "title"),
            ("slide-title", "title"),
            ("sec-div-title", "title"),
            ("biz-title", "title"),
            ("cover-sub", "subtitle"),
            ("sec-div-sub", "subtitle"),
            ("biz-copy", "subtitle"),
            ("slide-lead", "lead"),
            ("slide-eyebrow", "eyebrow"),
            ("dh-eyebrow", "eyebrow"),
            ("biz-tag", "eyebrow"),
            ("dh-claim", "claim"),
            ("dh-value", "dh_value"),
            ("dh-unit", "dh_unit"),
            ("dh-label", "dh_label"),
            ("tldr-body", "callout"),
        ):
            if cname in cls:
                self._capture_key = field
                self._capture_depth = 1
                self._buf = []
                return

        if tag == "li" and self._in_bullet_list:
            self._capture_key = "__bullet__"
            self._capture_depth = 1
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_doc_title or self._capture_key is not None:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag=="img":
            return
        if self._in_doc_title and tag == "title":
            self._in_doc_title = False
            self.doc_title = "".join(self._buf).strip()
            return

        if self._cur_slide is None:
            return

        if self._capture_key is not None:
            self._capture_depth -= 1
            if self._capture_depth == 0:
                val = "".join(self._buf).strip()
                if self._capture_key == "__bullet__":
                    self._cur_slide["bullets"].append(val)
                else:
                    self._cur_slide[self._capture_key] = val
                self._capture_key = None

        if self._in_bullet_list:
            self._bullet_depth -= 1
            if self._bullet_depth == 0:
                self._in_bullet_list = False

        if self._card_depth > 0:
            self._card_depth -= 1

        self._slide_depth -= 1
        if self._slide_depth == 0:
            self.slides.append(self._cur_slide)
            self._cur_slide = None


def _apply_dom_overrides(data: Dict[str, Any], dom: _SlideDOMExtractor, apply_text: bool = False) -> None:
    """Overlay direct DOM text/layout attribute edits onto slide-deck data."""
    slides = data.get("slides")
    if not isinstance(slides, list) or not dom.slides:
        return
    auto_cover = bool(slides and slides[0].get("layout") != "cover" and not data.get("omit_cover"))
    by_id = {s.get("id"): s for s in slides if isinstance(s, dict) and s.get("id")}

    for d_sl in dom.slides:
        idx = d_sl["index"]
        if auto_cover and idx == 0:
            if apply_text:
                if "title" in d_sl and d_sl["title"]:
                    if "cover_title" in data:
                        data["cover_title"] = d_sl["title"]
                    else:
                        data["title"] = d_sl["title"]
                if "subtitle" in d_sl:
                    data["subtitle"] = d_sl["subtitle"]
            continue

        s_idx = idx - (1 if auto_cover else 0)
        target = by_id.get(d_sl["id"]) if d_sl["id"] else None
        if target is None and 0 <= s_idx < len(slides):
            target = slides[s_idx]
        if not isinstance(target, dict):
            continue

        if apply_text:
            for k in ("title", "eyebrow", "callout"):
                if k in d_sl and (k in target or d_sl[k]):
                    target[k] = d_sl[k]
            if "lead" in d_sl:
                if "subtitle" in target and "lead" not in target:
                    target["subtitle"] = d_sl["lead"]
                else:
                    target["lead"] = d_sl["lead"]
            if "subtitle" in d_sl:
                target["subtitle"] = d_sl["subtitle"]
            if "claim" in d_sl:
                target["claim"] = d_sl["claim"]
            if d_sl.get("bullets") and isinstance(target.get("bullets"), list) and not target.get("cards"):
                target["bullets"] = list(d_sl["bullets"])

        ad = d_sl["attrs"]
        if ad.get("data-hs-zoom"):
            try:
                target["zoom"] = round(float(ad["data-hs-zoom"]), 3)
            except ValueError:
                pass
        if ad.get("data-hs-title-px"):
            try:
                target["title_px"] = int(float(ad["data-hs-title-px"]))
            except ValueError:
                pass
        if "data-hs-compact" in ad:
            if ad["data-hs-compact"] == "1":
                target["compact"] = True
            else:
                target.pop("compact", None)
        if "swap_cols" in d_sl:
            if d_sl["swap_cols"]:
                target["swap_cols"] = True
            else:
                target.pop("swap_cols", None)
        if "split_ratio" in d_sl:
            target["split_ratio"] = d_sl["split_ratio"]
        if "cards_layout" in d_sl:
            target["cards_layout"] = d_sl["cards_layout"]
        if ad.get("data-hs-tone") in ("dark", "light"):
            lay = (target.get("layout") or "content").lower()
            if lay in ("data-hero", "full-data", "hero-metric", "section", "section-divider", "divider", "chapter", "hero-stage", "decision"):
                target["light"] = ad["data-hs-tone"] == "light"
            elif lay not in ("cover", "closing"):
                target["dark"] = ad["data-hs-tone"] == "dark"


def extract_edited_data(
    html_path: str,
    source_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Extract structured JSON from an edited HTML file and merge safely with optional original JSON."""
    p = Path(html_path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"HTML 文件不存在：{p}")
    raw_html = p.read_text(encoding="utf-8")
    fallback_uris = _IMG_DATA_URI_RE.findall(raw_html)

    dom = _SlideDOMExtractor()
    dom.feed(raw_html)

    m = _SOURCE_SCRIPT_RE.search(raw_html)
    template = "slide-deck" if 'data-layout="slide-deck"' in raw_html[:800] else "freeform"
    theme = None
    conflicts = []

    if m:
        payload = json.loads(m.group(1))
        template = payload.get("template") or template
        theme = payload.get("theme")
        extracted = payload.get("data")
        if not isinstance(extracted, dict):
            raise ValueError("内嵌源数据格式无效")
        other_uris = list(fallback_uris)
        for value in dom.photos.values():
            if value in other_uris:
                other_uris.remove(value)
        merged = _restore_assets(extracted, source_data, other_uris)
        if template=="slide-deck":
            for slide in [*merged.get("slides", []),{"inset_photo":merged.get("cover_inset")}]:
                for photo in [*(slide.get("photos") or []),slide.get("inset_photo") or {}]:
                    match=re.fullmatch(r"__HS_PHOTO_([0-9]+-[0-9]+)__",photo.get("src",""))
                    if match:
                        value=dom.photos.get(match[1])
                        if not value:
                            raise ValueError("缺少对应图片 "+match[1])
                        photo["src"]=value
    elif source_data is not None:
        merged = deepcopy(source_data)
        if dom.doc_title and template != "slide-deck":
            merged["title"] = dom.doc_title
    else:
        raise ValueError("该 HTML 未包含可编辑源数据（可能为旧版生成或设置了 editable=false），请同时提供原 JSON 源稿。")

    # Overlay any direct DOM attribute overrides not yet flushed via in-browser save
    if template == "slide-deck":
        _apply_dom_overrides(merged, dom, apply_text=(m is None))

    if isinstance(source_data, dict):
        if "_showcase" in source_data and "_showcase" not in merged:
            merged["_showcase"] = deepcopy(source_data["_showcase"])
        # If the edited HTML was a --no-notes client copy, never wipe out master speaker notes
        if merged.get("include_notes") is False or (
            m is None and any(s.get("notes") for s in source_data.get("slides", []))
        ):
            if "cover_notes" in source_data and not merged.get("cover_notes"):
                merged["cover_notes"] = source_data["cover_notes"]
            orig_by_id = {
                s.get("id"): s for s in source_data.get("slides", [])
                if isinstance(s, dict) and s.get("id")
            }
            orig_slides = source_data.get("slides", [])
            for idx, sl in enumerate(merged.get("slides", [])):
                if not isinstance(sl, dict) or sl.get("notes"):
                    continue
                ref = orig_by_id.get(sl.get("id")) if sl.get("id") else (
                    orig_slides[idx] if idx < len(orig_slides) else None
                )
                if isinstance(ref, dict) and ref.get("notes"):
                    sl["notes"] = ref["notes"]
            if source_data.get("facts") and (merged.get("include_notes") is False or not merged.get("facts")):
                merged["facts"] = deepcopy(source_data["facts"])
                conflicts = _restore_bindings(source_data, merged, payload.get("baseline", []) if m else [])
            if source_data.get("include_notes") is not False:
                merged.pop("include_notes", None)

    from .facts import resolve_facts
    resolved_merged, _ = resolve_facts(merged)
    if template in TEMPLATE_REGISTRY:
        validate_input(resolved_merged, TEMPLATE_REGISTRY[template]["schema"])
    if template == "slide-deck":
        merged = normalize(merged)

    diff_summary: Dict[str, Any] = {}
    if isinstance(source_data, dict) and template == "slide-deck":
        base_norm = normalize(source_data)
        old_by_id = {s["id"]: s for s in base_norm["slides"]}
        new_by_id = {s["id"]: s for s in merged["slides"]}
        diff_summary = {
            "changed_slides": {
                k: changed(old_by_id[k], new_by_id[k])
                for k in old_by_id
                if k in new_by_id and old_by_id[k] != new_by_id[k]
            },
            "added_slides": [k for k in new_by_id if k not in old_by_id],
            "removed_slides": [k for k in old_by_id if k not in new_by_id],
            "global_fields": [
                k for k in changed(base_norm, merged) if k not in ("slides", "_showcase")
            ],
        }

    return {
        "ok": True,
        "template": template,
        "theme": theme,
        "source_html": str(p),
        "data": merged,
        "diff": diff_summary,
        "binding_conflicts": conflicts,
    }


def sync_edited_html(
    html_path: str,
    source_path: Optional[str] = None,
    output_path: Optional[str] = None,
    project_dir: Optional[str] = None,
    apply: bool = True,
    no_date_stamp: bool = False,
) -> Dict[str, Any]:
    """Sync edits from an offline-edited HTML back into a JSON file or guided project."""
    base_data: Optional[Dict[str, Any]] = None
    proj_root: Optional[Path] = None

    if project_dir:
        proj_root = Path(project_dir).expanduser().resolve()
        deck_file = proj_root / "deck.json"
        if not deck_file.is_file():
            raise FileNotFoundError(f"项目未包含 deck.json：{deck_file}")
        base_data = json.loads(deck_file.read_text(encoding="utf-8"))
    elif source_path:
        sp = Path(source_path).expanduser().resolve()
        base_data = json.loads(sp.read_text(encoding="utf-8"))

    extracted = extract_edited_data(html_path, source_data=base_data)
    updated = extracted["data"]

    result: Dict[str, Any] = {
        "ok": True,
        "template": extracted["template"],
        "theme": extracted["theme"],
        "source_html": extracted["source_html"],
        "diff": extracted["diff"],
        "applied": False,
        "data": updated,
    }

    if extracted["binding_conflicts"]:
        result.update(ok=False, binding_conflicts=extracted["binding_conflicts"],
                      error="客户修改涉及绑定字段，请核对原稿和客户修改后再同步。未写入文件。")
        return result

    if proj_root is not None:
        from .projects import project as run_project
        if extracted["template"] != "slide-deck":
            raise ValueError("仅 slide-deck HTML 支持直接回写演示项目")
        check = run_project(
            "verify_changes",
            {"project_dir": str(proj_root), "data": updated, "apply": bool(apply)},
        )
        result["project_dir"] = str(proj_root)
        result["verify"] = {
            k: check[k]
            for k in ("changed", "violations", "pages", "global_fields", "locks")
            if k in check
        }
        result["applied"] = bool(apply) and not check.get("violations")
        if apply:
            result["output_path"] = str(proj_root / "deck.json")

    if output_path and apply:
        raw_out = output_path if no_date_stamp else production_dated_path(output_path)
        out_p = Path(raw_out).expanduser().resolve()
        if out_p.suffix.lower() != ".json":
            raise ValueError("导出源稿请使用 .json 扩展名")
        if ".showcase" in out_p.parts:
            raise ValueError("历史版本目录不能作为输出路径")
        result["output_path"] = save_json(out_p, updated)
        result["applied"] = True

    return result
