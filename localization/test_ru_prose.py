import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from translate_ru_prose import apply, safe, MODEL, REVISION

class OverlayTests(unittest.TestCase):
    def test_numeric_and_identifier_guard(self):
        self.assertTrue(safe("5-HT2A receptor, 2.5 mg", "Рецептор 5-HT2A, 2,5 мг"))
        self.assertFalse(safe("5-HT2A receptor, 2.5 mg", "Рецептор 5-HT2A, 25 мг"))
        self.assertFalse(safe("5-HT2A receptor", "Рецептор 5-HT2B"))
    def test_source_rows_and_citations_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            dbpath=Path(tmp)/"test.sqlite"
            overlay=Path(tmp)/"overlay.json"
            with sqlite3.connect(dbpath) as db:
                db.executescript("""
                    CREATE TABLE descriptions(substance_id INTEGER, source_id INTEGER, text TEXT, language TEXT, machine_translated INTEGER, citation_id INTEGER, UNIQUE(substance_id,source_id,language));
                    CREATE TABLE mechanisms_summary(substance_id INTEGER, source_id INTEGER, summary TEXT, description TEXT, language TEXT, machine_translated INTEGER, citation_id INTEGER, UNIQUE(substance_id,source_id,language));
                    INSERT INTO descriptions VALUES(1,2,'A reference article','en',0,12);
                    INSERT INTO descriptions VALUES(1,3,'A second article','en',0,13);
                    INSERT INTO mechanisms_summary VALUES(1,2,'Receptor modulation','Reference mechanism','en',0,14);
                """)
            overlay.write_text(json.dumps({"model":MODEL,"revision":REVISION,"translations":{
                "A reference article":{"text":"Справочная статья","machine":1},
                "Receptor modulation":{"text":"Модуляция рецепторов","machine":1},
                "Reference mechanism":{"text":"Справочный механизм","machine":1}
            }}),encoding="utf-8")
            apply(dbpath,overlay)
            apply(dbpath,overlay)
            with sqlite3.connect(dbpath) as db:
                self.assertEqual(db.execute("SELECT text,citation_id FROM descriptions WHERE language='en' ORDER BY source_id").fetchall(),
                                 [("A reference article",12),("A second article",13)])
                self.assertEqual(db.execute("SELECT text,citation_id,machine_translated FROM descriptions WHERE language='ru'").fetchall(),
                                 [("Справочная статья",12,1)])
                self.assertIn("Машинный перевод",db.execute("SELECT description FROM mechanisms_summary WHERE language='ru'").fetchone()[0])
if __name__=="__main__":
    unittest.main()
