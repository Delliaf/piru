#!/usr/bin/env python3
"""Apply only explicitly authored Russian translations, matched to exact original prose."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).parent

def apply(path):
    records = json.loads((ROOT / "ru_individual_mechanisms.json").read_text(encoding="utf-8"))
    originals = json.loads((ROOT.parent / "data/curated/mechanisms.json").read_text(encoding="utf-8"))
    index = {x["name"]: x for x in originals}
    for record in records:
        source = index[record["name"]]
        if any(source[k] != record["source"][k] for k in ("summary", "description")):
            raise ValueError(f"Original changed: {record['name']}")
        if not all(record["ru"].get(k) for k in ("summary", "description")):
            raise ValueError("Empty translation")
    by_source = {(x["source"]["summary"],x["source"]["description"]): x["ru"] for x in records}
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        rows = db.execute("SELECT substance_id,source_id,summary,description,citation_id FROM mechanisms_summary WHERE language='en'").fetchall()
        count = 0
        for sid, source, summary, description, citation in rows:
            ru = by_source.get((summary, description))
            if ru is None:
                continue
            cur = db.execute("INSERT INTO mechanisms_summary(substance_id,source_id,summary,description,language,machine_translated,citation_id) VALUES (?,?,?,?,'ru',0,?) ON CONFLICT(substance_id,source_id,language) DO NOTHING",
                             (sid,source,ru["summary"],ru["description"],citation))
            count += cur.rowcount
        print(f"Individual mechanism translations: {len(records)}/{len(originals)} source entries, {count} new database rows.")

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
