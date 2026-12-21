"""Offline presentation and document toolkit."""
import json
from pathlib import Path

__version__ = json.loads((Path(__file__).resolve().parents[2] / "plugin.json").read_text(encoding="utf-8"))["version"]
