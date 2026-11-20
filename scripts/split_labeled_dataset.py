"""Bagi dataset pencocokan nama alat dan chat sintetis menjadi train/test (Fitur 2.3).

Sumber: katalog 48 alat dari TiDB live, `data/raw/istilah_alat.csv` (frasa per alat),
dan `data/raw/chat_whatsapp_sintetis.jsonl`.
Keluaran: ground truth, train/test CSV, dan train/test JSONL.

Pembagian dilakukan per inti frasa, bukan per baris, supaya "sewa X" dan "X" tidak
terpisah ke dua sisi.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
from collections import defaultdict
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
PREFIX_SEWA = ("sewa ", "mau sewa ", "ready ", "ada ", "booking ")
KIND_LABEL = ("format_toko", "casual")


def load_catalog() -> dict[str, dict[str, str]]:
    load_dotenv(ROOT / ".env")
    conn = pymysql.connect(
        host=os.environ["DB_HOST"], port=int(os.environ.get("DB_PORT", 4000)),
        user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"], charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.id_alat, a.nama_alat, k.nama_kategori "
                "FROM alat a JOIN kategori k ON a.id_kategori = k.id_kategori "
                "ORDER BY a.id_alat"
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    assert len(rows) == 48, f"katalog live harus 48 alat, didapat {len(rows)}"
    return {r["id_alat"]: {"nama_alat": r["nama_alat"], "nama_kategori": r["nama_kategori"]} for r in rows}


def load_phrases(catalog: dict[str, dict[str, str]]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    with (ROOT / "data" / "raw" / "istilah_alat.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            grouped[row["id_alat"].strip()].append(row["frasa"].strip())
    assert set(grouped) == set(catalog), "id_alat di istilah_alat.csv tidak sama dengan katalog live"
    assert all(len(v) >= 5 for v in grouped.values()), "tiap alat butuh minimal 5 frasa"
    return dict(grouped)


def core_phrase(text: str) -> str:
    """Buang awalan kalimat sewa supaya 'sewa X' dan 'X' dihitung satu contoh."""
    t = " ".join(str(text).lower().split())
    changed = True
    while changed:
        changed = False
        for pref in PREFIX_SEWA:
            if t.startswith(pref):
                t = t[len(pref):]
                changed = True
    return t.strip()


def build_pairs(phrases: dict[str, list[str]], catalog: dict[str, dict[str, str]]) -> list[dict]:
    rng = random.Random(42)
    rows: list[dict] = []
    for id_alat in sorted(phrases):
        nama, kategori = catalog[id_alat]["nama_alat"], catalog[id_alat]["nama_kategori"]
        for phrase in phrases[id_alat]:
            for text, tipe in ((phrase, "nama_informal"),
                               (rng.choice(PREFIX_SEWA) + phrase, "kalimat_sewa")):
                rows.append({
                    "id_pasangan": len(rows) + 1,
                    "teks_mentah_chat": text,
                    "id_alat": id_alat,
                    "nama_alat_resmi": nama,
                    "kategori": kategori,
                    "tipe_variasi": tipe,
                })
    return rows


def split_pairs(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """80:20, stratified per alat, satu inti frasa utuh di satu sisi."""
    rng = random.Random(42)
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in rows:
        groups[(row["id_alat"], core_phrase(row["teks_mentah_chat"]))].append(row)

    by_alat: dict[str, set[str]] = defaultdict(set)
    for id_alat, core in groups:
        by_alat[id_alat].add(core)

    train, test = [], []
    for id_alat in sorted(by_alat):
        cores = sorted(by_alat[id_alat])
        rng.shuffle(cores)
        test_cores = set(cores[: round(len(cores) * 0.2)])
        for core in cores:
            target, label = (test, "test") if core in test_cores else (train, "train")
            for row in groups[(id_alat, core)]:
                target.append({**row, "split": label})
    train.sort(key=lambda r: r["id_pasangan"])
    test.sort(key=lambda r: r["id_pasangan"])
    return train, test


def split_chats(chats: list[dict], valid_names: set[str]) -> tuple[list[dict], list[dict]]:
    """80:20, stratified per (kind, paruh id): 375 chat pertama dan 375 kedua."""
    for c in chats:
        for item in c.get("order", {}).get("items", []):
            if item.get("catatan") == "tidak_ada":
                continue
            assert item["nama"] in valid_names, f"item di luar katalog live: {item['nama']} pada {c['id']}"

    rng = random.Random(42)
    strata: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for c in chats:
        paruh = "akbar" if int(str(c["id"]).split("-")[1]) <= 375 else "nopal"
        strata[(c["kind"], paruh)].append(c)

    train, test = [], []
    for key in sorted(strata):
        group = strata[key]
        idx = list(range(len(group)))
        rng.shuffle(idx)
        chosen = set(idx[: round(len(group) * 0.2)])
        for i, chat in enumerate(group):
            (test if i in chosen else train).append(chat)
    train.sort(key=lambda c: int(str(c["id"]).split("-")[1]))
    test.sort(key=lambda c: int(str(c["id"]).split("-")[1]))
    return train, test


def audit(pairs: list[dict], train: list[dict], test: list[dict],
          chat_train: list[dict], chat_test: list[dict], valid_names: set[str]) -> None:
    assert len(pairs) == 864 and len(train) + len(test) == 864
    assert len(chat_train) == 600 and len(chat_test) == 150
    assert not ({c["id"] for c in chat_train} & {c["id"] for c in chat_test})
    assert not ({c["text"] for c in chat_train} & {c["text"] for c in chat_test})
    assert not ({r["teks_mentah_chat"] for r in train} & {r["teks_mentah_chat"] for r in test})

    tr_core = {(r["id_alat"], core_phrase(r["teks_mentah_chat"])) for r in train}
    te_core = {(r["id_alat"], core_phrase(r["teks_mentah_chat"])) for r in test}
    assert not (tr_core & te_core), "inti frasa yang sama muncul di train dan test"
    assert len({r["id_alat"] for r in train}) == 48
    assert len({r["id_alat"] for r in test}) == 48

    tools_in_chat = {
        item["nama"]
        for c in chat_train
        for item in c.get("order", {}).get("items", [])
        if item.get("catatan") != "tidak_ada"
    }
    assert tools_in_chat == valid_names, "tidak semua 48 alat hadir di chat train"
    for c in chat_train + chat_test:
        assert c["kind"] in KIND_LABEL


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Split dataset berlabel Sabana (Fitur 2.3)")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "data" / "processed")
    out = ap.parse_args().out_dir
    out.mkdir(parents=True, exist_ok=True)

    catalog = load_catalog()
    valid_names = {v["nama_alat"] for v in catalog.values()}
    pairs = build_pairs(load_phrases(catalog), catalog)
    train, test = split_pairs(pairs)

    raw = ROOT / "data" / "raw" / "chat_whatsapp_sintetis.jsonl"
    chats = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines() if line.strip()]
    chat_train, chat_test = split_chats(chats, valid_names)

    audit(pairs, train, test, chat_train, chat_test, valid_names)

    cols = ["id_pasangan", "teks_mentah_chat", "id_alat", "nama_alat_resmi", "kategori", "tipe_variasi"]
    write_csv(out / "dataset_ground_truth_chat_sabana.csv", pairs, cols)
    write_csv(out / "dataset_chat_train.csv", train, cols + ["split"])
    write_csv(out / "dataset_chat_test.csv", test, cols + ["split"])
    write_jsonl(out / "chat_whatsapp_train.jsonl", chat_train)
    write_jsonl(out / "chat_whatsapp_test.jsonl", chat_test)

    print(f"Pasangan: total={len(pairs)}, train={len(train)}, test={len(test)}, inti nyebrang=0")
    print(f"Chat: train={len(chat_train)}, test={len(chat_test)}")


if __name__ == "__main__":
    main()
