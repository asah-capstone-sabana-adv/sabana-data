# sabana-data

Data dan analisis untuk Sabana Adventure: data berlabel untuk pencocokan
nama alat, serta analisis bisnis (forecasting sewa, pendapatan, pengeluaran).

## Aturan data
Tidak ada data pribadi pelanggan di repo ini. Data bersifat anonim atau sintetis.

## Struktur
- data/ : data mentah dan hasil pembersihan
- notebooks/ : analisis
- outputs/ : file hasil yang dipakai backend
- data_dictionary.md : arti tiap kolom dan label

## Cara menjalankan notebook

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    jupyter notebook

## Menyerahkan hasil ke backend
File hasil final disalin lewat pull request ke
sabana-docs/integration/ds-outputs/ dengan skema yang disepakati.

## Keterbatasan data
(Isi: periode data, jumlah sampel, dan catatan akurasi.)

## Pemilik
(Isi nama.)
