"""Bikin beberapa tanggal benar-benar penuh lewat pesanan DIAJUKAN.

Bukan mengubah flag stok: menambah pesanan nyata sampai unit habis untuk
item + tanggal tertentu, supaya chat "masih ada?" punya jawaban yang benar.

Pemakaian (di Elysia, pakai venv repo):
    python scripts/seed_soldout.py                 # dry-run + rollback
    python scripts/seed_soldout.py --apply         # commit
    python scripts/seed_soldout.py --apply --json  # ringkasan JSON saja
"""
import argparse
import json
import os
import random
from datetime import date, datetime, timedelta
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
RNG = random.Random(20261118)

# item stok kecil, tanggal target di Desember 2026 (di luar pesanan yang sudah ada)
RENCANA = [
    ("TND-07", date(2026, 12, 5)),
    ("TND-03", date(2026, 12, 12)),
    ("MSK-07", date(2026, 12, 13)),
    ("FNT-01", date(2026, 12, 19)),
]


def koneksi():
    return pymysql.connect(host=os.environ["DB_HOST"], port=int(os.environ.get("DB_PORT", 4000)),
                           user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
                           database=os.environ["DB_NAME"], charset="utf8mb4",
                           autocommit=False, cursorclass=pymysql.cursors.DictCursor)


def terpakai(cur, id_alat, tgl):
    cur.execute("""SELECT COALESCE(SUM(ip.jumlah_sewa),0) n
                   FROM item_pesanan ip JOIN pesanan p ON p.id_pesanan = ip.id_pesanan
                   WHERE ip.id_alat=%s AND p.status_sewa IN ('DIAJUKAN','DISIAPKAN','DIAMBIL')
                     AND %s BETWEEN p.tanggal_ambil AND p.tanggal_kembali""", (id_alat, tgl))
    return int(cur.fetchone()["n"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    conn = koneksi()
    hasil = []
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_alat, nama_alat, total_stok, harga_per_hari FROM alat")
            alat = {r["id_alat"]: r for r in cur.fetchall()}
            cur.execute("SELECT id_pelanggan FROM pelanggan ORDER BY id_pelanggan LIMIT 500")
            pelanggan = [r["id_pelanggan"] for r in cur.fetchall()]
            cur.execute("SELECT id_pesanan FROM pesanan WHERE id_pesanan LIKE 'ORD-2026%%' ORDER BY id_pesanan DESC LIMIT 1")
            row = cur.fetchone()
            urut = int(row["id_pesanan"].split("-")[-1]) + 1 if row else 1

            for id_alat, tgl in RENCANA:
                info = alat[id_alat]
                stok = int(info["total_stok"])
                sudah = terpakai(cur, id_alat, tgl)
                butuh = stok - sudah
                if butuh <= 0:
                    hasil.append({"alat": id_alat, "tanggal": tgl.isoformat(),
                                  "status": "sudah penuh", "terpakai": sudah, "stok": stok})
                    continue
                id_pesanan = f"ORD-{tgl:%Y%m}-{urut:04d}"
                urut += 1
                hari = 2
                total = float(info["harga_per_hari"]) * butuh * hari
                cur.execute("""INSERT INTO pesanan
                    (id_pesanan, id_pelanggan, sumber_pesanan, tanggal_booking,
                     tanggal_ambil, tanggal_kembali, total_biaya, metode_bayar, status_sewa)
                    VALUES (%s,%s,'CHAT_AI',NOW(),%s,%s,%s,'TUNAI','DIAJUKAN')""",
                    (id_pesanan, RNG.choice(pelanggan), tgl, tgl + timedelta(days=hari), total))
                cur.execute("""INSERT INTO item_pesanan
                    (id_pesanan, id_alat, jumlah_sewa, ukuran, subtotal)
                    VALUES (%s,%s,%s,'ALL',%s)""", (id_pesanan, id_alat, butuh, total))
                sisa = stok - terpakai(cur, id_alat, tgl)
                hasil.append({"alat": id_alat, "nama": info["nama_alat"], "tanggal": tgl.isoformat(),
                              "pesanan": id_pesanan, "disewa": butuh, "stok": stok, "sisa": sisa})

            if a.apply:
                conn.commit()
            else:
                conn.rollback()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    if a.json:
        print(json.dumps(hasil, ensure_ascii=False))
    else:
        mode = "APPLIED" if a.apply else "DRY-RUN (rollback)"
        print(mode)
        for h in hasil:
            print(" ", h)


if __name__ == "__main__":
    main()
