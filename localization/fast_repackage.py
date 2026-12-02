#!/usr/bin/env python3
"""Repackage an unsigned compatible APK without changing any executable code."""
import argparse
import copy
import hashlib
import json
import re
import sqlite3
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "assets/piru/module/Resources/"
DB = PREFIX + "piru-substances.sqlite"
STAMP = PREFIX + "piru-catalog-sha256.txt"
RU = PREFIX + "ru.lproj/Localizable.strings"
UI_MAP = "localization/ru_android.json"
ALLOWED_CHANGES = {
    UI_MAP,
    "localization/ru_substance_names.json",
    "localization/ru_effect_labels.json",
    "localization/ru_category_mechanisms.json",
    "localization/ru_class_mechanisms.json",
    "localization/ru_individual_mechanisms.json",
}
# OpenStep strings are quoted key/value pairs. Refuse unsupported encodings or escapes.
QUOTED = r'"(?:[^"\\\r\n]|\\.)*"'
ENTRY = re.compile(r'(' + QUOTED + r')\s*=\s*(' + QUOTED + r')\s*;')
GAP = re.compile(r'(?:\s+|/\*[\s\S]*?\*/|//[^\r\n]*)*')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compatible(base, target):
    subprocess.run(["git", "merge-base", "--is-ancestor", base, target], cwd=ROOT, check=True)
    raw = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z", base, target], cwd=ROOT)
    changes = {p.decode("utf-8") for p in raw.split(b"\0") if p}
    forbidden = changes - ALLOWED_CHANGES
    if forbidden:
        raise ValueError("Full build required for changes: " + ", ".join(sorted(forbidden)))
    return changes


def parse_strings(raw):
    text = raw.decode("utf-8-sig")
    found = {}
    last = 0
    for m in ENTRY.finditer(text):
        if not GAP.fullmatch(text[last:m.start()]):
            raise ValueError("Unsupported .strings syntax")
        key, value = (json.loads(m.group(i)) for i in (1, 2))
        if key in found:
            raise ValueError("Duplicate .strings key")
        found[key] = (value, m.start(2), m.end(2))
        last = m.end()
    if not found or not GAP.fullmatch(text[last:]):
        raise ValueError("Unsupported or empty .strings table")
    return text, found


def update_strings(raw, before, after):
    if set(before) != set(after):
        raise ValueError("UI keys changed: full build required")
    text, entries = parse_strings(raw)
    edits = []
    for key in before:
        if before[key] == after[key]:
            continue
        if key not in entries or entries[key][0] != before[key]:
            raise ValueError("Baseline UI text differs: " + repr(key))
        _, start, end = entries[key]
        edits.append((start, end, json.dumps(after[key], ensure_ascii=False)))
    for start, end, value in sorted(edits, reverse=True):
        text = text[:start] + value + text[end:]
    new = (("\ufeff" if raw.startswith(b"\xef\xbb\xbf") else "") + text).encode("utf-8")
    _, verified = parse_strings(new)
    expected = {key: entry[0] for key, entry in entries.items()}
    expected.update({key: after[key] for key in before if before[key] != after[key]})
    if {key: entry[0] for key, entry in verified.items()} != expected:
        raise ValueError("Russian string verification failed")
    return new


def check_db(path):
    with sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("Invalid SQLite catalog")


def names(archive):
    result = archive.namelist()
    if len(set(result)) != len(result):
        raise ValueError("Duplicate APK entries")
    if any(n.startswith("META-INF/") and re.search(r"\.(RSA|DSA|EC|SF)$", n, re.I) for n in result):
        raise ValueError("Expected an unsigned baseline APK")
    return set(result)


def repackage(base, output, database, before=None, after=None):
    if Path(base).resolve() == Path(output).resolve():
        raise ValueError("Never overwrite the baseline")
    check_db(database)
    data = Path(database).read_bytes()
    with zipfile.ZipFile(base) as src:
        entries = names(src)
        needed = {DB, STAMP, "AndroidManifest.xml", "classes.dex", "lib/arm64-v8a/libPiru.so"}
        if not needed <= entries:
            raise ValueError("Incompatible baseline, missing: " + str(sorted(needed - entries)))
        if src.read(STAMP) != sha(src.read(DB)).encode("ascii"):
            raise ValueError("Baseline database identity is missing or incorrect")
        replacements = {DB: data, STAMP: sha(data).encode("ascii")}
        if before is not None and before != after:
            if RU not in entries:
                raise ValueError("Skip Russian strings not found at expected path; full build required")
            replacements[RU] = update_strings(src.read(RU), before, after)
        with zipfile.ZipFile(output, "w", allowZip64=False) as dst:
            dst.comment = src.comment
            for entry in src.infolist():
                dst.writestr(copy.copy(entry), replacements[entry.filename] if entry.filename in replacements else src.read(entry))
        with zipfile.ZipFile(output) as dst:
            if names(dst) != entries or dst.testzip() is not None:
                raise ValueError("APK archive verification failed")
            for name in entries:
                expected = replacements[name] if name in replacements else src.read(name)
                if dst.read(name) != expected:
                    raise ValueError("Unexpected APK member change: " + name)
    print("Verified executable and non-localization entries unchanged; replaced " + ", ".join(sorted(replacements)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-apk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--target-commit", required=True)
    args = parser.parse_args()
    changes = compatible(args.base_commit, args.target_commit)
    before = after = None
    if UI_MAP in changes:
        before = json.loads(subprocess.check_output(["git", "show", args.base_commit + ":" + UI_MAP], cwd=ROOT))
        after = json.loads((ROOT / UI_MAP).read_text(encoding="utf-8"))
    repackage(args.base_apk, args.output, args.database, before, after)


if __name__ == "__main__":
    main()
