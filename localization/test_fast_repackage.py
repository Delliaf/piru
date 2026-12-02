#!/usr/bin/env python3
"""Synthetic APK resource replacement tests."""
import hashlib
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
import fast_repackage as f


class FastBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.old = self.root / "old.sqlite"
        self.new = self.root / "new.sqlite"
        for path, value in [(self.old, "old"), (self.new, "новый")]:
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE t(v TEXT)")
                db.execute("INSERT INTO t VALUES (?)", (value,))
        self.apk = self.root / "base.apk"
        self.out = self.root / "out.apk"
        self.files = {
            f.DB: self.old.read_bytes(),
            f.STAMP: hashlib.sha256(self.old.read_bytes()).hexdigest().encode(),
            f.RU: '"Hello %@" = "Привет %@";\n"Extra" = "Оставить";\n'.encode(),
            "AndroidManifest.xml": b"manifest",
            "classes.dex": b"dex bytes",
            "lib/arm64-v8a/libPiru.so": b"native bytes",
            "assets/other": b"untouched",
        }

    def tearDown(self):
        self.temp.cleanup()

    def baseline(self):
        with zipfile.ZipFile(self.apk, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, value in self.files.items():
                z.writestr(name, value)

    def test_db_only(self):
        self.baseline()
        f.repackage(self.apk, self.out, self.new)
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.read(f.DB), self.new.read_bytes())
            self.assertEqual(z.read(f.STAMP), f.sha(self.new.read_bytes()).encode())
            for name, value in self.files.items():
                if name not in {f.DB, f.STAMP}:
                    self.assertEqual(z.read(name), value)

    def test_ui_and_db(self):
        self.baseline()
        updated = 'Здравствуйте %@\n"цитата" \\'
        f.repackage(self.apk, self.out, self.new, {"Hello %@": "Привет %@"}, {"Hello %@": updated})
        with zipfile.ZipFile(self.out) as z:
            _, table = f.parse_strings(z.read(f.RU))
            self.assertEqual(table["Hello %@"][0], updated)
            self.assertEqual(table["Extra"][0], "Оставить")
            self.assertEqual(z.read("classes.dex"), self.files["classes.dex"])

    def test_wrong_stamp(self):
        self.files[f.STAMP] = b"bad"
        self.baseline()
        with self.assertRaisesRegex(ValueError, "identity"):
            f.repackage(self.apk, self.out, self.new)

    def test_missing_stamp(self):
        del self.files[f.STAMP]
        self.baseline()
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            f.repackage(self.apk, self.out, self.new)

    def test_ui_mismatch(self):
        self.baseline()
        with self.assertRaisesRegex(ValueError, "Baseline UI"):
            f.repackage(self.apk, self.out, self.new, {"Hello %@": "wrong"}, {"Hello %@": "новое"})

    def test_unsupported_strings(self):
        with self.assertRaises(ValueError):
            f.update_strings(b"not a strings file", {"a": "x"}, {"a": "y"})

    def test_signed_base(self):
        self.files["META-INF/CERT.RSA"] = b"signature"
        self.baseline()
        with self.assertRaisesRegex(ValueError, "unsigned"):
            f.repackage(self.apk, self.out, self.new)

    def test_corrupt_database(self):
        self.baseline()
        self.new.write_bytes(b"not sqlite")
        with self.assertRaises(sqlite3.DatabaseError):
            f.repackage(self.apk, self.out, self.new)


if __name__ == "__main__":
    unittest.main()
