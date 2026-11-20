"""Simulasi transaksi sewa Sabana Adventure (Sub-fitur 3.1).

Membangkitkan pesanan sintetis dari 48 alat katalog dengan tarif 2H1M, 3H2M,
4H3M, lonjakan akhir pekan, musim pendakian Juni-September, dan libur nasional
2024-2026. Hasilnya pratinjau CSV di folder yang ditentukan.

Data yang dipakai notebook berasal dari database dev sabana_db, bukan dari
keluaran skrip ini. Database sudah terisi lebih dulu dan pernah disesuaikan
(stok harian, pesanan pengajuan, pengeluaran), jadi menjalankan skrip ini
menghasilkan simulasi baru dengan pola yang sama, bukan salinan isi database.
"""

from __future__ import annotations

import argparse
import csv
import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

START_DATE = date(2024, 1, 1)
END_DATE = date(2026, 11, 6)
TOTAL_DAYS = (END_DATE - START_DATE).days + 1

# Katalog 48 alat resmi Sabana Adventure selaras tabel alat TiDB live:
# id_alat: (nama_alat, kategori, harga_per_hari, harga_3hari, total_stok, weight)
CATALOG: dict[str, tuple[str, str, float, float | None, int, int]] = {
    "AKS-01": ("Trekking Pole Forclaz / Naturehike", "Furnitur & Aksesori", 12000.0, 18000.0, 16, 22),
    "AKS-02": ("Sekop Lipat Mini Survival", "Furnitur & Aksesori", 5000.0, 7500.0, 10, 5),
    "AKS-03": ("Kompas Bidik Orienteering", "Furnitur & Aksesori", 5000.0, 4500.0, 10, 4),
    "AKS-04": ("Kacamata Sepeda / Outdoor Gorpcore", "Furnitur & Aksesori", 4000.0, 6000.0, 12, 6),
    "AKS-05": ("Powerbank Outdoor 10.000 mAh", "Furnitur & Aksesori", 15000.0, None, 8, 10),
    "CAR-01": ("Carrier Rei 70L - 85L", "Carrier & Tas", 24000.0, 36000.0, 10, 12),
    "CAR-02": ("Carrier 60L (Consina Tarebi, Rei Admos, Cotrek)", "Carrier & Tas", 18000.0, 27000.0, 18, 28),
    "CAR-03": ("Daypack 20-35L / Hydropack Running", "Carrier & Tas", 16000.0, 24000.0, 12, 8),
    "CAR-04": ("Raincover Tas Carrier", "Carrier & Tas", 3000.0, 4500.0, 25, 18),
    "FNT-01": ("Kursi Lipat Mini Portabel", "Furnitur & Aksesori", 8000.0, 12000.0, 15, 14),
    "FNT-02": ("Kursi Lipat Sedang dengan Sandaran (M-XXL)", "Furnitur & Aksesori", 12000.0, 18000.0, 12, 18),
    "FNT-03": ("Meja Lipat Aluminium Portabel", "Furnitur & Aksesori", 12000.0, 18000.0, 10, 12),
    "FNT-04": ("Meja Lipat Rangka Besi (Kecil / Besar)", "Furnitur & Aksesori", 16000.0, 24000.0, 8, 6),
    "LMP-01": ("Lampu Lentera Tenda LED (Exclude Baterai)", "Penerangan", 3000.0, 4500.0, 20, 24),
    "LMP-02": ("Senter Kepala Headlamp (Exclude Baterai)", "Penerangan", 3000.0, 4500.0, 25, 28),
    "MSK-01": ("Cooking Set Nesting DS-200", "Masak & Makan", 5000.0, 7500.0, 15, 16),
    "MSK-02": ("Cooking Set Nesting DS-300", "Masak & Makan", 8000.0, 12000.0, 15, 24),
    "MSK-03": ("Cooking Set Nesting DS-308", "Masak & Makan", 9000.0, 13500.0, 10, 10),
    "MSK-04": ("Kompor Mini Portable Gasmate / Kovar", "Masak & Makan", 8000.0, 12000.0, 20, 30),
    "MSK-05": ("Kompor Sedang Kotak 25x25cm (Winngas, Miyako)", "Masak & Makan", 16000.0, 24000.0, 8, 6),
    "MSK-06": ("Grill Pan Panggangan BBQ", "Masak & Makan", 10000.0, 15000.0, 10, 12),
    "MSK-07": ("Paket Grill Pan (Kompor + Pan + Gas)", "Masak & Makan", 35000.0, None, 6, 14),
    "MSK-08": ("Alat Kukus Nasi Nesting Outdoor", "Masak & Makan", 4000.0, 6000.0, 10, 8),
    "MSK-09": ("Alat Makan Set (Sendok, Garpu, Sumpit)", "Masak & Makan", 3000.0, 4500.0, 20, 12),
    "MSK-10": ("Refill Gas Kaleng Portabel", "Masak & Makan", 7000.0, None, 30, 25),
    "MSK-11": ("Gas Kaleng Baru (Isi Penuh)", "Masak & Makan", 9000.0, None, 40, 20),
    "PKN-01": ("Jaket Polar Waterproof / Puffer Midlayer", "Sepatu & Pakaian", 14000.0, 21000.0, 15, 12),
    "PKN-02": ("Jaket Anak & Wanita Scuba / Windbreaker", "Sepatu & Pakaian", 14000.0, 18000.0, 10, 8),
    "PKN-03": ("Celana Gunung Quickdry / Outdoor", "Sepatu & Pakaian", 14000.0, 21000.0, 12, 10),
    "PKN-04": ("Gaiter Cover Pelindung Sepatu", "Sepatu & Pakaian", 6000.0, 9000.0, 10, 10),
    "PKN-05": ("Sarung Tangan Gunung Polar / Windproof", "Sepatu & Pakaian", 5000.0, 7500.0, 15, 16),
    "PKN-06": ("Topi Rimba / Topi Lari Trail", "Sepatu & Pakaian", 4000.0, 6000.0, 15, 10),
    "SLT-01": ("Flysheet Tenda 3x3 Meter", "Shelter & Camp", 6000.0, 9000.0, 15, 18),
    "SLT-02": ("Flysheet Tenda 3x4 Meter", "Shelter & Camp", 8000.0, 12000.0, 15, 15),
    "SLT-03": ("Flysheet Hexagonal 4x6 Meter", "Shelter & Camp", 16000.0, 24000.0, 8, 8),
    "SLT-04": ("Tiang Flysheet Set (Sepasang 2 Meter)", "Shelter & Camp", 5000.0, 7500.0, 12, 12),
    "SLT-05": ("Hammock Tempat Tidur Gantung", "Shelter & Camp", 6000.0, 9000.0, 15, 14),
    "SPT-01": ("Sepatu Hiking Gunung (Karrimor, Rei, Cotrek)", "Sepatu & Pakaian", 20000.0, None, 15, 15),
    "TDR-01": ("Sleeping Bag Polar Standar", "Alat Tidur", 5000.0, 7500.0, 30, 25),
    "TDR-02": ("Sleeping Bag Polar Bulu Tebal", "Alat Tidur", 7000.0, 10500.0, 25, 30),
    "TDR-03": ("Matras Spon / Foil Outdoor", "Alat Tidur", 3000.0, 4500.0, 40, 35),
    "TND-01": ("Tenda Molucas 6 Pro / Wild Shell Mandala 6", "Tenda", 55000.0, 108000.0, 18, 12),
    "TND-02": ("Tenda Great Outdoor Java / Borneo 6", "Tenda", 60000.0, 90000.0, 8, 10),
    "TND-03": ("Tenda Keluarga Malano 4.1 Hitam", "Tenda", 72000.0, 108000.0, 5, 6),
    "TND-04": ("Tenda Tendaki Borneo / Java 4", "Tenda", 40000.0, 60000.0, 15, 35),
    "TND-05": ("Tenda Single Layer GO Monodome 2", "Tenda", 20000.0, 30000.0, 10, 8),
    "TND-06": ("Tenda Double Layer Poluxx / Java 2 (Frame Alloy)", "Tenda", 32000.0, 48000.0, 12, 14),
    "TND-07": ("Tenda Prisma Pramuka", "Tenda", 35000.0, 52500.0, 4, 4),
}

CONSUMABLE_IDS = {"MSK-10", "MSK-11"}

HOLIDAYS = {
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

FIRST_NAMES = [
    "Budi", "Dimas", "Rizky", "Aditya", "Fajar", "Bayu", "Bagus", "Ilham", "Agung", "Wahyu",
    "Arif", "Hendra", "Dedi", "Eko", "Gilang", "Rian", "Prasetyo", "Naufal", "Farhan", "Rangga",
    "Siti", "Nurul", "Putri", "Dewi", "Indah", "Dian", "Anisa", "Rina", "Tri", "Lestari",
    "Mega", "Wulan", "Ayu", "Maya", "Fitri", "Tia", "Ratna", "Nabila", "Zahra", "Salma",
]
LAST_NAMES = [
    "Santoso", "Pratama", "Saputra", "Kusuma", "Hidayat", "Wijaya", "Setiawan", "Nugroho",
    "Wibowo", "Utomo", "Firmansyah", "Pangestu", "Gunawan", "Ramadhan", "Kurniawan",
    "Mahendra", "Permana", "Hakim", "Subekti", "Purnama",
]


def generate_customers(rng: random.Random, n: int = 400) -> list[dict[str, str]]:
    """Bangkitkan profil pelanggan sintetis berdistribusi 70% Jogja dan 30% luar Jogja."""
    customers = []
    used_names: set[str] = set()
    for i in range(1, n + 1):
        while True:
            name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
            if name not in used_names:
                used_names.add(name)
                break
        wilayah = "JOGJA" if rng.random() < 0.70 else "LUAR_JOGJA"
        wa = f"08{rng.choice(['12', '13', '52', '57', '78', '81', '89'])}{rng.randint(10000000, 99999999)}"
        customers.append({
            "id_pelanggan": f"CUST-{i:04d}",
            "nama_pelanggan": name,
            "no_whatsapp": wa,
            "asal_wilayah": wilayah,
        })
    return customers


def get_daily_order_intensity(rng: random.Random, cur_date: date) -> int:
    """Perkirakan jumlah pesanan harian dari hari, musim, dan libur.

    Bobot Jumat-Minggu dan musim pendakian mengikuti pola laporan toko, bukan
    hitungan statistik dari data historis.
    """
    weekday = cur_date.weekday()
    month = cur_date.month
    base = 1.2

    if weekday == 4:
        mult_day = rng.uniform(3.2, 4.8)
    elif weekday == 5:
        mult_day = rng.uniform(2.2, 3.5)
    elif weekday == 3:
        mult_day = rng.uniform(1.4, 2.0)
    elif weekday == 6:
        mult_day = rng.uniform(0.8, 1.4)
    else:
        mult_day = rng.uniform(0.4, 0.9)

    if 6 <= month <= 9:
        mult_season = rng.uniform(1.35, 1.65)
    elif month in (12, 1, 2):
        mult_season = rng.uniform(0.70, 0.85)
    else:
        mult_season = 1.0

    is_holiday = cur_date in HOLIDAYS or (cur_date + timedelta(days=1)) in HOLIDAYS
    mult_holiday = rng.uniform(1.8, 2.5) if is_holiday else 1.0

    expected_orders = base * mult_day * mult_season * mult_holiday
    return max(0, int(round(rng.gauss(expected_orders, expected_orders * 0.25))))


def compute_item_subtotal(id_alat: str, dur_days: int, qty: int) -> float:
    """Hitung subtotal sewa sesuai aturan tarif toko Sabana (2H1M, 3H2M, 4H3M)."""
    _, _, price_1d, price_3d, _, _ = CATALOG[id_alat]
    if id_alat in CONSUMABLE_IDS:
        return round(price_1d * qty, 2)
    if dur_days == 2:
        return round(price_1d * qty, 2)
    if dur_days == 3:
        unit_3d = price_3d if price_3d is not None else price_1d * 1.5
        return round(unit_3d * qty, 2)
    return round(price_1d * 2.0 * qty, 2)


def generate_dataset(seed: int = 42):
    """Bangkitkan seluruh tabel transaksi sintetis beserta 5 jenis pengeluaran."""
    rng = random.Random(seed)
    customers = generate_customers(rng, n=400)

    orders = []
    order_items = []
    guarantees = []
    expenses = []

    order_seq = 1
    item_seq = 1
    guarantee_seq = 1
    expense_seq = 1

    cat_keys = list(CATALOG.keys())
    cat_weights = [CATALOG[k][5] for k in cat_keys]
    cur_date = START_DATE

    while cur_date <= END_DATE:
        n_orders = get_daily_order_intensity(rng, cur_date)
        for _ in range(n_orders):
            order_id = f"ORD-{cur_date.strftime('%Y%m')}-{order_seq:04d}"
            cust = rng.choice(customers)

            advance_days = rng.choices([0, 1, 2, 3, 5], weights=[0.35, 0.30, 0.20, 0.10, 0.05])[0]
            booking_dt = (
                datetime.combine(cur_date - timedelta(days=advance_days), datetime.min.time())
                + timedelta(hours=rng.randint(8, 20), minutes=rng.randint(0, 59))
            )

            dur_choice = rng.choices([2, 3, 4], weights=[0.65, 0.28, 0.07])[0]
            tgl_ambil = cur_date
            tgl_kembali = tgl_ambil + timedelta(days=dur_choice - 1)

            sumber = rng.choices(["CHAT_AI", "OFFLINE_WALKIN", "KATALOG_ONLINE"], weights=[0.50, 0.30, 0.20])[0]
            metode = rng.choices(["QRIS", "TUNAI", "TRANSFER"], weights=[0.55, 0.30, 0.15])[0]

            if tgl_kembali < END_DATE:
                status = rng.choices(["DIKEMBALIKAN", "BATAL"], weights=[0.96, 0.04])[0]
            elif tgl_ambil <= END_DATE <= tgl_kembali:
                status = rng.choices(["DIAMBIL", "DISIAPKAN"], weights=[0.70, 0.30])[0]
            else:
                status = rng.choices(["DISIAPKAN", "DIAJUKAN"], weights=[0.80, 0.20])[0]

            n_items = rng.choices([1, 2, 3, 4, 5], weights=[0.25, 0.35, 0.22, 0.12, 0.06])[0]
            chosen_alats: set[str] = set()
            attempts = 0
            while len(chosen_alats) < n_items and attempts < 15:
                attempts += 1
                chosen_alats.add(rng.choices(cat_keys, weights=cat_weights)[0])

            total_order_cost = 0.0
            for id_alat in sorted(chosen_alats):  # sorted: urutan set bergantung PYTHONHASHSEED
                nama, kat, _, _, _, _ = CATALOG[id_alat]
                if id_alat.startswith("TND"):
                    qty = rng.choices([1, 2], weights=[0.90, 0.10])[0]
                elif id_alat in ("TDR-01", "TDR-02", "TDR-03"):
                    qty = rng.choices([1, 2, 3, 4], weights=[0.30, 0.40, 0.20, 0.10])[0]
                elif id_alat in CONSUMABLE_IDS:
                    qty = rng.choices([1, 2, 3], weights=[0.60, 0.30, 0.10])[0]
                else:
                    qty = rng.choices([1, 2], weights=[0.80, 0.20])[0]

                subtotal = compute_item_subtotal(id_alat, dur_choice, qty)
                total_order_cost += subtotal

                if id_alat == "SPT-01":
                    ukuran = rng.choice(["39", "40", "41", "42", "43", "44"])
                elif id_alat in ("PKN-01", "PKN-02", "PKN-03"):
                    ukuran = rng.choice(["M", "L", "XL"])
                else:
                    ukuran = "ALL"

                kotor = 0
                rusak = 0
                if status == "DIKEMBALIKAN":
                    if rng.random() < 0.10:
                        kotor = rng.randint(1, qty)
                    if rng.random() < 0.02 and (qty - kotor) > 0:
                        rusak = rng.randint(1, qty - kotor)

                order_items.append({
                    "id_item": item_seq,
                    "id_pesanan": order_id,
                    "id_alat": id_alat,
                    "nama_alat": nama,
                    "kategori": kat,
                    "jumlah_sewa": qty,
                    "ukuran": ukuran,
                    "subtotal": round(subtotal, 2),
                    "jumlah_kotor": kotor,
                    "jumlah_rusak": rusak,
                    "sumber_data": "sintetis",
                })
                item_seq += 1

            orders.append({
                "id_pesanan": order_id,
                "id_pelanggan": cust["id_pelanggan"],
                "nama_pelanggan": cust["nama_pelanggan"],
                "asal_wilayah": cust["asal_wilayah"],
                "sumber_pesanan": sumber,
                "tanggal_booking": booking_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "tanggal_ambil": tgl_ambil.strftime("%Y-%m-%d"),
                "tanggal_kembali": tgl_kembali.strftime("%Y-%m-%d"),
                "durasi_hari": dur_choice,
                "total_biaya": round(total_order_cost, 2),
                "metode_bayar": metode,
                "status_sewa": status,
                "sumber_data": "sintetis",
            })

            if status != "BATAL":
                id_card = rng.choices(["KTP", "SIM", "KTM", "KARTU_PELAJAR"], weights=[0.60, 0.20, 0.15, 0.05])[0]
                status_titip = "DIKEMBALIKAN" if status == "DIKEMBALIKAN" else "DITAHAN"
                guarantees.append({
                    "id_jaminan": guarantee_seq,
                    "id_pesanan": order_id,
                    "jenis_identitas": id_card,
                    "status_titip": status_titip,
                    "catatan_verifikasi": f"{id_card} a.n. {cust['nama_pelanggan'][:30]} (Terverifikasi meja kasir)",
                    "sumber_data": "sintetis",
                })
                guarantee_seq += 1

            order_seq += 1

        # 5 jenis pengeluaran toko (LAUNDRY, PEMBELIAN_ALAT, PERBAIKAN, OPERASIONAL, LAINNYA)
        if cur_date.weekday() == 0 and rng.random() < 0.85:
            expenses.append({
                "id_pengeluaran": expense_seq,
                "tanggal": cur_date.strftime("%Y-%m-%d"),
                "jenis": "LAUNDRY",
                "id_alat": rng.choice(["TND-04", "TND-01", "TDR-01", "TDR-02"]),
                "nominal": float(rng.choice([45000, 60000, 75000, 90000, 120000])),
                "keterangan": "Laundry cuci bersih tenda dan sleeping bag pasca akhir pekan",
                "sumber_data": "sintetis",
            })
            expense_seq += 1

        if cur_date.day == 5 and rng.random() < 0.90:
            expenses.append({
                "id_pengeluaran": expense_seq,
                "tanggal": cur_date.strftime("%Y-%m-%d"),
                "jenis": "PEMBELIAN_ALAT",
                "id_alat": "MSK-11",
                "nominal": float(rng.choice([160000, 240000, 320000])),
                "keterangan": "Kulakan gas kaleng baru dan perlengkapan habis pakai",
                "sumber_data": "sintetis",
            })
            expense_seq += 1

        if cur_date.day in (1, 10, 15, 20, 25):
            expenses.append({
                "id_pengeluaran": expense_seq,
                "tanggal": cur_date.strftime("%Y-%m-%d"),
                "jenis": "OPERASIONAL",
                "id_alat": None,
                "nominal": float(rng.choice([80000, 100000, 120000, 150000])),
                "keterangan": "Operasional toko (listrik, air cuci, plastik packing)",
                "sumber_data": "sintetis",
            })
            expense_seq += 1

        if rng.random() < 0.08:
            servis_alat = rng.choice(["TND-01", "TND-04", "CAR-02", "SLT-01"])
            expenses.append({
                "id_pengeluaran": expense_seq,
                "tanggal": cur_date.strftime("%Y-%m-%d"),
                "jenis": "PERBAIKAN",
                "id_alat": servis_alat,
                "nominal": float(rng.choice([25000, 40000, 50000, 70000])),
                "keterangan": f"Servis ganti frame atau pasang resleting {servis_alat}",
                "sumber_data": "sintetis",
            })
            expense_seq += 1

        if cur_date.day == 28 and rng.random() < 0.70:
            expenses.append({
                "id_pengeluaran": expense_seq,
                "tanggal": cur_date.strftime("%Y-%m-%d"),
                "jenis": "LAINNYA",
                "id_alat": None,
                "nominal": float(rng.choice([35000, 50000, 65000])),
                "keterangan": "Kebutuhan insidental dan perlengkapan administrasi toko",
                "sumber_data": "sintetis",
            })
            expense_seq += 1

        cur_date += timedelta(days=1)

    return customers, orders, order_items, guarantees, expenses


def build_daily_stock_rekap(orders: list[dict], order_items: list[dict]) -> list[dict]:
    """Hitung snapshot sewa harian per alat untuk tabel rekap_harian_stok."""
    active_rentals: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    valid_orders = {
        o["id_pesanan"]: (
            datetime.strptime(o["tanggal_ambil"], "%Y-%m-%d").date(),
            datetime.strptime(o["tanggal_kembali"], "%Y-%m-%d").date(),
        )
        for o in orders
        if o["status_sewa"] != "BATAL"
    }

    for item in order_items:
        oid = item["id_pesanan"]
        if oid in valid_orders:
            t_ambil, t_kembali = valid_orders[oid]
            curr = t_ambil
            while curr <= t_kembali:
                active_rentals[curr][item["id_alat"]] += item["jumlah_sewa"]
                curr += timedelta(days=1)

    rekap_rows = []
    curr = START_DATE
    while curr <= END_DATE:
        for id_alat, meta in CATALOG.items():
            tot_stok = meta[4]
            disewa = active_rentals[curr][id_alat]
            rekap_rows.append({
                "tanggal": curr.strftime("%Y-%m-%d"),
                "id_alat": id_alat,
                "total_disewa": disewa,
                "sisa_stok": max(0, tot_stok - disewa),
                "sumber_data": "sintetis",
            })
        curr += timedelta(days=1)
    return rekap_rows


def save_csv(path: Path, data: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generator data transaksi sintetis Sabana (Sub-fitur 3.1)")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "data" / "raw" / "synthetic_preview",
        help="Direktori keluaran pratinjau CSV",
    )
    args = parser.parse_args()

    custs, ords, items, guars, exps = generate_dataset(seed=42)
    rekap = build_daily_stock_rekap(ords, items)

    save_csv(args.out_dir / "transaksi_pelanggan.csv", custs, ["id_pelanggan", "nama_pelanggan", "no_whatsapp", "asal_wilayah"])
    save_csv(
        args.out_dir / "transaksi_pesanan.csv",
        ords,
        [
            "id_pesanan", "id_pelanggan", "nama_pelanggan", "asal_wilayah", "sumber_pesanan",
            "tanggal_booking", "tanggal_ambil", "tanggal_kembali", "durasi_hari", "total_biaya",
            "metode_bayar", "status_sewa", "sumber_data",
        ],
    )
    save_csv(
        args.out_dir / "transaksi_item_pesanan.csv",
        items,
        [
            "id_item", "id_pesanan", "id_alat", "nama_alat", "kategori", "jumlah_sewa",
            "ukuran", "subtotal", "jumlah_kotor", "jumlah_rusak", "sumber_data",
        ],
    )
    save_csv(
        args.out_dir / "transaksi_jaminan.csv",
        guars,
        ["id_jaminan", "id_pesanan", "jenis_identitas", "status_titip", "catatan_verifikasi", "sumber_data"],
    )
    save_csv(
        args.out_dir / "transaksi_pengeluaran.csv",
        exps,
        ["id_pengeluaran", "tanggal", "jenis", "id_alat", "nominal", "keterangan", "sumber_data"],
    )
    save_csv(
        args.out_dir / "transaksi_rekap_harian_stok.csv",
        rekap,
        ["tanggal", "id_alat", "total_disewa", "sisa_stok", "sumber_data"],
    )

    exp_enums = sorted({e["jenis"] for e in exps})
    print(f"Simulasi selesai: pelanggan={len(custs)}, pesanan={len(ords)}, item={len(items)}, jaminan={len(guars)}, pengeluaran={len(exps)} {exp_enums}, rekap={len(rekap)}")


if __name__ == "__main__":
    main()
