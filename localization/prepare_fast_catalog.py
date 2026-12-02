#!/usr/bin/env python3
"""Build a reference database on Linux from the verified original and explicit RU overlays."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAYS = (
    "apply_ru_substance_names.py",
    "apply_ru_reference.py",
    "apply_ru_class_mechanisms.py",
    "apply_ru_individual_mechanisms.py",
)


def prepare(original, output):
    original, output = Path(original), Path(output)
    if original.resolve() == output.resolve():
        raise ValueError("Original and translated database must be separate")
    expected = json.loads((ROOT / "Piru/Data/manifest.json").read_text())["sqlite_sha256"]
    if hashlib.sha256(original.read_bytes()).hexdigest() != expected:
        raise ValueError("Upstream database checksum mismatch")
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(original, output)
    for script in OVERLAYS:
        subprocess.run([sys.executable, str(ROOT / "localization" / script), str(output)], check=True)
    subprocess.run([sys.executable, str(ROOT / "localization/verify_ru_overlay.py"), str(original), str(output)], check=True)


if __name__ == "__main__":
    prepare(*sys.argv[1:])
