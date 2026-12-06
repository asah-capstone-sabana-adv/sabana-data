# Rekap pengeluaran operasional Sabana dan selisihnya terhadap pendapatan sewa (sub-fitur 6.2).
#
# Sumber data:
#   --sumber csv  (bawaan) membaca data/cleaned/, tidak butuh koneksi basis data
#   --sumber db   membaca tabel pengeluaran, pesanan, item_pesanan, alat, kategori lewat .env
#
# Definisi yang dipakai (selaras notebook 02 rekap pendapatan):
#   - Pengeluaran dihitung dari tabel `pengeluaran` berdasarkan kolom `tanggal`.
#   - Pendapatan pembanding = total_biaya pesanan berstatus DIKEMBALIKAN, dikelompokkan
#     menurut `tanggal_ambil`. BATAL tidak dihitung.
#   - Batas historis 2026-11-16 berlaku untuk kedua sisi.
#   - Selisih pendapatan dikurangi pengeluaran disebut "laba operasional kotor": belum
#     dikurangi gaji pegawai, sewa tempat, pajak, dan penyusutan alat, karena biaya itu
#     tidak tercatat di tabel pengeluaran.

from __future__ import annotations

import argparse
import json
import os
import ssl
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "cleaned"
OUT_DIR = ROOT / "outputs"
WIB = timezone(timedelta(hours=7))

BATAS_HISTORIS = "2026-11-16"
JENIS = ["LAUNDRY", "PERBAIKAN", "PEMBELIAN_ALAT", "OPERASIONAL", "LAINNYA"]
# jenis yang melekat pada satu alat; OPERASIONAL dan LAINNYA adalah biaya toko umum
JENIS_PERAWATAN = ["LAUNDRY", "PERBAIKAN", "PEMBELIAN_ALAT"]


def muat_csv() -> dict[str, pd.DataFrame]:
    pengeluaran = pd.read_csv(CLEAN_DIR / "clean_transaksi_pengeluaran.csv", parse_dates=["tanggal"])
    pesanan = pd.read_csv(CLEAN_DIR / "clean_transaksi_pesanan.csv", parse_dates=["tanggal_ambil"])
    item = pd.read_csv(CLEAN_DIR / "clean_transaksi_item_pesanan.csv")
    alat = (
        item[["id_alat", "nama_alat", "kategori"]]
        .drop_duplicates("id_alat")
        .rename(columns={"kategori": "nama_kategori"})
    )
    return {
        "pengeluaran": pengeluaran[["id_pengeluaran", "tanggal", "jenis", "id_alat", "nominal", "keterangan"]],
        "pesanan": pesanan[["id_pesanan", "tanggal_ambil", "total_biaya", "status_sewa"]],
        "item": item[["id_item", "id_pesanan", "id_alat", "jumlah_sewa", "subtotal"]],
        "alat": alat,
    }


def muat_db() -> dict[str, pd.DataFrame]:
    import pymysql
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    # TiDB Cloud mewajibkan TLS (sslMode=REQUIRED, verifyServerCertificate=false).
    tls = None
    if os.environ.get("DB_SSL", "true").lower() != "false":
        tls = ssl.create_default_context()
        tls.check_hostname = False
        tls.verify_mode = ssl.CERT_NONE
    conn = pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", 4000)),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        ssl=tls,
        cursorclass=pymysql.cursors.DictCursor,
    )

    def ambil(sql: str) -> pd.DataFrame:
        with conn.cursor() as cur:
            cur.execute(sql)
            return pd.DataFrame(cur.fetchall())

    try:
        data = {
            "pengeluaran": ambil(
                "SELECT id_pengeluaran, tanggal, jenis, id_alat, nominal, keterangan FROM pengeluaran"
            ),
            "pesanan": ambil("SELECT id_pesanan, tanggal_ambil, total_biaya, status_sewa FROM pesanan"),
            "item": ambil("SELECT id_item, id_pesanan, id_alat, jumlah_sewa, subtotal FROM item_pesanan"),
            "alat": ambil(
                "SELECT a.id_alat, a.nama_alat, k.nama_kategori "
                "FROM alat a JOIN kategori k ON a.id_kategori = k.id_kategori"
            ),
        }
    finally:
        conn.close()
    data["pengeluaran"]["tanggal"] = pd.to_datetime(data["pengeluaran"]["tanggal"])
    data["pengeluaran"]["nominal"] = data["pengeluaran"]["nominal"].astype(float)
    data["pesanan"]["tanggal_ambil"] = pd.to_datetime(data["pesanan"]["tanggal_ambil"])
    data["pesanan"]["total_biaya"] = data["pesanan"]["total_biaya"].astype(float)
    data["item"]["subtotal"] = data["item"]["subtotal"].astype(float)
    return data


def periksa(data: dict[str, pd.DataFrame]) -> list[str]:
    """Pemeriksaan kualitas sebelum rekap. Mengembalikan daftar temuan; kosong berarti bersih."""
    p = data["pengeluaran"]
    temuan = []
    if p["id_pengeluaran"].duplicated().any():
        temuan.append(f"{int(p['id_pengeluaran'].duplicated().sum())} id_pengeluaran ganda")
    if p["nominal"].le(0).any():
        temuan.append(f"{int(p['nominal'].le(0).sum())} nominal nol atau negatif")
    if p["tanggal"].isna().any():
        temuan.append(f"{int(p['tanggal'].isna().sum())} tanggal kosong")
    jenis_asing = sorted(set(p["jenis"]) - set(JENIS))
    if jenis_asing:
        temuan.append(f"jenis di luar enum: {jenis_asing}")
    alat_asing = sorted(set(p["id_alat"].dropna()) - set(data["alat"]["id_alat"]))
    if alat_asing:
        temuan.append(f"id_alat tidak ada di katalog: {alat_asing}")
    perawatan_tanpa_alat = p[p["jenis"].isin(JENIS_PERAWATAN) & p["id_alat"].isna()]
    if len(perawatan_tanpa_alat):
        temuan.append(f"{len(perawatan_tanpa_alat)} biaya perawatan tanpa id_alat")
    for g in laundry_gabungan(p):
        temuan.append(
            f"{g['jumlah']} transaksi laundry '{g['keterangan']}' (Rp {g['total']:,.0f}) seluruhnya tercatat ke "
            f"{g['id_alat']}; biaya bersama ini membesarkan biaya perawatan alat tersebut"
        )
    return temuan


def laundry_gabungan(p: pd.DataFrame, minimal: int = 10) -> list[dict]:
    """Laundry yang keterangannya tidak menyebut kode alat tetapi selalu ditempel ke satu alat."""
    lau = p[(p["jenis"] == "LAUNDRY") & p["id_alat"].notna()]
    lau = lau[[str(a) not in str(k) for a, k in zip(lau["id_alat"], lau["keterangan"])]]
    hasil = []
    for ket, grup in lau.groupby("keterangan"):
        if len(grup) >= minimal and grup["id_alat"].nunique() == 1:
            hasil.append({"keterangan": ket, "id_alat": grup["id_alat"].iloc[0],
                          "jumlah": int(len(grup)), "total": float(grup["nominal"].sum())})
    return hasil


def rekap(data: dict[str, pd.DataFrame], batas: str = BATAS_HISTORIS) -> dict[str, object]:
    batas_ts = pd.Timestamp(batas)
    p = data["pengeluaran"]
    p = p[p["tanggal"] <= batas_ts].copy()
    p["bulan"] = p["tanggal"].dt.strftime("%Y-%m")

    pesanan = data["pesanan"]
    selesai = pesanan[(pesanan["status_sewa"] == "DIKEMBALIKAN") & (pesanan["tanggal_ambil"] <= batas_ts)].copy()
    selesai["bulan"] = selesai["tanggal_ambil"].dt.strftime("%Y-%m")

    total_pengeluaran = float(p["nominal"].sum())
    total_pendapatan = float(selesai["total_biaya"].sum())

    # 1. per jenis
    per_jenis = (
        p.groupby("jenis")["nominal"]
        .agg(jumlah_transaksi="count", total_pengeluaran="sum", rata_rata="mean", median="median",
             minimum="min", maksimum="max")
        .reindex(JENIS)
        .dropna(how="all")
        .reset_index()
    )
    per_jenis["jumlah_transaksi"] = per_jenis["jumlah_transaksi"].astype(int)
    per_jenis["rata_rata"] = per_jenis["rata_rata"].round(0)
    per_jenis["porsi_%"] = (per_jenis["total_pengeluaran"] / total_pengeluaran * 100).round(2)
    per_jenis["terikat_alat"] = per_jenis["jenis"].isin(JENIS_PERAWATAN).map({True: "ya", False: "tidak"})
    per_jenis = per_jenis.sort_values("total_pengeluaran", ascending=False).reset_index(drop=True)
    per_jenis["sumber_data"] = "sintetis"

    # 2. per bulan: pengeluaran per jenis berdampingan dengan pendapatan
    semua_bulan = sorted(set(p["bulan"]) | set(selesai["bulan"]))
    pivot = (
        p.pivot_table(index="bulan", columns="jenis", values="nominal", aggfunc="sum", fill_value=0.0)
        .reindex(index=semua_bulan, columns=JENIS, fill_value=0.0)
    )
    pivot.columns = [c.lower() for c in pivot.columns]
    bulanan = pivot.reset_index()
    bulanan.insert(1, "jumlah_transaksi", bulanan["bulan"].map(p.groupby("bulan").size()).fillna(0).astype(int))
    bulanan.insert(2, "total_pengeluaran", pivot.sum(axis=1).values)
    bulanan["pendapatan_sewa"] = bulanan["bulan"].map(selesai.groupby("bulan")["total_biaya"].sum()).fillna(0.0)
    bulanan["laba_operasional_kotor"] = bulanan["pendapatan_sewa"] - bulanan["total_pengeluaran"]
    bulanan["rasio_biaya_%"] = (
        (bulanan["total_pengeluaran"] / bulanan["pendapatan_sewa"].where(bulanan["pendapatan_sewa"] > 0) * 100)
        .round(2)
    )
    bulanan["sumber_data"] = "sintetis"

    # 3. per alat: hanya biaya yang melekat pada alat, dibandingkan pendapatan alat itu sendiri
    item_selesai = data["item"].merge(selesai[["id_pesanan"]], on="id_pesanan", how="inner")
    pendapatan_alat = item_selesai.groupby("id_alat").agg(
        unit_disewa=("jumlah_sewa", "sum"), pendapatan_sewa=("subtotal", "sum")
    )
    p_alat = p[p["id_alat"].notna()]
    biaya_alat = p_alat.pivot_table(index="id_alat", columns="jenis", values="nominal", aggfunc="sum", fill_value=0.0)
    biaya_alat = biaya_alat.reindex(columns=JENIS_PERAWATAN, fill_value=0.0)
    biaya_alat.columns = [f"biaya_{c.lower()}" for c in biaya_alat.columns]
    biaya_alat["jumlah_transaksi"] = p_alat.groupby("id_alat").size()
    biaya_alat["total_biaya_perawatan"] = biaya_alat[[f"biaya_{c.lower()}" for c in JENIS_PERAWATAN]].sum(axis=1)

    per_alat = (
        data["alat"].set_index("id_alat")
        .join(biaya_alat, how="left")
        .join(pendapatan_alat, how="left")
        .fillna({"jumlah_transaksi": 0, "total_biaya_perawatan": 0.0, "unit_disewa": 0, "pendapatan_sewa": 0.0,
                 **{f"biaya_{c.lower()}": 0.0 for c in JENIS_PERAWATAN}})
        .reset_index()
    )
    per_alat["jumlah_transaksi"] = per_alat["jumlah_transaksi"].astype(int)
    per_alat["unit_disewa"] = per_alat["unit_disewa"].astype(int)
    per_alat["rasio_perawatan_%"] = (
        per_alat["total_biaya_perawatan"] / per_alat["pendapatan_sewa"].where(per_alat["pendapatan_sewa"] > 0) * 100
    ).round(2)
    per_alat["biaya_per_unit_sewa"] = (
        per_alat["total_biaya_perawatan"] / per_alat["unit_disewa"].where(per_alat["unit_disewa"] > 0)
    ).round(0)
    per_alat = per_alat.sort_values("total_biaya_perawatan", ascending=False).reset_index(drop=True)
    per_alat["sumber_data"] = "sintetis"

    # 4. per kategori alat
    per_kategori = (
        per_alat.groupby("nama_kategori")
        .agg(jumlah_transaksi=("jumlah_transaksi", "sum"), total_biaya_perawatan=("total_biaya_perawatan", "sum"),
             pendapatan_sewa=("pendapatan_sewa", "sum"))
        .reset_index()
        .sort_values("total_biaya_perawatan", ascending=False)
        .reset_index(drop=True)
    )
    per_kategori["rasio_perawatan_%"] = (
        per_kategori["total_biaya_perawatan"] / per_kategori["pendapatan_sewa"] * 100
    ).round(2)
    per_kategori["sumber_data"] = "sintetis"

    # 5. ringkasan untuk backend dan dasbor
    bulan_lengkap = bulanan[bulanan["bulan"] < batas_ts.strftime("%Y-%m")]
    puncak = bulanan.loc[bulanan["total_pengeluaran"].idxmax()]
    # bulan berjalan pada batas historis belum lengkap sehingga tidak dinilai defisit
    rugi = bulan_lengkap[bulan_lengkap["laba_operasional_kotor"] < 0]
    gabungan = laundry_gabungan(p)
    teratas_alat = per_alat.iloc[0]
    ringkasan = {
        "skema_versi": 1,
        "dibuat_pada": datetime.now(WIB).isoformat(timespec="seconds"),
        "sumber_data": "sintetis",
        "batas_historis": batas,
        "rentang_tanggal": {
            "mulai": p["tanggal"].min().strftime("%Y-%m-%d"),
            "akhir": p["tanggal"].max().strftime("%Y-%m-%d"),
        },
        "dasar_rekap": "tabel pengeluaran berdasarkan tanggal; pendapatan pembanding = pesanan DIKEMBALIKAN berdasarkan tanggal_ambil",
        "pengeluaran": {
            "jumlah_transaksi": int(len(p)),
            "total": round(total_pengeluaran, 2),
            "rata_per_bulan": round(float(bulan_lengkap["total_pengeluaran"].mean()), 2),
            "terikat_alat": round(float(p.loc[p["jenis"].isin(JENIS_PERAWATAN), "nominal"].sum()), 2),
            "biaya_toko_umum": round(float(p.loc[~p["jenis"].isin(JENIS_PERAWATAN), "nominal"].sum()), 2),
        },
        "per_jenis": [
            {"jenis": r["jenis"], "jumlah_transaksi": int(r["jumlah_transaksi"]),
             "total": round(float(r["total_pengeluaran"]), 2), "porsi_persen": float(r["porsi_%"])}
            for _, r in per_jenis.iterrows()
        ],
        "pendapatan_sewa": round(total_pendapatan, 2),
        "laba_operasional_kotor": round(total_pendapatan - total_pengeluaran, 2),
        "rasio_biaya_persen": round(total_pengeluaran / total_pendapatan * 100, 2) if total_pendapatan else None,
        "bulan_pengeluaran_tertinggi": {
            "bulan": puncak["bulan"],
            "total": round(float(puncak["total_pengeluaran"]), 2),
        },
        "jumlah_bulan_defisit": int(len(rugi)),
        "bulan_defisit": rugi["bulan"].tolist(),
        "temuan_kualitas": [
            {"jenis": "laundry_gabungan_ke_satu_alat", **g, "total": round(g["total"], 2)} for g in gabungan
        ],
        "alat_biaya_perawatan_tertinggi": {
            "id_alat": teratas_alat["id_alat"],
            "nama_alat": teratas_alat["nama_alat"],
            "total_biaya_perawatan": round(float(teratas_alat["total_biaya_perawatan"]), 2),
            "rasio_perawatan_persen": None if pd.isna(teratas_alat["rasio_perawatan_%"])
            else float(teratas_alat["rasio_perawatan_%"]),
        },
        "catatan": [
            "Seluruh angka berasal dari transaksi sintetis, bukan nota riil mitra.",
            "Laba operasional kotor belum dikurangi gaji pegawai, sewa tempat, pajak, dan penyusutan alat.",
            "Biaya OPERASIONAL dan LAINNYA tidak melekat pada alat sehingga tidak ikut rekap per alat.",
            *[f"Laundry gabungan '{g['keterangan']}' ({g['jumlah']} transaksi) tercatat seluruhnya ke {g['id_alat']}; "
              f"rasio perawatan alat itu terlalu tinggi dan perlu dibaca sebagai biaya bersama." for g in gabungan],
            f"Bulan {batas_ts.strftime('%Y-%m')} belum lengkap karena batas historis {batas}.",
        ],
    }

    # rekonsiliasi: setiap potongan harus kembali ke total yang sama
    assert abs(per_jenis["total_pengeluaran"].sum() - total_pengeluaran) < 0.01
    assert abs(bulanan["total_pengeluaran"].sum() - total_pengeluaran) < 0.01
    assert abs(bulanan["pendapatan_sewa"].sum() - total_pendapatan) < 0.01
    assert abs(per_alat["total_biaya_perawatan"].sum() - ringkasan["pengeluaran"]["terikat_alat"]) < 0.01

    return {
        "ringkasan": ringkasan,
        "bulanan": bulanan,
        "per_jenis": per_jenis,
        "per_alat": per_alat,
        "per_kategori": per_kategori,
    }


def ekspor(hasil: dict[str, object], out_dir: Path = OUT_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    berkas = {
        "rekap_pengeluaran_bulanan.csv": hasil["bulanan"],
        "rekap_pengeluaran_per_jenis.csv": hasil["per_jenis"],
        "rekap_pengeluaran_per_alat.csv": hasil["per_alat"],
        "rekap_pengeluaran_per_kategori.csv": hasil["per_kategori"],
    }
    ditulis = []
    for nama, df in berkas.items():
        path = out_dir / nama
        df.to_csv(path, index=False, encoding="utf-8")
        ditulis.append(path)
    path = out_dir / "ringkasan_rekap_pengeluaran.json"
    path.write_text(json.dumps(hasil["ringkasan"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ditulis.append(path)
    return ditulis


def main() -> None:
    ap = argparse.ArgumentParser(description="Rekap pengeluaran operasional Sabana")
    ap.add_argument("--sumber", choices=["csv", "db"], default="csv")
    ap.add_argument("--batas", default=BATAS_HISTORIS, help="batas historis YYYY-MM-DD")
    ap.add_argument("--tulis", action="store_true", help="tulis CSV dan JSON ke outputs/")
    args = ap.parse_args()

    data = muat_csv() if args.sumber == "csv" else muat_db()
    temuan = periksa(data)
    print("Pemeriksaan data:", "bersih" if not temuan else "; ".join(temuan))

    hasil = rekap(data, args.batas)
    r = hasil["ringkasan"]
    print(f"Transaksi pengeluaran : {r['pengeluaran']['jumlah_transaksi']:,}")
    print(f"Total pengeluaran     : Rp {r['pengeluaran']['total']:,.0f}")
    print(f"Pendapatan sewa       : Rp {r['pendapatan_sewa']:,.0f}")
    print(f"Laba operasional kotor: Rp {r['laba_operasional_kotor']:,.0f} (rasio biaya {r['rasio_biaya_persen']}%)")
    if args.tulis:
        for path in ekspor(hasil):
            print("ditulis", path.relative_to(ROOT))
    else:
        print("DRY_RUN: tambahkan --tulis untuk menyimpan ke outputs/")


if __name__ == "__main__":
    main()
