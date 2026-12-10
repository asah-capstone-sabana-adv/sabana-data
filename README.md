# sabana-data

Repositori Data Science untuk Capstone Asah Dicoding tim A26-CS204 bersama mitra
Sabana Adventure Jombor, penyedia sewa alat outdoor di Sleman. Isinya mencakup
skema basis data, data sintetis yang mengikuti katalog 48 alat, pipeline pengolahan harian, analisis
pendapatan, dan model peramalan permintaan mingguan yang diserahkan ke tim Full-Stack.

Seluruh transaksi pada repositori ini sintetis dan diberi label `sumber_data = 'sintetis'`.
Angka pada dokumen ini diambil dari berkas hasil yang ada di repositori, bukan perkiraan.

## Ringkasan hasil

| Aspek | Hasil | Berkas sumber |
|---|---|---|
| Skema basis data | 13 tabel, 97 kolom, 9 foreign key | `schema/schema_database_sabana.sql`, `docs/schema_kamus_teknis.md` |
| Pesanan historis bersih | 2.588 pesanan, 402 pelanggan, 6.146 item | `data/cleaned/` |
| Pendapatan pesanan dikembalikan | Rp116.897.500 dari 2.478 pesanan, 7.781 unit | `outputs/ringkasan_rekap_pendapatan.json` |
| Dataset chat | 750 chat, 432 frasa istilah alat, 864 pasangan berlabel | `data/raw/`, `data/processed/` |
| Model peramalan unit | Huber, MAE 9,69 unit, MASE 0,638 (ex-ante) | `outputs/metrik_holdout_forecasting.csv` |
| Model peramalan pendapatan | Huber, MAE Rp189.428, MAPE 22,6% | `outputs/forecast.json` |
| Cakupan interval 90% | 83,3% pada holdout | notebook 03, bagian 6 |
| Rekap pengeluaran | Rp55.494.000 dari 580 transaksi; rasio biaya 47,9% dari pendapatan; laba operasional kotor Rp60.478.500 | `outputs/ringkasan_rekap_pengeluaran.json` |
| Dasbor pemantauan | Endpoint live `GET /api/v1/dashboard/summary` dan panel di Beranda → Insight Bisnis | `docs/integrasi_dasbor.md` |
| Kamus data | Arti, tipe, aturan 13 tabel; kamus 9 berkas dataset | `docs/kamus_data.md`, `docs/kamus_dataset.md` |

Laporan lengkap bagian Data Science, termasuk metode, evaluasi, dan batas pembacaan: `docs/laporan_ds.md`.

## Masalah dan pertanyaan bisnis

Mitra mengeluhkan tiga hal saat toko ramai: chat WhatsApp tertunda, barang booking belum siap karena penyewa sebelumnya terlambat atau barang masih dicuci, dan pencatatan ganda dari WhatsApp ke buku lalu nota. Analisis di `docs/insight_bisnis.md` menjawab tiga pertanyaan:

1. Kapan permintaan memuncak dan berapa besar lonjakannya dibanding bulan biasa?
2. Alat dan kategori mana yang menanggung permintaan itu, dan mana yang menyumbang pendapatan terbesar?
3. Seberapa mendadak pesanan masuk dan seberapa sering batal?

Jawaban ringkasnya: Agustus menerima 2,38 kali pesanan Februari, Juni sampai September menyerap 44,9% pesanan, 73,5% pengambilan terjadi Kamis sampai Sabtu, 34,8% booking dibuat pada hari pengambilan, dan 4,02% pesanan batal. Rekomendasi operasional beserta angka pendukungnya ada di dokumen tersebut.

## Peran dalam tim

| Peran | Kontribusi di repositori ini |
|---|---|
| Data Engineer | Skema 13 tabel, kamus teknis, ERD, pipeline harian tiga langkah, CI, kontrak data untuk backend |
| Data Analyst | Rekap pendapatan dan pengeluaran bulanan, kategori, alat, dan segmen; dasbor pemantauan; rekomendasi operasional dari pola musim |
| Data Scientist | Dataset deret waktu mingguan, pemilihan model, evaluasi holdout, uji signifikansi, ablasi fitur, ekspor model |

## Struktur repositori

```
sabana-data/
├── data/
│   ├── raw/            chat sintetis dan daftar istilah alat
│   ├── processed/      dataset latih/uji chat dan dataset deret waktu
│   └── cleaned/        lima tabel transaksi hasil wrangling
├── docs/               ERD, kamus teknis, kontrak ramalan untuk backend
├── notebooks/          empat notebook analisis
├── outputs/            tabel hasil, gambar, dan model final
├── schema/             DDL hasil SHOW CREATE TABLE dari basis data live
├── scripts/            pembangkit data, wrangling, pipeline, prediksi
├── .github/workflows/  pipeline harian dan pemeriksaan pull request
├── CHANGELOG.md
└── requirements.txt
```

## Sumber data dan batas historis

Data transaksi berasal dari basis data pengembangan TiDB `sabana_db`, bukan dari nota
riil mitra. Pembangkit transaksi meniru katalog 48 alat, tarif sewa, pola hari, dan
kalender libur toko. Rincian yang perlu diketahui sebelum memakai data:

- Batas historis pengolahan `2026-11-16`. Pesanan setelah tanggal itu tidak dipakai pada rekap dan peramalan.
- Rentang tanggal ambil pada rekap pendapatan: 2024-01-01 sampai 2026-11-06.
- Nomor WhatsApp pelanggan disimpan dalam format `62` tanpa tanda `+`, mengikuti standar E.164 untuk basis data dan tautan `wa.me`. Format tampilan `08` menjadi tanggung jawab antarmuka.
- Status pesanan yang dihitung sebagai transaksi berjalan: `DISIAPKAN`, `DIAMBIL`, `DIKEMBALIKAN`. Pesanan `BATAL` dipisahkan dan tidak masuk pendapatan.

## Skema basis data

- `schema/schema_database_sabana.sql`: DDL 13 tabel dari `SHOW CREATE TABLE` basis data live.
- `docs/schema_kamus_teknis.md`: 13 tabel, 97 kolom, 9 foreign key, diambil dari `information_schema` pada 2026-12-01.
- `docs/erd_sabana.md`: diagram relasi antartabel dalam format Mermaid, 9 relasi.
- `docs/kamus_data.md`: arti bisnis, aturan nilai, status pesanan, aturan tarif, dan temuan kualitas tiap kolom.
- `docs/kamus_dataset.md`: isi kolom setiap berkas dataset dan hasil rekap, cara pembentukan, dan aturan pemakaian latih/uji.
- `riwayat_status.id_pesanan` memiliki indeks tanpa foreign key constraint. Perbedaan ini dicatat sebagai temuan untuk tim Full-Stack, bukan diubah diam-diam.

Tabel `forecast_mingguan` menyimpan empat pekan ramalan beserta interval 90%. Struktur kolom dan contoh query ada di `docs/integrasi_forecast.md`.

## Dataset

| Berkas | Isi | Jumlah baris |
|---|---|---|
| `data/raw/chat_whatsapp_sintetis.jsonl` | Chat mentah untuk ekstraksi pesanan LP AI, 500 format toko dan 250 casual | 750 |
| `data/raw/istilah_alat.csv` | Frasa istilah alat sebagai bahan pelabelan | 432 |
| `data/processed/dataset_chat_train.csv` | Pasangan frasa dan alat untuk latih | 682 |
| `data/processed/dataset_chat_test.csv` | Pasangan frasa dan alat untuk uji | 182 |
| `data/processed/dataset_ground_truth_chat_sabana.csv` | Keseluruhan pasangan berlabel | 864 |
| `data/processed/dataset_forecasting_mingguan_sabana.csv` | Deret mingguan 2024-01-01 sampai 2026-10-26 | 148 pekan |
| `data/cleaned/clean_transaksi_pesanan.csv` | Pesanan bersih | 2.565 |
| `data/cleaned/clean_transaksi_item_pesanan.csv` | Rincian item pesanan | 6.090 |
| `data/cleaned/clean_transaksi_jaminan.csv` | Jaminan sewa | 2.461 |
| `data/cleaned/clean_transaksi_pelanggan.csv` | Pelanggan | 400 |
| `data/cleaned/clean_transaksi_pengeluaran.csv` | Pengeluaran operasional | 580 |

Pembagian latih dan uji chat dilakukan per frasa inti sehingga tidak ada frasa yang
muncul di kedua sisi. Dataset peramalan memakai pemisahan kronologis: 114 pekan
development dan 30 pekan holdout.

## Notebook

| Notebook | Isi | Keluaran |
|---|---|---|
| `01_wrangling_data_transaksi.ipynb` | Data gathering, profiling, assessing, cleaning lima tabel transaksi | `data/cleaned/` |
| `02_rekap_pendapatan.ipynb` | Rekap pendapatan per bulan, kategori, alat, segmen, dan metode bayar | `outputs/rekap_pendapatan_*.csv`, `outputs/ringkasan_rekap_pendapatan.json` |
| `03_forecasting_peramalan_mingguan.ipynb` | Uji stasioneritas, feature engineering, tuning, rolling-origin, holdout, interval, ablasi, ekspor model | `outputs/forecast.json`, `outputs/ramalan_4minggu.csv`, `outputs/metrik_holdout_forecasting.csv`, `outputs/ablasi_fitur_forecasting.csv`, `outputs/model/` |
| `04_rekap_pengeluaran.ipynb` | Pemeriksaan kualitas tabel pengeluaran, rekap per jenis, bulan, alat, kategori; perbandingan dengan pendapatan; rekomendasi | `outputs/rekap_pengeluaran_*.csv`, `outputs/ringkasan_rekap_pengeluaran.json`, `outputs/rekap_pengeluaran_*.png` |

## Rekap pengeluaran

`scripts/rekap_pengeluaran.py` menghitung rekap dari `data/cleaned/` (bawaan) atau basis data
(`--sumber db`); `--tulis` menyimpan hasil ke `outputs/`. Notebook 04 memakai skrip yang sama.

| Temuan | Angka |
|---|---|
| Pos terbesar | OPERASIONAL 37,2%, LAUNDRY 31,3%, PEMBELIAN_ALAT 20,0% |
| Pengeluaran per bulan | Datar sekitar Rp1,6 juta, hampir tidak berkorelasi dengan pendapatan (r 0,04) |
| Rasio biaya | Kemarau (Jun-Sep) sekitar 37%, di luar musim sekitar 55% |
| Bulan defisit | Februari 2026 (-Rp41.000); Februari berulang kali menjadi bulan dengan rasio tertinggi |
| Temuan kualitas | 123 laundry gabungan tercatat ke `TND-04`; biaya perawatannya terlihat 78% dari pendapatan, 7,6% tanpa biaya bersama |

Kontrak, definisi angka, dan hasil uji dasbor pemantauan terhadap TiDB ada di `docs/integrasi_dasbor.md`.

## Pipeline otomatis

`scripts/pipeline_cleansing_automation.py` menjalankan tiga langkah berurutan:

1. Wrangling lima tabel transaksi ke `data/cleaned/`.
2. Agregasi stok harian ke `rekap_harian_stok` untuk tanggal yang belum terisi.
3. Publikasi `outputs/forecast.json` ke tabel `forecast_mingguan`.

Tanpa argumen `--apply`, skrip hanya melaporkan rencana. Penulisan ke basis data bersifat
idempoten: penulisan ulang tanggal yang sama tidak menambah baris. Jadwal berjalan lewat
`.github/workflows/pipeline_harian.yml` setiap 00:00 WIB (cron `0 17 * * *` UTC) dan dapat
dipicu manual lewat `workflow_dispatch`.

Kredensial dibaca dari repository secrets `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`,
dan `DB_NAME`. Berkas `.env` hanya dipakai untuk menjalankan skrip dari mesin lokal dan
tidak pernah masuk repositori.

## Model peramalan

Model final adalah Huber dengan fitur kalender, Fourier harmonics mingguan, dan moving
average empat pekan. Model dipilih sebelum holdout karena lebih tahan terhadap pekan
ekstrem. Pada holdout Huber memperoleh MAE terendah, tetapi selisihnya dengan Ridge tidak
signifikan (uji Diebold-Mariano p 0,53).

Evaluasi holdout bersifat ex-ante: `proporsi_akhir_pekan` dan `rata_lama_sewa_hari` baru
diketahui setelah pekan berjalan, jadi pada holdout keduanya diisi rata-rata bulan yang sama
dari data latih, sama seperti saat meramal ke depan. Versi sebelumnya memakai nilai aktual
pekan uji (ex-post) sehingga MAE tercatat 9,04; angka di bawah adalah angka yang realistis.

| Model | MAE (unit) | RMSE | MAPE (%) | MASE | Bias |
|---|---|---|---|---|---|
| Huber (kalender dan level) | 9,69 | 12,14 | 19,27 | 0,638 | 3,15 |
| Ridge (kalender dan level) | 9,98 | 12,33 | 20,08 | 0,657 | 3,82 |
| MA4 (empat pekan) | 12,94 | 15,25 | 25,72 | 0,852 | 1,03 |
| Seasonal Naive (t-52) | 15,33 | 19,94 | 29,31 | 1,009 | 3,87 |

Puncak musim 17 Agustus tertangkap pada minggu yang tepat (offset 0). Dibanding MA4, MAE
Huber lebih rendah 3,25 unit; interval bootstrap selisihnya [+0,07; +5,92] tidak
memuat nol, tetapi uji Diebold-Mariano berkoreksi Harvey, Leybourne, dan Newbold memberi
p 0,067. Keunggulan atas MA4 karena itu nyata pada data ini, tetapi belum kuat secara
statistik. Interval prediksi 90% dihitung dari kuantil residual pekan development
([-21,9; +15,3] unit untuk satu pekan ke depan) dan mencakup 83,3% observasi holdout.

Ramalan empat pekan ke depan:

| Minggu | Unit | Bawah 90% | Atas 90% | Pendapatan (Rp) | Bawah 90% (Rp) | Atas 90% (Rp) |
|---|---|---|---|---|---|---|
| 2026-11-02 | 41 | 20 | 57 | 624.240 | 283.699 | 1.165.225 |
| 2026-11-09 | 41 | 17 | 56 | 613.361 | 272.820 | 1.154.346 |
| 2026-11-16 | 40 | 15 | 54 | 613.188 | 272.647 | 1.154.173 |
| 2026-11-23 | 38 | 13 | 53 | 597.510 | 256.969 | 1.138.495 |

Nilai pada tabel mengikuti `outputs/forecast.json` yang dibaca backend. Nilai desimal sebelum pembulatan tersedia di `outputs/ramalan_4minggu.csv`.

### Ablasi fitur

Model Huber diuji ulang dengan satu kelompok fitur dicopot per konfigurasi, memakai
hyperparameter yang sama dan 30 pekan holdout yang sama. Tidak ada kelompok fitur yang
terbukti signifikan; seluruh interval bootstrap memuat nol.

| Konfigurasi | Fitur | MAE | Delta MAE | p-value DM | Interval 95% |
|---|---|---|---|---|---|
| Penuh (acuan) | 14 | 9,694 | 0,000 |  |  |
| Tanpa Fourier harmonics | 6 | 8,536 | -1,159 | 0,275 | [-2,51; +0,11] |
| Tanpa kalender dan libur | 11 | 10,426 | +0,732 | 0,434 | [-1,61; +3,14] |
| Tanpa perilaku sewa | 12 | 9,150 | -0,544 | 0,367 | [-1,11; +0,06] |
| Tanpa moving average | 13 | 9,703 | +0,009 | 0,743 | [-0,08; +0,07] |

Pemilihan fitur karena itu dipertahankan atas pertimbangan domain, bukan klaim
peningkatan akurasi yang terbukti secara statistik.

Referensi metode: `docs/referensi_forecasting.md`.

## Pemeriksaan otomatis

`.github/workflows/ci.yml` berjalan pada setiap pull request dan pada push ke branch
selain `main`. Empat pemeriksaan:

1. Seluruh skrip di `scripts/` lolos kompilasi.
2. `outputs/model/model_forecast.json` menghasilkan ramalan yang sama dengan `outputs/forecast.json`.
3. Seluruh YAML pada `.github/workflows/` dapat diparse.
4. Tidak ada `.env` atau kredensial yang ikut ter-commit.

Riwayat perubahan hasil dan perbaikan ada di `CHANGELOG.md`.

## Cara menjalankan

Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m ipykernel install --user --name sabana-ds --display-name "Python (Sabana DS)"
jupyter notebook
```

Linux atau macOS:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook
```

Skrip yang membaca basis data memerlukan `.env` di akar repositori. Salin `.env.example`
lalu isi lima variabel. Untuk memeriksa ulang model tanpa basis data:

```
python scripts/predict_forecast.py --cek
```

## Serah terima ke backend

Hasil akhir disalin lewat pull request ke `sabana-docs/integration/ds-outputs/`. Kontrak
kolom, contoh query, dan aturan pemakaian model ada di `docs/integrasi_forecast.md`.
Model tersedia dalam dua bentuk: `model_forecast.json` untuk runtime tanpa scikit-learn
dan `model_forecast.joblib` untuk Python dengan scikit-learn 1.9.1.

## Keterbatasan

- Seluruh angka berasal dari transaksi sintetis. Sebelum dipakai sebagai sistem keputusan riil, model perlu dilatih ulang pada nota transaksi aktual mitra.
- Model dilatih sampai pekan 2026-10-26 dan tidak maju otomatis mengikuti tanggal. Memajukan ramalan menuntut pembangunan ulang dataset dan notebook 03, yang mengubah seluruh metrik.
- Ablasi fitur tidak memisahkan kontribusi tiap kelompok secara signifikan sehingga besaran pengaruh fitur belum dapat dikuantifikasi.
- Fitur eksogen seperti prakiraan cuaca dan jadwal promosi belum tersedia. Variasi mingguan yang tersisa berada di luar jangkauan model.

## Pemilik

Tim Sains Data A26-CS204.
