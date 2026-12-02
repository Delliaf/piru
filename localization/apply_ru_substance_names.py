#!/usr/bin/env python3
"""Add reviewed Russian display names to the staged (not original) SQLite database."""
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

NAMES = Path(__file__).with_name("ru_substance_names.json")


def normalize(value):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKD", value).lower().strip())


def apply(path):
    names = json.loads(NAMES.read_text(encoding="utf-8"))
    if not all(isinstance(k, str) and isinstance(v, str) and k.strip()
               and re.search(r"[А-Яа-яЁё]", v) for k, v in names.items()):
        raise ValueError("Invalid localized name")
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        rows = db.execute("SELECT id, canonical_name, display_name FROM substances").fetchall()
        canonical = {normalize(name): (sid, title) for sid, name, title in rows}
        inserted, unmatched, overridden = 0, [], []
        for name, ru in names.items():
            row = canonical.get(normalize(name))
            if row is None:
                unmatched.append(name)
                continue
            sid, title = row
            if title:
                overridden.append(name)
                continue
            collision = canonical.get(normalize(ru))
            if collision and collision[0] != sid:
                raise ValueError(f"Russian name collides with canonical identity: {name}")
            db.execute("INSERT INTO localized_names (substance_id, lang, name, name_normalized) "
                       "VALUES (?, 'ru', ?, ?) ON CONFLICT(substance_id, lang) DO UPDATE SET "
                       "name=excluded.name, name_normalized=excluded.name_normalized",
                       (sid, ru, normalize(ru)))
            inserted += 1
        if not inserted:
            raise ValueError("No matching substances found")
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Staged database integrity check failed")
    print(f"Russian substance names: {inserted} added, {len(unmatched)} unmatched, "
          f"{len(overridden)} with curated display titles; {len(rows)} substances total.")
    if unmatched:
        print("Unmatched canonical names: " + ", ".join(unmatched))
    if overridden:
        print("Existing display titles retained: " + ", ".join(overridden))


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
