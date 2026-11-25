"""Sub-fitur 5.1: Bangun dataset time-series mingguan untuk peramalan Sabana Adventure.

Mengambil transaksi sah non-batal dari basis data TiDB sabana_db
(batas historis tanggal_ambil <= 2026-11-16), menggabungkan ke grid
kalender mingguan penuh berbasis hari Senin (Senin-Minggu), lalu
menambahkan fitur kalender resmi, indikator puncak 17 Agustus, proporsi
pengambilan akhir pekan, dan rata-rata lama sewa. Minggu yang belum genap
tujuh hari (data berhenti di tengah minggu) tidak disertakan.
"""

from __future__ import annotations

import os
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pymysql
from dotenv import load_dotenv

HISTORICAL_CUTOFF = "2026-11-16"

# Kalender hari libur nasional & cuti bersama Indonesia (2024-2026)
HOLIDAYS: set[date] = {
    date(2024, 1, 1), date(2024, 2, 8), date(2024, 2, 9), date(2024, 2, 10),
    date(2024, 3, 11), date(2024, 3, 29), date(2024, 4, 8), date(2024, 4, 9),
    date(2024, 4, 10), date(2024, 4, 11), date(2024, 4, 12), date(2024, 5, 1),
    date(2024, 5, 9), date(2024, 5, 10), date(2024, 5, 23), date(2024, 5, 24),
    date(2024, 6, 1), date(2024, 6, 17), date(2024, 7, 7), date(2024, 8, 17),
    date(2024, 9, 16), date(2024, 12, 25), date(2024, 12, 26), date(2024, 12, 31),
    date(2025, 1, 1), date(2025, 1, 27), date(2025, 1, 28), date(2025, 1, 29),
    date(2025, 3, 29), date(2025, 3, 31), date(2025, 4, 1), date(2025, 4, 2),
    date(2025, 5, 1), date(2025, 5, 12), date(2025, 5, 29), date(2025, 6, 1),
    date(2025, 6, 7), date(2025, 6, 27), date(2025, 8, 17), date(2025, 9, 5),
    date(2025, 12, 25), date(2025, 12, 26), date(2025, 12, 31),
    date(2026, 1, 1), date(2026, 2, 16), date(2026, 2, 17), date(2026, 3, 20),
    date(2026, 3, 21), date(2026, 3, 22), date(2026, 4, 3), date(2026, 5, 1),
    date(2026, 5, 14), date(2026, 5, 27), date(2026, 6, 1), date(2026, 6, 16),
    date(2026, 7, 7), date(2026, 8, 17), date(2026, 8, 25), date(2026, 10, 19),
    date(2026, 10, 20),
}

CATEGORY_COL_MAP = {
    "Tenda": "unit_tenda",
    "Carrier & Tas": "unit_carrier",
    "Masak & Makan": "unit_alat_masak",
    "Alat Tidur": "unit_perlengkapan_tidur",
}


def get_connection(root_dir: Path) -> pymysql.connections.Connection:
    """Buka koneksi baca ke basis data TiDB sabana_db."""
    load_dotenv(root_dir / ".env")
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", 4000)),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def fetch_historical_records(conn: pymysql.connections.Connection) -> tuple[list[dict], list[dict]]:
    """Ambil pesanan sah yang tidak dibatalkan beserta rincian item hingga batas historis."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_pesanan, tanggal_ambil, tanggal_kembali, total_biaya, status_sewa
            FROM pesanan
            WHERE status_sewa IN ('DISIAPKAN', 'DIAMBIL', 'DIKEMBALIKAN')
              AND tanggal_ambil <= %s
            ORDER BY tanggal_ambil, id_pesanan
            """,
            (HISTORICAL_CUTOFF,),
        )
        orders = cur.fetchall()

        cur.execute(
            """
            SELECT ip.id_pesanan, ip.jumlah_sewa, k.nama_kategori
            FROM item_pesanan ip
            JOIN pesanan p ON ip.id_pesanan = p.id_pesanan
            JOIN alat a ON ip.id_alat = a.id_alat
            JOIN kategori k ON a.id_kategori = k.id_kategori
            WHERE p.status_sewa IN ('DISIAPKAN', 'DIAMBIL', 'DIKEMBALIKAN')
              AND p.tanggal_ambil <= %s
            ORDER BY ip.id_item
            """,
            (HISTORICAL_CUTOFF,),
        )
        items = cur.fetchall()

    return orders, items


def build_weekly_dataframe(orders: list[dict], items: list[dict]) -> pd.DataFrame:
    """Agregasi transaksi menjadi deret waktu mingguan utuh berbasis Senin."""
    weekly = defaultdict(
        lambda: {
            "target_total_transaksi": 0,
            "target_unit_alat_disewa": 0,
            "target_pendapatan_sewa": 0.0,
            "n_akhir_pekan": 0,
            "total_hari_sewa": 0,
            "unit_tenda": 0,
            "unit_carrier": 0,
            "unit_alat_masak": 0,
            "unit_perlengkapan_tidur": 0,
        }
    )

    items_by_order: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        items_by_order[item["id_pesanan"]].append(item)

    for order in orders:
        dt_ambil = order["tanggal_ambil"]
        if isinstance(dt_ambil, str):
            dt_ambil = date.fromisoformat(dt_ambil[:10])
        elif hasattr(dt_ambil, "date"):
            dt_ambil = dt_ambil.date()

        monday = dt_ambil - timedelta(days=dt_ambil.weekday())
        bucket = weekly[monday]
        bucket["target_total_transaksi"] += 1
        bucket["target_pendapatan_sewa"] += float(order["total_biaya"])
        if dt_ambil.weekday() >= 4:  # Jumat, Sabtu, Minggu
            bucket["n_akhir_pekan"] += 1

        dt_kembali = order.get("tanggal_kembali")
        if isinstance(dt_kembali, str):
            dt_kembali = date.fromisoformat(dt_kembali[:10])
        elif hasattr(dt_kembali, "date"):
            dt_kembali = dt_kembali.date()
        if dt_kembali is not None:
            bucket["total_hari_sewa"] += (dt_kembali - dt_ambil).days + 1

        for item in items_by_order[order["id_pesanan"]]:
            qty = int(item["jumlah_sewa"])
            bucket["target_unit_alat_disewa"] += qty
            col = CATEGORY_COL_MAP.get(item["nama_kategori"])
            if col is not None:
                bucket[col] += qty

    first_monday = min(weekly.keys())
    # Minggu terakhir hanya dipakai kalau tujuh harinya sudah lewat semua.
    # Data berhenti di tengah minggu membuat pekan itu terlihat anjlok.
    def _as_date(v):
        if isinstance(v, str):
            return date.fromisoformat(v[:10])
        if hasattr(v, "date"):
            return v.date()
        return v

    last_pickup = max(_as_date(o["tanggal_ambil"]) for o in orders)
    last_monday = max(weekly.keys())
    while last_monday + timedelta(days=6) > last_pickup:
        last_monday -= timedelta(weeks=1)

    rows = []
    cur_monday = first_monday
    week_idx = 1
    while cur_monday <= last_monday:
        stat = weekly[cur_monday]
        holiday_count = sum(1 for d in range(7) if (cur_monday + timedelta(days=d)) in HOLIDAYS)
        has_aug17 = int(
            any(
                (cur_monday + timedelta(days=d)).month == 8
                and (cur_monday + timedelta(days=d)).day == 17
                for d in range(7)
            )
        )
        rows.append(
            {
                "minggu_ke": week_idx,
                "tanggal_senin": cur_monday.isoformat(),
                "tahun": cur_monday.year,
                "bulan": cur_monday.month,
                "is_musim_pendakian": int(6 <= cur_monday.month <= 9),
                "jumlah_hari_libur": holiday_count,
                "is_minggu_17_agustus": has_aug17,
                "target_total_transaksi": stat["target_total_transaksi"],
                "target_unit_alat_disewa": stat["target_unit_alat_disewa"],
                "proporsi_akhir_pekan": round(
                    stat["n_akhir_pekan"] / stat["target_total_transaksi"], 4
                ) if stat["target_total_transaksi"] else 0.0,
                "rata_lama_sewa_hari": round(
                    stat["total_hari_sewa"] / stat["target_total_transaksi"], 2
                ) if stat["target_total_transaksi"] else 0.0,
                "target_pendapatan_sewa": round(stat["target_pendapatan_sewa"], 2),
                "unit_tenda": stat["unit_tenda"],
                "unit_carrier": stat["unit_carrier"],
                "unit_alat_masak": stat["unit_alat_masak"],
                "unit_perlengkapan_tidur": stat["unit_perlengkapan_tidur"],
                "sumber_data": "sintetis",
            }
        )
        cur_monday += timedelta(weeks=1)
        week_idx += 1

    return pd.DataFrame(rows)


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    out_path = root_dir / "data" / "processed" / "dataset_forecasting_mingguan_sabana.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    conn = get_connection(root_dir)
    try:
        orders, items = fetch_historical_records(conn)
    finally:
        conn.close()

    df = build_weekly_dataframe(orders, items)
    df.to_csv(out_path, index=False, encoding="utf-8")

    print(f"[saved] {out_path}")
    print(f"Jumlah minggu       : {len(df)}")
    print(f"Rentang tanggal     : {df['tanggal_senin'].iloc[0]} s/d {df['tanggal_senin'].iloc[-1]}")
    print(f"Total transaksi     : {df['target_total_transaksi'].sum():,}")
    print(f"Total unit disewa   : {df['target_unit_alat_disewa'].sum():,}")
    print(f"Total pendapatan    : Rp {df['target_pendapatan_sewa'].sum():,.2f}")


if __name__ == "__main__":
    main()
