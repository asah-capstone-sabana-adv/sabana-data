"""Pipeline Data Gathering, Assessing, dan Cleaning dari TiDB Live (Sub-fitur 3.2).

Menarik data transaksi historis secara read-only dari TiDB sabana_db
(tanggal_ambil <= 2026-11-16 agar pesanan pengajuan/uji masa depan terpisah),
menjalankan audit kualitas data (missing values, duplikasi, rentang tanggal,
foreign key, rekonsiliasi subtotal, nilai enum), menstandarkan format, dan
mengekspor 5 berkas CSV bersih ke data/cleaned/.
"""

from __future__ import annotations

import argparse
import re
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_CUTOFF = "2026-11-16"

VALID_STATUS_SEWA = {"DIAJUKAN", "DISIAPKAN", "DIAMBIL", "DIKEMBALIKAN", "BATAL"}
VALID_SUMBER_PESANAN = {"KATALOG_ONLINE", "CHAT_AI", "OFFLINE_WALKIN"}
VALID_METODE_BAYAR = {"TUNAI", "QRIS", "TRANSFER"}
VALID_JENIS_IDENTITAS = {"KTP", "SIM", "KTM", "KARTU_PELAJAR"}
VALID_STATUS_TITIP = {"DITAHAN", "DIKEMBALIKAN"}
VALID_JENIS_PENGELUARAN = {"LAUNDRY", "PERBAIKAN", "PEMBELIAN_ALAT", "OPERASIONAL", "LAINNYA"}


def connect_tidb() -> pymysql.connections.Connection:
    load_dotenv(ROOT / ".env")
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", 4000)),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def gather_from_tidb() -> dict[str, pd.DataFrame]:
    """Tarik data katalog dan 5 tabel transaksi historis secara read-only."""
    conn = connect_tidb()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.id_alat, a.nama_alat, k.nama_kategori AS kategori "
                "FROM alat a JOIN kategori k ON a.id_kategori = k.id_kategori "
                "ORDER BY a.id_alat"
            )
            df_alat = pd.DataFrame(cur.fetchall())

            cur.execute(
                "SELECT id_pelanggan, nama_pelanggan, no_whatsapp, asal_wilayah "
                "FROM pelanggan WHERE id_pelanggan <= 'CUST-0400' ORDER BY id_pelanggan"
            )
            df_pelanggan = pd.DataFrame(cur.fetchall())

            cur.execute(
                "SELECT p.id_pesanan, p.id_pelanggan, pl.nama_pelanggan, pl.asal_wilayah, "
                "p.sumber_pesanan, p.tanggal_booking, p.tanggal_ambil, p.tanggal_kembali, "
                "p.total_biaya, p.metode_bayar, p.status_sewa, p.catatan "
                "FROM pesanan p JOIN pelanggan pl ON p.id_pelanggan = pl.id_pelanggan "
                "WHERE p.tanggal_ambil <= %s "
                "ORDER BY p.tanggal_ambil, p.id_pesanan",
                (HISTORICAL_CUTOFF,),
            )
            df_pesanan = pd.DataFrame(cur.fetchall())

            cur.execute(
                "SELECT ip.id_item, ip.id_pesanan, ip.id_alat, a.nama_alat, k.nama_kategori AS kategori, "
                "ip.jumlah_sewa, ip.ukuran, ip.subtotal, ip.jumlah_kotor, ip.jumlah_rusak, ip.catatan "
                "FROM item_pesanan ip "
                "JOIN pesanan p ON ip.id_pesanan = p.id_pesanan "
                "JOIN alat a ON ip.id_alat = a.id_alat "
                "JOIN kategori k ON a.id_kategori = k.id_kategori "
                "WHERE p.tanggal_ambil <= %s "
                "ORDER BY ip.id_item",
                (HISTORICAL_CUTOFF,),
            )
            df_item = pd.DataFrame(cur.fetchall())

            cur.execute(
                "SELECT j.id_jaminan, j.id_pesanan, j.jenis_identitas, j.status_titip, j.catatan_verifikasi "
                "FROM jaminan j JOIN pesanan p ON j.id_pesanan = p.id_pesanan "
                "WHERE p.tanggal_ambil <= %s "
                "ORDER BY j.id_jaminan",
                (HISTORICAL_CUTOFF,),
            )
            df_jaminan = pd.DataFrame(cur.fetchall())

            cur.execute(
                "SELECT id_pengeluaran, tanggal, jenis, id_alat, nominal, keterangan "
                "FROM pengeluaran ORDER BY tanggal, id_pengeluaran"
            )
            df_pengeluaran = pd.DataFrame(cur.fetchall())
    finally:
        conn.close()

    return {
        "alat": df_alat,
        "pelanggan": df_pelanggan,
        "pesanan": df_pesanan,
        "item_pesanan": df_item,
        "jaminan": df_jaminan,
        "pengeluaran": df_pengeluaran,
    }


def assess_data(raw: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Jalankan seluruh pemeriksaan kualitas data dan integritas relasional."""
    df_alat = raw["alat"]
    df_pelanggan = raw["pelanggan"]
    df_pesanan = raw["pesanan"]
    df_item = raw["item_pesanan"]
    df_jaminan = raw["jaminan"]
    df_pengeluaran = raw["pengeluaran"]

    print("=== 1. DATA ASSESSING (TIDB LIVE HISTORIS) ===")
    missing_report: dict[str, dict[str, int]] = {}
    pk_map = {
        "pelanggan": "id_pelanggan",
        "pesanan": "id_pesanan",
        "item_pesanan": "id_item",
        "jaminan": "id_jaminan",
        "pengeluaran": "id_pengeluaran",
    }
    optional_nullable = {
        "pesanan": {"catatan"},
        "item_pesanan": {"catatan"},
        "pengeluaran": {"id_alat", "keterangan"},
        "jaminan": {"catatan_verifikasi"},
    }

    for name, pk in pk_map.items():
        df = raw[name]
        null_counts = {col: int(cnt) for col, cnt in df.isnull().sum().items() if cnt > 0}
        missing_report[name] = null_counts
        disallowed_nulls = {
            c: n for c, n in null_counts.items() if c not in optional_nullable.get(name, set())
        }
        assert not disallowed_nulls, f"Missing values pada kolom wajib {name}: {disallowed_nulls}"
        dup_pk = int(df[pk].duplicated().sum())
        assert dup_pk == 0, f"Duplikasi primary key pada {name}: {dup_pk}"
        print(f"  [{name:<13}] baris={len(df):>5} | dup_pk={dup_pk} | nulls_opsional={null_counts}")

    # Rentang tanggal sewa
    ambil_dt = pd.to_datetime(df_pesanan["tanggal_ambil"])
    kembali_dt = pd.to_datetime(df_pesanan["tanggal_kembali"])
    invalid_dates = int((kembali_dt < ambil_dt).sum())
    assert invalid_dates == 0, f"Tanggal kembali lebih awal dari tanggal ambil: {invalid_dates}"

    # Integritas referensial
    cust_ids = set(df_pelanggan["id_pelanggan"])
    order_ids = set(df_pesanan["id_pesanan"])
    alat_ids = set(df_alat["id_alat"])

    orphan_cust = int((~df_pesanan["id_pelanggan"].isin(cust_ids)).sum())
    orphan_order_item = int((~df_item["id_pesanan"].isin(order_ids)).sum())
    orphan_alat_item = int((~df_item["id_alat"].isin(alat_ids)).sum())
    orphan_order_jaminan = int((~df_jaminan["id_pesanan"].isin(order_ids)).sum())
    non_null_exp_alat = df_pengeluaran["id_alat"].dropna()
    orphan_alat_exp = int((~non_null_exp_alat.isin(alat_ids)).sum())

    assert orphan_cust == 0, f"Orphan pelanggan pada pesanan: {orphan_cust}"
    assert orphan_order_item == 0, f"Orphan pesanan pada item_pesanan: {orphan_order_item}"
    assert orphan_alat_item == 0, f"Orphan alat pada item_pesanan: {orphan_alat_item}"
    assert orphan_order_jaminan == 0, f"Orphan pesanan pada jaminan: {orphan_order_jaminan}"
    assert orphan_alat_exp == 0, f"Orphan alat pada pengeluaran: {orphan_alat_exp}"

    # Rekonsiliasi finansial pesanan vs item_pesanan
    calc_sub = df_item.groupby("id_pesanan")["subtotal"].sum().astype(float).round(2)
    pesanan_tot = df_pesanan.set_index("id_pesanan")["total_biaya"].astype(float).round(2)
    diff_series = np.abs(pesanan_tot - pesanan_tot.index.map(calc_sub).fillna(0.0))
    diff_count = int((diff_series > 0.01).sum())
    assert diff_count == 0, f"Selisih total_biaya vs SUM(subtotal): {diff_count} kasus"

    # Validasi enum dan nilai non-negatif
    assert set(df_pesanan["status_sewa"]).issubset(VALID_STATUS_SEWA)
    assert set(df_pesanan["sumber_pesanan"]).issubset(VALID_SUMBER_PESANAN)
    assert set(df_pesanan["metode_bayar"]).issubset(VALID_METODE_BAYAR)
    assert set(df_jaminan["jenis_identitas"]).issubset(VALID_JENIS_IDENTITAS)
    assert set(df_jaminan["status_titip"]).issubset(VALID_STATUS_TITIP)
    assert set(df_pengeluaran["jenis"]).issubset(VALID_JENIS_PENGELUARAN)

    assert (df_pesanan["total_biaya"].astype(float) >= 0).all()
    assert (df_item["subtotal"].astype(float) >= 0).all()
    assert (df_item["jumlah_sewa"].astype(int) > 0).all()
    assert (df_pengeluaran["nominal"].astype(float) >= 0).all()

    print(
        "  [Integritas  ] anomali_tanggal=0 | orphan_fk=0 | selisih_total_biaya=0 | "
        f"enum_pengeluaran={len(set(df_pengeluaran['jenis']))}/5"
    )
    return {
        "missing_report": missing_report,
        "invalid_dates": invalid_dates,
        "orphan_total": 0,
        "diff_total_biaya": diff_count,
    }


def clean_data(raw: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Standarisasi tipe data, teks, format tanggal ISO 8601, dan label sumber_data."""
    print("\n=== 2. DATA CLEANING & STANDARDISASI ===")

    df_pelanggan = raw["pelanggan"].copy()
    df_pelanggan["id_pelanggan"] = df_pelanggan["id_pelanggan"].astype(str).str.strip()
    df_pelanggan["nama_pelanggan"] = df_pelanggan["nama_pelanggan"].astype(str).str.strip()

    # Nomor WA di DB tersimpan tanpa awalan 0 (mis. 813...). Kembalikan ke format 08...
    wa_sebelum = df_pelanggan["no_whatsapp"].astype(str).str.strip()

    def _norm_wa(v: object) -> str:
        d = re.sub(r"\D", "", str(v))
        if d.startswith("62"):
            d = "0" + d[2:]
        elif d.startswith("8"):
            d = "0" + d
        return d

    df_pelanggan["no_whatsapp"] = wa_sebelum.map(_norm_wa)
    wa_diperbaiki = int((wa_sebelum != df_pelanggan["no_whatsapp"]).sum())
    df_pelanggan["asal_wilayah"] = df_pelanggan["asal_wilayah"].astype(str).str.strip()
    df_pelanggan["sumber_data"] = "sintetis"

    df_pesanan = raw["pesanan"].copy()
    if "catatan" in df_pesanan.columns and df_pesanan["catatan"].isnull().all():
        df_pesanan = df_pesanan.drop(columns=["catatan"])
    df_pesanan["id_pesanan"] = df_pesanan["id_pesanan"].astype(str).str.strip()
    df_pesanan["id_pelanggan"] = df_pesanan["id_pelanggan"].astype(str).str.strip()
    df_pesanan["nama_pelanggan"] = df_pesanan["nama_pelanggan"].astype(str).str.strip()
    df_pesanan["asal_wilayah"] = df_pesanan["asal_wilayah"].astype(str).str.strip()
    df_pesanan["sumber_pesanan"] = df_pesanan["sumber_pesanan"].astype(str).str.strip()
    df_pesanan["metode_bayar"] = df_pesanan["metode_bayar"].astype(str).str.strip()
    df_pesanan["status_sewa"] = df_pesanan["status_sewa"].astype(str).str.strip()
    df_pesanan["tanggal_booking"] = pd.to_datetime(df_pesanan["tanggal_booking"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    ambil_dt = pd.to_datetime(df_pesanan["tanggal_ambil"])
    kembali_dt = pd.to_datetime(df_pesanan["tanggal_kembali"])
    df_pesanan["durasi_hari"] = (kembali_dt - ambil_dt).dt.days + 1
    df_pesanan["tanggal_ambil"] = ambil_dt.dt.strftime("%Y-%m-%d")
    df_pesanan["tanggal_kembali"] = kembali_dt.dt.strftime("%Y-%m-%d")
    df_pesanan["total_biaya"] = df_pesanan["total_biaya"].astype(float).round(2)
    df_pesanan["sumber_data"] = "sintetis"
    pesanan_cols = [
        "id_pesanan", "id_pelanggan", "nama_pelanggan", "asal_wilayah", "sumber_pesanan",
        "tanggal_booking", "tanggal_ambil", "tanggal_kembali", "durasi_hari",
        "total_biaya", "metode_bayar", "status_sewa", "sumber_data",
    ]
    df_pesanan = df_pesanan[pesanan_cols]

    df_item = raw["item_pesanan"].copy()
    if "catatan" in df_item.columns and df_item["catatan"].isnull().all():
        df_item = df_item.drop(columns=["catatan"])
    df_item["id_item"] = df_item["id_item"].astype(int)
    df_item["id_pesanan"] = df_item["id_pesanan"].astype(str).str.strip()
    df_item["id_alat"] = df_item["id_alat"].astype(str).str.strip()
    df_item["nama_alat"] = df_item["nama_alat"].astype(str).str.strip()
    df_item["kategori"] = df_item["kategori"].astype(str).str.strip()
    df_item["jumlah_sewa"] = df_item["jumlah_sewa"].astype(int)
    ukuran_kosong = int(df_item["ukuran"].isna().sum() + (df_item["ukuran"].astype(str).str.strip() == "").sum())
    df_item["ukuran"] = df_item["ukuran"].fillna("ALL").astype(str).str.strip().replace("", "ALL")
    df_item["subtotal"] = df_item["subtotal"].astype(float).round(2)
    df_item["jumlah_kotor"] = df_item["jumlah_kotor"].astype(int)
    df_item["jumlah_rusak"] = df_item["jumlah_rusak"].astype(int)
    df_item["sumber_data"] = "sintetis"
    item_cols = [
        "id_item", "id_pesanan", "id_alat", "nama_alat", "kategori",
        "jumlah_sewa", "ukuran", "subtotal", "jumlah_kotor", "jumlah_rusak", "sumber_data",
    ]
    df_item = df_item[item_cols]

    df_jaminan = raw["jaminan"].copy()
    df_jaminan["id_jaminan"] = df_jaminan["id_jaminan"].astype(int)
    df_jaminan["id_pesanan"] = df_jaminan["id_pesanan"].astype(str).str.strip()
    df_jaminan["jenis_identitas"] = df_jaminan["jenis_identitas"].astype(str).str.strip()
    df_jaminan["status_titip"] = df_jaminan["status_titip"].astype(str).str.strip()
    df_jaminan["catatan_verifikasi"] = df_jaminan["catatan_verifikasi"].fillna("").astype(str).str.strip()
    df_jaminan["sumber_data"] = "sintetis"

    df_pengeluaran = raw["pengeluaran"].copy()
    df_pengeluaran["id_pengeluaran"] = df_pengeluaran["id_pengeluaran"].astype(int)
    df_pengeluaran["tanggal"] = pd.to_datetime(df_pengeluaran["tanggal"]).dt.strftime("%Y-%m-%d")
    df_pengeluaran["jenis"] = df_pengeluaran["jenis"].astype(str).str.strip()
    df_pengeluaran["id_alat"] = df_pengeluaran["id_alat"].where(df_pengeluaran["id_alat"].notna(), "")
    df_pengeluaran["id_alat"] = df_pengeluaran["id_alat"].astype(str).str.strip()
    df_pengeluaran["nominal"] = df_pengeluaran["nominal"].astype(float).round(2)
    df_pengeluaran["keterangan"] = df_pengeluaran["keterangan"].fillna("").astype(str).str.strip()
    df_pengeluaran["sumber_data"] = "sintetis"

    varian_nama = int(df_item.groupby("id_alat")["nama_alat"].nunique().gt(1).sum())
    baris_ganda = int(sum(df.duplicated().sum() for df in raw.values()))
    tanggal_salah = int((pd.to_datetime(df_pesanan["tanggal_kembali"])
                         < pd.to_datetime(df_pesanan["tanggal_ambil"])).sum())
    laporan = pd.DataFrame([
        {"masalah": "Baris ganda", "ditemukan": baris_ganda, "diperbaiki": 0,
         "contoh": "tidak ada" if baris_ganda == 0 else "perlu tinjauan"},
        {"masalah": "Tanggal kembali lebih awal dari tanggal ambil", "ditemukan": tanggal_salah,
         "diperbaiki": 0, "contoh": "tidak ada" if tanggal_salah == 0 else "perlu tinjauan"},
        {"masalah": "Nomor WhatsApp tanpa awalan 0", "ditemukan": wa_diperbaiki,
         "diperbaiki": wa_diperbaiki,
         "contoh": f'{wa_sebelum[wa_sebelum != df_pelanggan["no_whatsapp"]].head(1).iloc[0]} -> '
                   f'{df_pelanggan["no_whatsapp"][wa_sebelum != df_pelanggan["no_whatsapp"]].head(1).iloc[0]}'
         if wa_diperbaiki else "-"},
        {"masalah": "Ukuran item kosong", "ditemukan": ukuran_kosong,
         "diperbaiki": ukuran_kosong, "contoh": "kosong -> ALL" if ukuran_kosong else "-"},
        {"masalah": "Nama alat beda ejaan per id_alat", "ditemukan": varian_nama,
         "diperbaiki": 0, "contoh": "nama ditarik dari katalog lewat id_alat" if varian_nama == 0 else "perlu tinjauan"},
    ])

    cleaned = {
        "laporan_cleaning.csv": laporan,
        "clean_transaksi_pelanggan.csv": df_pelanggan,
        "clean_transaksi_pesanan.csv": df_pesanan,
        "clean_transaksi_item_pesanan.csv": df_item,
        "clean_transaksi_jaminan.csv": df_jaminan,
        "clean_transaksi_pengeluaran.csv": df_pengeluaran,
    }
    for fname, cdf in cleaned.items():
        print(f"  [Clean] {fname:<34}: {len(cdf):>5} baris, {cdf.shape[1]:>2} kolom")
    return cleaned, laporan


def run_pipeline(out_dir: Path) -> dict[str, pd.DataFrame]:
    raw = gather_from_tidb()
    assess_data(raw)
    cleaned, _ = clean_data(raw)
    out_dir.mkdir(parents=True, exist_ok=True)
    for fname, cdf in cleaned.items():
        cdf.to_csv(out_dir / fname, index=False, encoding="utf-8")
    omset_non_batal = cleaned["clean_transaksi_pesanan.csv"].loc[
        cleaned["clean_transaksi_pesanan.csv"]["status_sewa"] != "BATAL", "total_biaya"
    ].sum()
    print(f"\nEkspor selesai ke {out_dir} | omset_non_batal=Rp {omset_non_batal:,.0f}")
    return cleaned


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline wrangling transaksi Sabana dari TiDB live")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "data" / "cleaned",
        help="Direktori keluaran CSV bersih",
    )
    args = parser.parse_args()
    run_pipeline(args.out_dir)


if __name__ == "__main__":
    main()
