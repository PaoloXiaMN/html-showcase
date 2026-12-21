"""Portable brand assets and append-only local presentation snapshots."""
import base64
import json
import mimetypes
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def brand_kit(result, logo=None):
    kit = {"brand_theme": result["brand_theme"]}
    if logo:
        p = Path(logo).expanduser()
        mime = mimetypes.guess_type(p.name)[0]
        if mime not in ("image/png", "image/jpeg", "image/svg+xml", "image/webp", "image/gif"):
            raise ValueError("品牌 Logo 需要 PNG、JPEG、SVG、WebP 或 GIF")
        kit["logo"] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
    return kit


def read_json(path):
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8"))


def versions(args, data=None):
    root = Path(args["project_dir"]).expanduser().resolve() / ".showcase" / "versions"
    if data is not None:
        root.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc)
        key = now.strftime("%Y%m%dT%H%M%S%fZ-") + uuid4().hex[:10]
        meta = dict(version_id=key, title=data["title"], pages=len(data["slides"]) +
                    int(not data.get("omit_cover") and data["slides"][0].get("layout") != "cover"),
                    label=args.get("label", ""), created=now.isoformat())
        dest = root / (key + ".json")
        temp = dest.with_suffix(".tmp")
        with temp.open("x", encoding="utf-8") as stream:
            json.dump(dict(meta=meta, data=data), stream, ensure_ascii=False, indent=2)
        temp.rename(dest)
        return dict(ok=True, **meta)
    if "version_id" not in args:
        return dict(ok=True, versions=[read_json(p)["meta"] for p in sorted(root.glob("*.json"), reverse=True)])
    key = args["version_id"]
    if not re.fullmatch(r"\d{8}T\d{12}Z-[a-f0-9]{10}", key):
        raise ValueError("无效的版本 ID")
    saved = read_json(root / (key + ".json"))
    return dict(ok=True, **saved)
