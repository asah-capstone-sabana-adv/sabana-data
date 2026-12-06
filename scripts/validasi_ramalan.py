# Bandingkan ramalan 4 pekan dengan aktual di data bersih, sekaligus laporkan berapa hari yang tercakup.
import csv, json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
forecast = json.loads((AKAR / "outputs/forecast.json").read_text(encoding="utf-8"))

pesanan = list(csv.DictReader(open(AKAR / "data/cleaned/clean_transaksi_pesanan.csv", encoding="utf-8")))
item = list(csv.DictReader(open(AKAR / "data/cleaned/clean_transaksi_item_pesanan.csv", encoding="utf-8")))

unit = defaultdict(int)
for i in item:
    unit[i["id_pesanan"]] += int(i["jumlah_sewa"])

per_pekan = defaultdict(lambda: {"unit": 0, "pendapatan": 0.0, "hari": set()})
for p in pesanan:
    if p["status_sewa"] not in ("DISIAPKAN", "DIAMBIL", "DIKEMBALIKAN"):
        continue
    tgl = date.fromisoformat(p["tanggal_ambil"][:10])
    senin = tgl - timedelta(days=tgl.weekday())
    b = per_pekan[senin]
    b["unit"] += unit[p["id_pesanan"]]
    b["pendapatan"] += float(p["total_biaya"])
    b["hari"].add(tgl)

batas = max(date.fromisoformat(p["tanggal_ambil"][:10]) for p in pesanan if p["status_sewa"] in ("DISIAPKAN", "DIAMBIL", "DIKEMBALIKAN"))
baris = []
for w in forecast["minggu"]:
    senin = date.fromisoformat(w["minggu"])
    aktual = per_pekan.get(senin)
    tercakup = sum(1 for d in range(7) if senin + timedelta(days=d) <= batas)
    if aktual is None:
        tercakup = min(tercakup, 0)
    status = "lengkap" if tercakup == 7 else ("sebagian" if tercakup else "tidak ada data")
    u = aktual["unit"] if aktual else 0
    baris.append({
        "minggu": w["minggu"],
        "hari_tercakup": tercakup,
        "unit_ramalan": w["unit"],
        "unit_bawah": w["unit_bawah"],
        "unit_atas": w["unit_atas"],
        "unit_aktual": u if aktual else "",
        "unit_aktual_per_hari": round(u / tercakup, 2) if tercakup else "",
        "pendapatan_ramalan": w["pendapatan"],
        "pendapatan_aktual": round(aktual["pendapatan"]) if aktual else "",
        "status": status,
    })

keluaran = AKAR / "outputs/validasi_ramalan_november.csv"
with open(keluaran, "w", newline="", encoding="utf-8") as f:
    tulis = csv.DictWriter(f, fieldnames=list(baris[0]))
    tulis.writeheader()
    tulis.writerows(baris)

print(f"batas data {batas} | berkas {keluaran.name}")
for b in baris:
    print(f"  {b['minggu']} hari={b['hari_tercakup']} ramalan={b['unit_ramalan']} aktual={b['unit_aktual']} {b['status']}")
