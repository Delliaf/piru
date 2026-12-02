#!/usr/bin/env python3
"""Overlay manually reviewed Russian Android UI strings, preserving English fallback."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATTERN = re.compile(r"%(?:\d+\$)?(?:@|lld|ld|lf|d|f|%)")

def apply(path):
    catalog = json.loads(path.read_text(encoding="utf-8"))
    translations = json.loads((ROOT / "ru_android.json").read_text(encoding="utf-8"))
    strings = catalog["strings"]
    count = 0
    for key, value in translations.items():
        if key not in strings:
            raise ValueError(f"Unknown catalog key: {key!r}")
        if PATTERN.findall(key) != PATTERN.findall(value):
            raise ValueError(f"Format arguments changed: {key!r}")
        entry = strings[key]
        if entry.get("shouldTranslate") is False:
            raise ValueError(f"Nontranslatable entry: {key!r}")
        entry.setdefault("localizations", {})["ru"] = {
            "stringUnit": {"state": "translated", "value": value}
        }
        count += 1
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Russian overlay: {count}/{len(strings)} entries. Untranslated content falls back to English.")

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
