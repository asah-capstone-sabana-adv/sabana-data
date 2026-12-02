# Changelog

Semua perubahan yang berpengaruh pada hasil atau cara pakai.

## [1.1.0] - 2026-12-02

### Diperbaiki
- Evaluasi holdout notebook 03 kini ex-ante. `proporsi_akhir_pekan` dan `rata_lama_sewa_hari` diisi rata-rata bulanan dari data latih, bukan nilai aktual pekan uji. MAE Huber 9,04 menjadi 9,69, MASE 0,595 menjadi 0,638.
- Interval 90% dikalibrasi dari residual pekan development saja. Cakupan pada holdout 86,7% menjadi 83,3%.
- Uji Diebold-Mariano memakai koreksi Harvey, Leybourne, dan Newbold (1997). p-value Huber terhadap MA4 0,0077 menjadi 0,067.
- Ramalan titik dan koefisien model tidak berubah; batas interval di `forecast.json` melebar.

### Ditambahkan
- `docs/referensi_forecasting.md`: rujukan metode dengan DOI.

## [1.0.0] - 2026-12-02

### Ditambahkan
- Skema basis data 13 tabel dengan ERD dan kamus teknis (Fitur 1.1).
- Dataset chat sintetis 750 baris, 432 frasa istilah alat, dan pembagian latih/uji 682/182 (Fitur 2.1, 2.3).
- Pembangkit transaksi, wrangling, dan notebook 01 dengan lima CSV bersih (Fitur 3.1, 3.2).
- Pipeline harian `pipeline_harian.yml`: wrangling, agregasi stok harian, dan publikasi ramalan ke `forecast_mingguan` (Fitur 3.3).
- Notebook 03: ramalan permintaan mingguan dan ablasi fitur pada 30 pekan holdout (Fitur 5.1, 5.2).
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
