# Changelog

Semua perubahan yang berpengaruh pada hasil atau cara pakai.

## [1.0.0] - 2026-12-02

### Ditambahkan
- Skema basis data 13 tabel dengan ERD dan kamus teknis (Fitur 1.1).
- Dataset chat sintetis 750 baris, 432 frasa istilah alat, dan pembagian latih/uji 682/182 (Fitur 2.1, 2.3).
- Pembangkit transaksi, wrangling, dan notebook 01 dengan lima CSV bersih (Fitur 3.1, 3.2).
- Pipeline harian `pipeline_harian.yml`: wrangling, agregasi stok harian, dan publikasi ramalan ke `forecast_mingguan` (Fitur 3.3).
- Notebook 03: ramalan permintaan mingguan, Huber MAE 9,04 dan MASE 0,59 pada 30 pekan holdout, ditambah ablasi fitur (Fitur 5.1, 5.2).
- Model final `outputs/model/model_forecast.json` dan `.joblib`, serta `scripts/predict_forecast.py` untuk menghitung ramalan tanpa scikit-learn.
- Notebook 02: rekap pendapatan, 2.455 pesanan dikembalikan senilai Rp115.972.500 (Fitur 6.1).
- CI untuk pull request: kompilasi skrip, pemeriksaan model terhadap `forecast.json`, parse workflow, dan pemeriksaan kredensial.

### Diperbaiki
- Agregasi stok harian kini menghitung status `DISIAPKAN`, `DIAMBIL`, dan `DIKEMBALIKAN`, cocok 240/240 dengan data historis.
- Filter pelanggan di wrangling diturunkan dari pesanan, bukan dari rentang id tetap.
- Jendela tanggal pipeline memakai WIB.

### Batasan
- Seluruh data transaksi berlabel `sintetis`.
- Model dilatih sampai pekan 2026-10-26 dan tidak maju otomatis mengikuti tanggal.
