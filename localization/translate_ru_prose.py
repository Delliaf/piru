#!/usr/bin/env python3
"""Offline source-keyed translation of bundled public reference text, never user data.

A missing or rejected translation keeps the original text. Machine translations
are visibly marked and are not clinical review. Original rows are never updated.
"""
import argparse
import collections
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).parent
MODEL = "Helsinki-NLP/opus-mt-en-ru"
REVISION = "d233a4e3d86c87375aaa69b518dbf4435a8b0c97"
MARK = "Машинный перевод. Сверяйте медицинские сведения с оригиналом."
DIGITS = re.compile(r"\d+(?:[.,]\d+)?")
URLS = re.compile(r"https?://[^\s<>]+")
IDENTIFIERS = re.compile(r"(?<![A-Za-z0-9])(?:[A-Z]{2,}[A-Za-z]*\d+[A-Za-z0-9-]*|\d+-HT\d+[A-Z]?)(?![A-Za-z0-9])")
TABLES = {
    "descriptions": ("text",),
    "mechanisms_summary": ("summary","description"),
}

def safe(source, result):
    if not result or not re.search(r"[А-Яа-яЁё]", result):
        return False
    def numbers(s):
        return collections.Counter(x.replace(",", ".") for x in DIGITS.findall(s))
    return (numbers(source) == numbers(result)
            and collections.Counter(URLS.findall(source)) == collections.Counter(URLS.findall(result))
            and collections.Counter(IDENTIFIERS.findall(source)) == collections.Counter(IDENTIFIERS.findall(result))
            and len(result) >= max(2, len(source) * 0.30)
            and len(result) <= max(100, len(source) * 4))

def inputs(db):
    result = set()
    for table, columns in TABLES.items():
        for col in columns:
            result.update(x[0] for x in db.execute(
                f"SELECT DISTINCT {col} FROM {table} WHERE language IN ('en','und') "
                f"AND {col} IS NOT NULL AND trim({col}) != ''"))
    return result

def generate(database, output, cache):
    import ctranslate2
    from transformers import MarianTokenizer
    from huggingface_hub import snapshot_download
    from ctranslate2.converters import TransformersConverter
    import os
    local = snapshot_download(MODEL, revision=REVISION, allow_patterns=[
        "config.json", "pytorch_model.bin", "source.spm", "target.spm", "vocab.json", "tokenizer_config.json"])
    tokenizer = MarianTokenizer.from_pretrained(local)
    model = cache / "ct2-en-ru"
    if not (model / "model.bin").exists():
        TransformersConverter(local).convert(str(model), quantization="int8", force=True)
    translator = ctranslate2.Translator(str(model), device="cpu", compute_type="int8",
                                         inter_threads=2, intra_threads=max(1,(os.cpu_count() or 2)//2))
    with sqlite3.connect(database) as db:
        source = inputs(db)
    manual = {}
    for entry in json.loads((ROOT / "ru_class_mechanisms.json").read_text(encoding="utf-8")):
        for col in ("summary","description"):
            manual[entry["source"][col]] = entry["ru"][col]
    ui = json.loads((ROOT / "ru_android.json").read_text(encoding="utf-8"))
    manual.update({k:v for k,v in ui.items() if k in source and re.search(r"[А-Яа-яЁё]", v)})
    result = {k: {"text":manual[k], "machine":0} for k in sorted(source) if k in manual}
    pending = sorted(source - result.keys(), key=lambda s: (len(s),s))
    parts = {}
    unique = set()
    for original in pending:
        chunks = [p for p in re.split(r"(?<=[.!?])\s+|\n+", original.strip()) if p]
        if not chunks or any(len(tokenizer.tokenize(p)) > 350 for p in chunks):
            continue
        parts[original] = chunks
        unique.update(chunks)
    translated = {}
    chunks = sorted(unique, key=lambda x:(len(x),x))
    for i in range(0,len(chunks),64):
        batch = chunks[i:i+64]
        tokens = [tokenizer.tokenize(s)+["</s>"] for s in batch]
        outputs = translator.translate_batch(tokens, beam_size=2, max_decoding_length=480,
                                             max_batch_size=2048, batch_type="tokens")
        for src, out in zip(batch,outputs):
            hyp = tokenizer.spm_target.decode_pieces([p for p in out.hypotheses[0] if p not in ("</s>","<pad>")]).strip()
            if safe(src,hyp):
                translated[src] = hyp
        if i % 1024 == 0:
            print(f"Reference translation chunks: {i}/{len(chunks)}",flush=True)
    for src, chunks in parts.items():
        if chunks and all(c in translated for c in chunks):
            text = " ".join(translated[c] for c in chunks)
            if safe(src,text):
                result[src] = {"text":text,"machine":1}
    output.write_text(json.dumps({"model":MODEL,"revision":REVISION,"source_count":len(source),"translations":result},
                                 ensure_ascii=False,sort_keys=True),encoding="utf-8")
    print(f"Reference prose coverage: {len(result)}/{len(source)} distinct strings; {len(source)-len(result)} remain in source language.",flush=True)

def apply(database, overlay):
    payload = json.loads(overlay.read_text(encoding="utf-8"))
    if payload.get("model") != MODEL or payload.get("revision") != REVISION:
        raise ValueError("Unexpected translation model identity")
    result = payload["translations"]
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        for table, cols in TABLES.items():
            query = f"SELECT substance_id,source_id,{','.join(cols)},citation_id FROM {table} WHERE language IN ('en','und') ORDER BY (language='en') DESC"
            count = 0
            seen = set()
            for row in db.execute(query).fetchall():
                sid,source,*content,citation = row
                identity=(sid,source)
                if identity in seen:
                    continue
                seen.add(identity)
                matches = [result.get(x) if x else {"text":x,"machine":0} for x in content]
                if not all(matches):
                    continue
                if any(x["machine"] and not safe(original,x["text"]) for original,x in zip(content,matches)):
                    continue
                machine = int(any(x["machine"] for x in matches))
                translated = [x["text"] for x in matches]
                if machine and table == "mechanisms_summary":
                    if len(translated)>1 and translated[1]:
                        translated[1] = MARK + "\n\n" + translated[1]
                    else:
                        translated[0] = translated[0] + " (машинный перевод)"
                placeholders = ",".join("?" for _ in cols)
                cur = db.execute(f"INSERT INTO {table}(substance_id,source_id,{','.join(cols)},language,machine_translated,citation_id) "
                                 f"VALUES (?,?,{placeholders},'ru',?,?) ON CONFLICT(substance_id,source_id,language) DO NOTHING",
                                 (sid,source,*translated,machine,citation))
                count += cur.rowcount
            total_ru = db.execute(f"SELECT count(*) FROM {table} WHERE language='ru'").fetchone()[0]
            print(f"{table}: added {count}; total Russian rows {total_ru}; {len(seen)} eligible source/substance pairs.")
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Translated database failed integrity check")

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode", choices=["generate","apply"])
    parser.add_argument("database", type=Path)
    parser.add_argument("overlay", type=Path)
    parser.add_argument("--cache",type=Path,default=Path(".ru-model-cache"))
    args=parser.parse_args()
    if args.mode=="generate":
        args.cache.mkdir(parents=True,exist_ok=True)
        generate(args.database,args.overlay,args.cache)
    else:
        apply(args.database,args.overlay)
