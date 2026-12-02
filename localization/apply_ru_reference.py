#!/usr/bin/env python3
"""Add Russian reference-language rows only; never edit original facts or source rows."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def apply(path):
    cats = json.loads((ROOT / "ru_category_mechanisms.json").read_text(encoding="utf-8"))
    labels = json.loads((ROOT / "ru_effect_labels.json").read_text(encoding="utf-8"))
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        cat_count = 0
        for category, data in cats.items():
            row = db.execute("SELECT summary, description FROM category_mechanisms "
                             "WHERE category=? AND language='en'", (category,)).fetchone()
            expected = (data["source"]["summary"], data["source"]["description"])
            if row != expected:
                raise ValueError(f"Category source changed: {category}")
            db.execute("INSERT INTO category_mechanisms(category, language, summary, description) "
                       "VALUES (?, 'ru', ?, ?) ON CONFLICT(category, language) DO UPDATE SET "
                       "summary=excluded.summary, description=excluded.description",
                       (category, data["ru"]["summary"], data["ru"]["description"]))
            cat_count += 1
        ids = {x[0] for x in db.execute("SELECT vocab_id FROM effect_vocab")}
        present = sorted(ids.intersection(labels))
        for key in present:
            db.execute("INSERT INTO effect_vocab_labels(vocab_id, language, label, machine_translated) "
                       "VALUES (?, 'ru', ?, 0) ON CONFLICT(vocab_id, language) DO UPDATE SET "
                       "label=excluded.label, machine_translated=excluded.machine_translated", (key, labels[key]))
        if not present:
            raise ValueError("No matching effect vocabulary IDs")
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Reference overlay integrity check failed")
    print(f"Russian reference: {cat_count} category mechanisms; {len(present)}/{len(ids)} effect vocabulary IDs.")
    if ids.difference(labels):
        print("Effect IDs not translated: " + ", ".join(sorted(ids.difference(labels))))


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
