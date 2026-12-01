"""Pipeline harian: bersihkan transaksi, agregasi stok harian, terbitkan ramalan.

Dijalankan manual dengan `--apply`, atau otomatis lewat GitHub Actions.
Tanpa `--apply` skrip hanya melaporkan apa yang akan berubah.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
AKTIF = ("DISIAPKAN", "DIAMBIL")


def connect():
    """Buka koneksi ke TiDB memakai kredensial dari .env."""
    load_dotenv(ROOT / ".env")
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", 4000)),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        autocommit=False,
    )


def bersihkan_transaksi() -> None:
    """Jalankan wrangler 3.2 supaya lima CSV bersih ikut data terbaru."""
    print("[1/3] Wrangling transaksi")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "wrangle_transactions.py")],
                   check=True, cwd=ROOT)


def agregasi_stok(conn, hari: int) -> int:
    """Isi rekap_harian_stok untuk `hari` terakhir, lewati tanggal yang sudah ada."""
    with conn.cursor() as cur:
        cur.execute("SELECT MAX(tanggal) FROM rekap_harian_stok")
        terakhir = cur.fetchone()[0]
    mulai = (terakhir or date.today() - timedelta(days=1)) + timedelta(days=1)
    sampai = date.today() - timedelta(days=1)
    if hari:
        mulai = max(mulai, sampai - timedelta(days=hari - 1))
    if mulai > sampai:
        print(f"[2/3] Agregasi stok: tidak ada tanggal baru (terakhir {terakhir})")
        return 0

    sql = """
        INSERT INTO rekap_harian_stok (tanggal, id_alat, total_disewa, sisa_stok)
        SELECT %s, a.id_alat,
               COALESCE(SUM(CASE WHEN p.id_pesanan IS NOT NULL THEN ip.jumlah_sewa ELSE 0 END), 0),
               GREATEST(a.total_stok - COALESCE(SUM(CASE WHEN p.id_pesanan IS NOT NULL THEN ip.jumlah_sewa ELSE 0 END), 0), 0)
        FROM alat a
        LEFT JOIN item_pesanan ip ON ip.id_alat = a.id_alat
        LEFT JOIN pesanan p ON p.id_pesanan = ip.id_pesanan
             AND p.status_sewa IN (%s, %s)
             AND %s BETWEEN p.tanggal_ambil AND p.tanggal_kembali
        GROUP BY a.id_alat, a.total_stok
        ON DUPLICATE KEY UPDATE
          total_disewa = VALUES(total_disewa), sisa_stok = VALUES(sisa_stok)
    """
    total = 0
    with conn.cursor() as cur:
        t = mulai
        while t <= sampai:
            cur.execute(sql, (t, *AKTIF, t))
            total += cur.rowcount
            t += timedelta(days=1)
    print(f"[2/3] Agregasi stok: {total} baris untuk {mulai} s/d {sampai}")
    return total


def terbitkan_ramalan() -> None:
    """Kirim outputs/forecast.json ke tabel forecast_mingguan."""
    print("[3/3] Publikasi ramalan")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "publish_forecast.py"), "--apply"],
                   check=True, cwd=ROOT)


def main() -> None:
    p = argparse.ArgumentParser(description="Pipeline harian data Sabana")
    p.add_argument("--apply", action="store_true", help="tulis ke database dan CSV")
    p.add_argument("--hari-stok", type=int, default=2, help="jumlah hari agregasi stok (default 2)")
    p.add_argument("--tanpa-ramalan", action="store_true", help="lewati publikasi ramalan")
    args = p.parse_args()

    if not args.apply:
        print("DRY_RUN: langkah tulis tidak dijalankan")
        print("  - wrangling lima CSV (tulis ke data/cleaned/)")
        print(f"  - agregasi rekap_harian_stok {args.hari_stok} hari terakhir")
        print("  - publikasi outputs/forecast.json ke forecast_mingguan" if not args.tanpa_ramalan else "  - ramalan dilewati")
        return

    bersihkan_transaksi()
    conn = connect()
    try:
        agregasi_stok(conn, args.hari_stok)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    if not args.tanpa_ramalan:
        terbitkan_ramalan()
    print("SELESAI")


if __name__ == "__main__":
    main()
