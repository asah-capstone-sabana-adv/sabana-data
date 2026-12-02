# Kontrak data ramalan untuk backend

Hasil peramalan mingguan (Sub-fitur 5.1 dan 5.2) tersedia di tabel `forecast_mingguan` pada `sabana_db`. Backend cukup membaca tabel ini, tidak perlu menjalankan model.

## Struktur tabel

| Kolom | Tipe | Keterangan |
|---|---|---|
| `id_forecast` | int | Primary key |
| `versi_skema` | smallint | Versi format keluaran, sekarang `1` |
| `model` | varchar(40) | Nama model, misal `Huber (kalender + level)` |
| `horizon` | tinyint | 1 sampai 4, jarak pekan dari titik ramalan |
| `pekan_mulai` | date | Senin awal pekan |
| `pekan_selesai` | date | Minggu akhir pekan |
| `unit_ramalan` | decimal(8,2) | Perkiraan jumlah unit alat disewa |
| `unit_bawah`, `unit_atas` | decimal(8,2) | Batas interval 90% untuk unit |
| `pendapatan_ramalan` | decimal(14,2) | Perkiraan pendapatan sewa pekan itu (Rp) |
| `pendapatan_bawah`, `pendapatan_atas` | decimal(14,2) | Batas interval 90% untuk pendapatan |
| `dihitung_pada` | datetime | Waktu model dijalankan |

Kunci unik `(model, pekan_mulai)` membuat penulisan ulang bersifat idempoten.

## Query yang dipakai dashboard

```sql
SELECT pekan_mulai, pekan_selesai, horizon,
       unit_ramalan, unit_bawah, unit_atas,
       pendapatan_ramalan, pendapatan_bawah, pendapatan_atas,
       dihitung_pada
FROM forecast_mingguan
WHERE model = (SELECT model FROM forecast_mingguan ORDER BY dihitung_pada DESC LIMIT 1)
ORDER BY pekan_mulai;
```

Endpoint yang disarankan:

```
GET /api/forecast
{
  "dihitung_pada": "2026-11-24T12:44:22",
  "model": "Huber (kalender + level)",
  "minggu": [
    { "pekan": "2026-11-02", "unit": 41, "unit_bawah": 20, "unit_atas": 57,
      "pendapatan": 624240, "pendapatan_bawah": 283699, "pendapatan_atas": 1165225 }
  ]
}
```

## Catatan pemakaian

- Angka `unit_*` adalah unit alat yang disewa per pekan, bukan jumlah pesanan.
- Interval 90% bersifat nominal. Pada data uji, cakupan aktualnya 83,3%, jadi jangan ditampilkan sebagai jaminan.
- Tabel ini diperbarui oleh `scripts/pipeline_cleansing_automation.py`, dijadwalkan tiap 00:00 WIB.
- Kalau tabel kosong, artinya pipeline belum pernah jalan setelah model terakhir dilatih. Jalankan `python scripts/publish_forecast.py --apply` dari repo `sabana-data`.

## Model untuk dijalankan di backend

Kalau backend ingin menghitung sendiri, model final tersedia di `outputs/model/`:

| Berkas | Isi | Dipakai untuk |
|---|---|---|
| `model_forecast.json` | koefisien, scaler, interval 90%, tabel kalender bulanan, riwayat 4 pekan terakhir | runtime apa pun, tanpa scikit-learn |
| `model_forecast.joblib` | pipeline scikit-learn untuk unit dan pendapatan | Python dengan scikit-learn 1.9.1 |

Aturan pemakaian:

- JSON adalah format yang dianjurkan. File `joblib` hanya terbaca pada versi scikit-learn yang sama (tertulis di JSON, kunci `sklearn`).
- `scripts/predict_forecast.py` memperlihatkan cara menghitung ramalan dari JSON dengan Python standar. Jalankan `python scripts/predict_forecast.py --cek` untuk memastikan hasilnya sama dengan `forecast.json`.
- Model dilatih sampai pekan `pekan_terakhir_data` pada JSON. Ramalannya empat pekan setelah itu. Model tidak otomatis maju mengikuti tanggal hari ini.
- Untuk memajukan ramalan, batas historis di `scripts/build_weekly_forecasting_dataset.py` dan notebook 03 harus dijalankan ulang. Itu mengubah semua metrik, jadi dilakukan sebagai keputusan, bukan otomatis oleh pipeline harian.
