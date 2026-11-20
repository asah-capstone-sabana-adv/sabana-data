# sabana-data

Data dan analisis untuk Sabana Adventure: data berlabel untuk pencocokan
nama alat, serta analisis bisnis (forecasting sewa, pendapatan, pengeluaran).

## Aturan data
Tidak ada data pribadi pelanggan di repo ini. Data bersifat anonim atau sintetis.

## Struktur
- data/ : data mentah dan hasil pembersihan
- notebooks/ : analisis
- outputs/ : file hasil yang dipakai backend
- docs/schema_kamus_teknis.md : arti tiap kolom versi teknis (kamus data bisnis, sub-fitur 1.2, disiapkan Naufal)

## Cara menjalankan notebook

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    pip install jupyter
    jupyter notebook

## Skema dan dataset
- `schema/schema_database_sabana.sql`: DDL 10 tabel hasil `SHOW CREATE TABLE` dari TiDB dev (`sabana_db`).
- `docs/erd_sabana.md`: diagram relasi antartabel (Mermaid).
- `docs/schema_kamus_teknis.md`: daftar 10 tabel, 65 kolom, tipe data, dan kunci dari `information_schema`.
- `data/raw/chat_whatsapp_sintetis.jsonl`: dataset 750 chat WhatsApp sintetis (500 format toko, 250 casual) untuk ekstraksi pesanan LP AI.

## Notebook dan keluaran

- `notebooks/01_wrangling_data_transaksi.ipynb`: assessing dan cleaning 5 tabel transaksi, termasuk laporan perbaikan (`data/cleaned/laporan_cleaning.csv`).
- `notebooks/02_rekap_pendapatan.ipynb`: rekap pendapatan dari pesanan `DIKEMBALIKAN` per bulan, kategori, dan alat.
- `notebooks/03_forecasting_peramalan_mingguan.ipynb`: peramalan jumlah unit dan pendapatan mingguan.
- `outputs/forecast.json`: ramalan 4 minggu untuk dibaca backend.
- `outputs/rekap_pendapatan_*.csv`, `ringkasan_rekap_pendapatan.json`, `metrik_holdout_forecasting.csv`, `ramalan_4minggu.csv`: tabel hasil.

## Menyerahkan hasil ke backend
File hasil final disalin lewat pull request ke
sabana-docs/integration/ds-outputs/ dengan skema yang disepakati.

## Keterbatasan data
- Data transaksi di database pengembangan bersifat sintetis, mencakup 48 alat katalog, 400 pelanggan, 2.564 pesanan historis (1 Januari 2024 sampai awal November 2026) ditambah pesanan pengajuan, pengujian, dan skenario stok, serta 580 catatan pengeluaran.
- Pola hari dan musim mengikuti parameter generator terkalibrasi toko, bukan rekam transaksi pelanggan riil.
- Dataset chat berjumlah 750 baris sintetis (500 format toko, 250 casual).

## Pemilik
Data Science: Muhammad Akbar Pradana, Naufal Atmaja F.
