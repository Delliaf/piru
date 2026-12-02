#!/usr/bin/env python3
"""Resource-only Russian UI experiment from pinned official Android v1.15."""
import argparse
import copy
import hashlib
import json
import re
import sqlite3
import zipfile
from pathlib import Path
from apply_ru_android import PATTERN

APK_SHA = "bcc41b30abf7af42fe7b40a06adb6efc2adbab3ae3ca51094f32bb83b74a4237"
DB_SHA = "63e9b440580db0323f974cc7166f4c8932f0d40085066e06e5cfacdc8b3e8f07"
SOURCE_SHA = "cefe40ebe15602db3e1867d9cae59263b2a16ece"
PREFIX = "assets/piru/module/Resources/"
DB = PREFIX + "piru-substances.sqlite"
UI = "Localizable.strings"
XC = PREFIX + "Localizable.xcstrings"
ROOT = Path(__file__).resolve().parents[1]
SIGNATURE = re.compile(r"^META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC)|SIG-[^/]+)$", re.I)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def quote(value):
    if any(ord(c) < 32 and c not in "\r\n\t" for c in value):
        raise ValueError("Unsupported control character in translation")
    return json.dumps(value, ensure_ascii=False)


def strings_table(mapping):
    return "".join(f"{quote(key)} = {quote(value)};\n" for key, value in sorted(mapping.items())).encode("utf-8")


def translations(source_path, map_path):
    source = json.loads(Path(source_path).read_text(encoding="utf-8"))["strings"]
    ru = json.loads(Path(map_path).read_text(encoding="utf-8"))
    missing = set(source) - set(ru)
    if missing:
        raise ValueError(f"Missing official UI keys: {sorted(missing)!r}")
    result = {}
    for key in source:
        value = ru[key]
        if not isinstance(value, str) or (key and not value.strip()):
            raise ValueError(f"Empty translation: {key!r}")
        if PATTERN.findall(key) != PATTERN.findall(value):
            raise ValueError(f"Changed format arguments: {key!r}")
        result[key] = value
    return result


def entries(archive):
    names = archive.namelist()
    if len(set(names)) != len(names):
        raise ValueError("Duplicate APK entries")
    return set(names)


def repackage(base, output, source, mapping, evidence, original_db, *, expected_apk=APK_SHA, expected_db=DB_SHA):
    base, output = Path(base), Path(output)
    if base.resolve() == output.resolve():
        raise ValueError("Never overwrite the original APK")
    if sha(base.read_bytes()) != expected_apk:
        raise ValueError("Original APK SHA-256 mismatch")
    ru = translations(source, mapping)
    table = strings_table(ru)
    with zipfile.ZipFile(base) as src:
        old_names = entries(src)
        required = {DB, "AndroidManifest.xml", "classes.dex", "lib/arm64-v8a/libPiru.so"}
        if not required <= old_names:
            raise ValueError("Unexpected original APK layout: " + repr(sorted(required-old_names)))
        reference = sorted(n for n in old_names if n.startswith(PREFIX)
                           and n.endswith(".lproj/" + UI))
        if not reference:
            raise ValueError("No Skip localized string assets found; inspect APK before modifying")
        raw_db = src.read(DB)
        if sha(raw_db) != expected_db:
            raise ValueError("Bundled database does not match the official tag manifest")
        Path(original_db).write_bytes(raw_db)
        with sqlite3.connect(Path(original_db).resolve().as_uri() + "?mode=ro", uri=True) as db:
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("Original bundled SQLite integrity check failed")
        # The original base/en tables also contain generated entries. Keep them.
        # SkipFoundation's OpenStep reader assigns each encountered key into its
        # dictionary, so the appended source-exact Russian entries take precedence.
        base_table = PREFIX + "base.lproj/" + UI
        fallback = src.read(base_table) if base_table in old_names else b""
        replacements = {}
        for name in (PREFIX + "ru.lproj/" + UI, PREFIX + "en.lproj/" + UI,
                     base_table, PREFIX + UI):
            existing = src.read(name) if name in old_names else fallback
            replacements[name] = existing.rstrip(b"\n") + b"\n" + table
        if XC in old_names:
            xc = json.loads(src.read(XC))
            if set(xc["strings"]) != set(ru):
                raise ValueError("Packaged xcstrings keys differ from pinned source")
            for key, value in ru.items():
                xc["strings"][key].setdefault("localizations", {})["ru"] = {
                    "stringUnit": {"state": "translated", "value": value}
                }
            replacements[XC] = (json.dumps(xc, ensure_ascii=False, indent=2) + "\n").encode()
        removed = {n for n in old_names if SIGNATURE.fullmatch(n)}
        with zipfile.ZipFile(output, "w", allowZip64=False) as dst:
            dst.comment = src.comment
            for info in src.infolist():
                name = info.filename
                if name in removed:
                    continue
                dst.writestr(copy.copy(info), replacements[name] if name in replacements else src.read(name))
            for name in sorted(set(replacements)-old_names):
                dst.writestr(name, replacements[name], compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(output) as dst:
            expected_names = (old_names-removed) | set(replacements)
            if entries(dst) != expected_names or dst.testzip() is not None:
                raise ValueError("Repacked APK ZIP verification failed")
            for name in expected_names:
                expected = replacements[name] if name in replacements else src.read(name)
                if dst.read(name) != expected:
                    raise ValueError("Unexpected member modification: " + name)
            if sha(dst.read(DB)) != expected_db:
                raise ValueError("Clinical database changed")
    result = {
        "mode": "experimental Russian UI only; English fallback intentionally Russian",
        "upstream_source_commit": SOURCE_SHA,
        "upstream_apk_sha256": expected_apk,
        "original_database_sha256": expected_db,
        "ui_keys": len(ru),
        "original_locale_assets": reference,
        "modified_or_added_assets": sorted(replacements),
        "removed_original_signatures": sorted(removed),
        "unchanged_executable_and_database_entries": True,
        "runtime_verified": False,
    }
    Path(evidence).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "output", "source", "evidence", "original-db"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    repackage(args.base, args.output, args.source, ROOT / "localization/ru_android.json",
              args.evidence, args.original_db)


if __name__ == "__main__":
    main()
