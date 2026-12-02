#!/usr/bin/env python3
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
import repack_official_ui as r


class OfficialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.p = Path(self.temp.name)
        self.db = self.p / "test.sqlite"
        with sqlite3.connect(self.db) as db:
            db.execute("CREATE TABLE t(id INTEGER)")
            db.execute("INSERT INTO t VALUES (1)")
        self.catalog = self.p / "source.json"
        self.catalog.write_text(json.dumps({"strings": {"Hello %@": {}, "Settings": {}}}))
        self.mapping = self.p / "ru.json"
        self.mapping.write_text(json.dumps({"Hello %@": "Привет %@", "Settings": "Настройки", "Extra": "Дополнительно"}))
        self.base = self.p / "official.apk"
        self.out = self.p / "out.apk"
        self.files = {
            r.DB: self.db.read_bytes(),
            r.PREFIX+"fr.lproj/Localizable.strings": b'"Settings" = "Reglages";\n',
            r.PREFIX+"base.lproj/Localizable.strings": b'"generated" = "preserved";\n',
            "AndroidManifest.xml": b"manifest",
            "classes.dex": b"dex",
            "lib/arm64-v8a/libPiru.so": b"native",
            "META-INF/CERT.RSA": b"old signature",
            "META-INF/CERT.SF": b"old signature",
            "META-INF/services/example": b"keep",
        }

    def tearDown(self):
        self.temp.cleanup()

    def pack(self):
        with zipfile.ZipFile(self.base,"w") as z:
            for n,v in self.files.items():
                z.writestr(n,v)

    def run_repack(self, **kw):
        self.pack()
        return r.repackage(self.base,self.out,self.catalog,self.mapping,self.p/"evidence.json",
                           self.p/"original.sqlite",expected_apk=kw.get("apk",r.sha(self.base.read_bytes())),
                           expected_db=kw.get("db",r.sha(self.db.read_bytes())))

    def test_ui_only(self):
        self.run_repack()
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.read(r.DB),self.files[r.DB])
            self.assertEqual(z.read("classes.dex"),self.files["classes.dex"])
            self.assertEqual(z.read("lib/arm64-v8a/libPiru.so"),self.files["lib/arm64-v8a/libPiru.so"])
            self.assertEqual(z.read(r.PREFIX+"fr.lproj/Localizable.strings"),self.files[r.PREFIX+"fr.lproj/Localizable.strings"])
            self.assertEqual(z.read("META-INF/services/example"),b"keep")
            self.assertNotIn("META-INF/CERT.RSA",z.namelist())
            self.assertIn("Настройки",z.read(r.PREFIX+"ru.lproj/Localizable.strings").decode())
            self.assertEqual(z.read(r.PREFIX+"ru.lproj/Localizable.strings"),z.read(r.PREFIX+"en.lproj/Localizable.strings"))
            self.assertIn(b'"generated" = "preserved";',z.read(r.PREFIX+"ru.lproj/Localizable.strings"))
    def test_bad_apk_hash(self):
        with self.assertRaisesRegex(ValueError,"APK SHA"):
            self.run_repack(apk="0"*64)
    def test_bad_database_hash(self):
        with self.assertRaisesRegex(ValueError,"database does not match"):
            self.run_repack(db="0"*64)
    def test_missing_localization_layout(self):
        del self.files[r.PREFIX+"fr.lproj/Localizable.strings"]
        del self.files[r.PREFIX+"base.lproj/Localizable.strings"]
        with self.assertRaisesRegex(ValueError,"No Skip"):
            self.run_repack()
    def test_placeholder(self):
        self.mapping.write_text(json.dumps({"Hello %@":"Привет","Settings":"Настройки"}))
        with self.assertRaisesRegex(ValueError,"format arguments"):
            self.run_repack()
    def test_missing_key(self):
        self.mapping.write_text(json.dumps({"Settings":"Настройки"}))
        with self.assertRaisesRegex(ValueError,"Missing official UI"):
            self.run_repack()


if __name__ == "__main__":
    unittest.main()
