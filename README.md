# sabana-data

Data dan analisis untuk Sabana Adventure: data berlabel untuk pencocokan
nama alat, serta analisis bisnis (forecasting sewa, pendapatan, pengeluaran).

## Aturan data

Seluruh data pelanggan di repo ini sintetis, bukan data pelanggan asli.

## Struktur

- data/ : data mentah dan hasil pembersihan
- notebooks/ : analisis
- outputs/ : file hasil yang dipakai backend

## Cara menjalankan notebook

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    pip install jupyter
    jupyter notebook

## Skema dan dataset

- `schema/schema_database_sabana.sql`: DDL 13 tabel hasil `SHOW CREATE TABLE` dari TiDB dev (`sabana_db`).
- `docs/erd_sabana.md`: diagram relasi antartabel (Mermaid).
- `docs/schema_kamus_teknis.md`: daftar 13 tabel, 97 kolom, tipe data, dan kunci dari `information_schema`.
- `data/raw/chat_whatsapp_sintetis.jsonl`: dataset 750 chat WhatsApp sintetis (500 format toko, 250 casual) untuk ekstraksi pesanan LP AI.

## Notebook dan keluaran

- `notebooks/01_wrangling_data_transaksi.ipynb`: assessing dan cleaning 5 tabel transaksi.
- `notebooks/02_rekap_pendapatan.ipynb`: rekap pendapatan dari pesanan `DIKEMBALIKAN` per bulan, kategori, dan alat.
- `notebooks/03_forecasting_peramalan_mingguan.ipynb`: peramalan jumlah unit dan pendapatan mingguan.
- `outputs/forecast.json`: ramalan 4 minggu untuk dibaca backend.
- `outputs/rekap_pendapatan_*.csv`, `ringkasan_rekap_pendapatan.json`, `metrik_holdout_forecasting.csv`, `ramalan_4minggu.csv`: tabel hasil.
- `outputs/ablasi_fitur_forecasting.csv`: pengaruh tiap kelompok fitur pada model Huber (bagian 10 notebook 03).

## Pemeriksaan otomatis

- `.github/workflows/ci.yml` berjalan pada pull request dan pada push ke branch mana pun selain `main`: kompilasi semua skrip, mencocokkan `outputs/model/model_forecast.json` dengan `outputs/forecast.json`, memeriksa YAML workflow, dan menolak `.env` atau kredensial yang ikut ter-commit.
- Riwayat rilis dan perubahan hasil ada di `CHANGELOG.md`.

## Otomatisasi pipeline

`scripts/pipeline_cleansing_automation.py` menjalankan tiga langkah:

1. Wrangling lima tabel transaksi ke `data/cleaned/`.
2. Agregasi stok harian ke `rekap_harian_stok` untuk tanggal yang belum ada.
3. Publikasi `outputs/forecast.json` ke tabel `forecast_mingguan`.

Tanpa `--apply` skrip hanya melaporkan rencananya. Jadwal GitHub Actions ada di `.github/workflows/pipeline_harian.yml`, jalan tiap 00:00 WIB dan bisa dipicu manual. Kredensial database dibaca dari repository secrets `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.

## Ramalan untuk backend

Hasil peramalan tersedia di tabel `forecast_mingguan`: empat pekan ke depan, beserta interval 90% dan waktu penghitungan. Kontrak kolom dan contoh query ada di `docs/integrasi_forecast.md`. Model final (JSON dan joblib) ada di `outputs/model/`, contoh pemakaian di `scripts/predict_forecast.py`.

## Menyerahkan hasil ke backend

File hasil final disalin lewat pull request ke
sabana-docs/integration/ds-outputs/ dengan skema yang disepakati.

## Keterbatasan data

- Data transaksi di basis data pengembangan bersifat sintetis, mencakup 48 alat katalog, 406 pelanggan, 2.564 pesanan historis (1 Januari 2024 sampai awal November 2026) ditambah pesanan pengajuan, pengujian, dan skenario stok, serta 580 catatan pengeluaran.
- Pola hari dan musim mengikuti parameter generator toko, bukan rekam transaksi pelanggan riil.
- Dataset chat berjumlah 750 baris sintetis (500 format toko, 250 casual).

## Pemilik

Tim: Sains Data A26-CS204
