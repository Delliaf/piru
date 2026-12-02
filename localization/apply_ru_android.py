#!/usr/bin/env python3
"""Overlay the complete Russian Android UI catalog and fail on missing strings."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATTERN = re.compile(r"%(?:\d+\$)?(?:@|lld|ld|lf|d|f|%)|\$\{[^}]+\}")

def apply(path):
    catalog = json.loads(path.read_text(encoding="utf-8"))
    translations = json.loads((ROOT / "ru_android.json").read_text(encoding="utf-8"))
    strings = catalog["strings"]
    missing = set(strings) - set(translations)
    extra = set(translations) - set(strings)
    if missing or extra:
        raise ValueError(f"Catalog coverage mismatch: missing={sorted(missing)!r}, extra={sorted(extra)!r}")
    for key, value in translations.items():
        if not isinstance(value, str) or (key and not value.strip()):
            raise ValueError(f"Missing Russian value: {key!r}")
        if PATTERN.findall(key) != PATTERN.findall(value):
            raise ValueError(f"Format arguments changed: {key!r}")
        entry = strings[key]
        if entry.get("shouldTranslate") is False:
            raise ValueError(f"Nontranslatable entry: {key!r}")
        entry.setdefault("localizations", {})["ru"] = {
            "stringUnit": {"state": "translated", "value": value}
        }
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Russian overlay: {len(translations)}/{len(strings)} entries. Complete.")

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
