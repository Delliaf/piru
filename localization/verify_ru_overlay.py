#!/usr/bin/env python3
"""Prove the Android overlay has changed only Russian language rows."""
import sqlite3
import sys
from pathlib import Path

ALLOWED = {
    "localized_names": "lang",
    "category_mechanisms": "language",
    "effect_vocab_labels": "language",
    "mechanisms_summary": "language",
    "descriptions": "language",
}


def ident(name):
    return '"' + name.replace('"', '""') + '"'


def verify(original, translated):
    with sqlite3.connect(translated) as db:
        db.execute("ATTACH DATABASE ? AS original", (str(Path(original).resolve()),))
        tables = {r[0] for r in db.execute("SELECT name FROM original.sqlite_master "
                                            "WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        current = {r[0] for r in db.execute("SELECT name FROM main.sqlite_master "
                                             "WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        if tables != current:
            raise AssertionError("Database schema table set changed")
        for table in sorted(tables):
            q = ident(table)
            where = f" WHERE {ident(ALLOWED[table])} IS NOT 'ru'" if table in ALLOWED else ""
            left, right = f"original.{q}{where}", f"main.{q}{where}"
            if db.execute(f"SELECT count(*) FROM {left}").fetchone() != db.execute(f"SELECT count(*) FROM {right}").fetchone():
                raise AssertionError(f"Original row count changed: {table}")
            if (db.execute(f"SELECT * FROM {left} EXCEPT SELECT * FROM {right} LIMIT 1").fetchone()
                    or db.execute(f"SELECT * FROM {right} EXCEPT SELECT * FROM {left} LIMIT 1").fetchone()):
                raise AssertionError(f"Non-Russian data changed: {table}")
        for table, language in ALLOWED.items():
            n = db.execute(f"SELECT count(*) FROM {ident(table)} WHERE {ident(language)}='ru'").fetchone()[0]
            print(f"{table}: {n} Russian rows")
            if n == 0 and table not in ("mechanisms_summary", "descriptions"):
                raise AssertionError(f"Missing Russian rows: {table}")
        if db.execute("PRAGMA main.integrity_check").fetchone() != ("ok",):
            raise AssertionError("Database integrity check failed")
    print(f"Verified all {len(tables)} original tables; only Russian localization rows differ.")


if __name__ == "__main__":
    verify(*sys.argv[1:])
