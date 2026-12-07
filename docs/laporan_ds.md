# Laporan Data Science Capstone Asah 2026

Tim A26-CS204, mitra Sabana Adventure Jombor. Repositori: `asah-capstone-sabana-adv/sabana-data`.

## 1. Ringkasan

Pekerjaan Data Science mencakup enam fitur: skema basis data dan kamus teknis, dataset bahasa untuk tim Gen AI, wrangling transaksi, dasbor, peramalan kebutuhan alat, dan rekap bisnis. Lima di antaranya sudah masuk `main`: fitur 1, 2, 3, 5, dan 6.1. Fitur 4 dan 6.2 berada di branch terpisah dan menjadi porsi anggota lain.

Angka pokok:

| Aspek | Hasil | Sumber |
|---|---|---|
| Skema basis data | 13 tabel, 97 kolom, 9 foreign key | `schema/schema_database_sabana.sql` |
| Pesanan bersih | 2.565 pesanan, 6.090 item, 400 pelanggan | `data/cleaned/` |
| Pendapatan pesanan kembali | Rp115.972.500 dari 2.455 pesanan, 7.705 unit | `outputs/ringkasan_rekap_pendapatan.json` |
| Dataset bahasa | 750 chat, 432 istilah, 864 pasangan berlabel | `data/raw/`, `data/processed/` |
| Model peramalan | Huber, MAE 9,69 unit, MASE 0,638, cakupan interval 83,3% | `outputs/metrik_holdout_forecasting.csv` |
| Peramalan 4 pekan | 41, 41, 40, 38 unit mulai 2 November 2026 | `outputs/forecast.json` |

Satu hal yang perlu dibaca hati-hati: validasi ramalan. Transaksi 7 November sampai 6 Desember 2026 diisi 59 pesanan sintetis agar dashboard punya data terbaru, dan pesanan itu ditandai di kolom `catatan`. Perbandingan dengan ramalan memakai data sintetis lanjutan, bukan nota riil mitra. Rinciannya di bagian 9.

## 2. Mitra dan masalah

Sabana Adventure Jombor menyewakan alat camping dan kegiatan luar ruang di Sleman. Kanal penjualannya toko fisik dan WhatsApp Business. Toko buka 08.00 sampai 21.00 dengan lima pegawai, tanpa komputer kasir.

Wawancara 21 Oktober 2026 mencatat tiga keluhan:

1. Saat ramai, chat WhatsApp ditunda karena pegawai melayani antrean. Balasan dikirim setelah toko sepi.
2. Barang yang sudah dibooking belum siap ketika pelanggan datang karena penyewa sebelumnya terlambat mengembalikan atau barang masih dicuci.
3. Satu pesanan dicatat dua kali, dari WhatsApp ke buku lalu ke nota rangkap dua. Risiko salah jumlah naik saat ramai.

Prioritas mitra: pencatatan dan perekapan pesanan yang terpusat dan bisa dilacak, dengan ukuran keberhasilan waktu pencatatan per pesanan dan berkurangnya kesalahan catat.

## 3. Ruang lingkup

| Fitur | Isi | Status |
|---|---|---|
| 1. Basis data | Skema relasional 13 tabel, kamus teknis, ERD | Selesai |
| 2. Data berlabel | Chat sintetis WhatsApp dan pasangan teks ke alat untuk tim Gen AI | Selesai |
| 3. Wrangling | Generator transaksi, assessing, cleaning, pipeline harian | Selesai |
| 4. Dasbor | Ringkasan bisnis dan sematan ke panel admin | Branch terpisah |
| 5. Peramalan | Kebutuhan unit per pekan, evaluasi, ekspor model | Selesai |
| 6. Rekap bisnis | Pendapatan (6.1) dan pengeluaran (6.2) | 6.1 selesai, 6.2 branch terpisah |

Pembagian peran mengikuti lembar fitur 4 November. Porsi Data Engineer, Data Analyst, dan Data Scientist di repositori ini dijelaskan di README.

## 4. Sumber dan struktur data

Tidak ada nota mitra yang bisa didigitasi dalam jumlah memadai sehingga transaksi dibangkitkan secara sintetis dan diberi label `sintetis` di setiap tabel. Generator meniru tarif, kalender, dan pola musim toko: ramai akhir pekan, puncak musim kemarau, durasi sewa dua hari.

Skema berisi 13 tabel: kategori, alat, pelanggan, pegawai, pesanan, item pesanan, jaminan, pengeluaran, rekap stok harian, riwayat kondisi stok, riwayat ekstraksi AI, dan dua tabel pendukung. Total 97 kolom dan 9 foreign key. Kolom `stok_tersedia` adalah generated column sehingga ketersediaan per tanggal dihitung dari pesanan aktif, bukan dari angka stok yang berkurang.

Tabel bersih yang dipakai analisis:

| Berkas | Baris |
|---|---|
| `clean_transaksi_pesanan.csv` | 2.565 |
| `clean_transaksi_item_pesanan.csv` | 6.090 |
| `clean_transaksi_jaminan.csv` | 2.461 |
| `clean_transaksi_pelanggan.csv` | 400 |
| `clean_transaksi_pengeluaran.csv` | 580 |

Dua aturan yang memengaruhi semua angka:

- Pendapatan dihitung dari pesanan berstatus `DIKEMBALIKAN`, sesuai arti "sudah dikembalikan" pada lembar fitur. Status `BATAL` tidak dihitung, `DIAJUKAN` juga tidak karena belum menjadi pesanan sah.
- Nomor WhatsApp disimpan dalam format `62...` agar cocok dengan `wa.me`. Tampilan `08...` menjadi urusan frontend.

Batas historis rekap di repositori 16 November 2026, dengan transaksi terakhir 6 November 2026. Basis data dev sudah dilengkapi 59 pesanan sintetis untuk 7 November sampai 6 Desember 2026, ditandai `catatan = 'backfill sintetis 2026-12-06'`, supaya dashboard dan uji ramalan punya data terbaru. CSV bersih di repositori belum ikut diperbarui karena pipeline belum dijalankan ulang.

## 5. Wrangling dan otomatisasi

Alur di notebook `01_wrangling_data_transaksi.ipynb`:

1. **Gathering.** Lima tabel transaksi diambil dari basis data, lalu diprofilkan: tipe kolom, rentang tanggal, jumlah nilai kosong.
2. **Assessing.** Pemeriksaan nilai kosong, duplikat primary key, integritas referensi antartabel, format tanggal, dan konsistensi enumerasi status.
3. **Cleaning.** Tanggal diseragamkan ke ISO 8601, status dipetakan ke enumerasi baku, nomor WhatsApp dinormalkan ke `62...`, nama alat diselaraskan dengan katalog, dan durasi sewa di luar rentang wajar diperiksa.
4. **Output.** Lima CSV bersih di `data/cleaned/`, ditambah rekap pendapatan di `outputs/`.

Pipeline harian menjalankan tiga langkah: wrangling ke CSV, penulisan snapshot stok harian, lalu pembaruan tabel `forecast_mingguan`. Jadwalnya `0 17 * * *` UTC, yang berarti 00.00 WIB. Tanggal dihitung dengan zona waktu WIB karena runner GitHub memakai UTC. Pipeline berjalan `--apply`; mode bawaan adalah dry-run.

CI terpisah berjalan pada setiap pull request: kompilasi semua skrip, pemeriksaan bahwa `model_forecast.json` mereproduksi `forecast.json`, parse workflow YAML, dan pemeriksaan tidak ada kredensial atau `.env` yang ikut ter-commit.

## 6. Analisis bisnis

Tiga pertanyaan dijawab di `docs/insight_bisnis.md`:

1. **Kapan permintaan memuncak?** Agustus menerima 2,38 kali pesanan Februari. Juni sampai September menyerap 45,3% pesanan dan 44,9% pendapatan. Pengambilan menumpuk Kamis sampai Sabtu (73,5%), dengan Jumat sendiri 35,1%.
2. **Alat apa yang menanggung permintaan?** Tenda 10,1% unit tetapi 37,1% pendapatan. Alat tidur 19,2% unit dan 7,8% nilai. Lima alat teratas menyumbang 36,0% nilai item.
3. **Seberapa mendadak pesanan masuk?** Median jarak booking ke pengambilan 1 hari. Sebanyak 35,0% dipesan pada hari pengambilan, dan 65,4% dalam 24 jam terakhir. Pembatalan 4,05%, senilai Rp4.885.500.

Rekomendasi yang diturunkan: stok per musim, penguatan shift Jumat, konfirmasi H-1 tanpa uang muka, cuci sebagai bagian ketersediaan (laundry 31,3% pengeluaran), ketersediaan alat pendamping, dan pemakaian ramalan 4 pekan untuk persiapan.

## 7. Dataset bahasa untuk tim Gen AI

Tim Gen AI meminta chat mentah, bukan data berlabel. Isi dataset:

- 750 chat sintetis: 500 mengikuti format booking toko, 250 bergaya percakapan bebas.
- 432 istilah alat dari katalog 48 alat, dipakai untuk variasi penyebutan.
- 864 pasangan teks ke alat resmi sebagai ground truth, dibagi 682 untuk belajar dan 182 untuk uji, dipisah per frasa inti agar tidak ada pasangan mirip yang menyeberang.
- 750 chat dibagi 600 latih dan 150 uji.

Semua baris memuat `sumber_data: sintetis`. Larangan penggunaan data tanpa penjelasan asal dan larangan menyajikan data sintetis sebagai data nyata dijawab dengan label ini di setiap berkas.

## 8. Peramalan kebutuhan alat

**Data.** Deret mingguan 148 pekan, 1 Januari 2024 sampai 26 Oktober 2026. Target: jumlah unit alat disewa per pekan dan pendapatan sewa per pekan.

**Fitur.** 14 fitur dalam tiga kelompok: kalender (libur nasional, musim pendakian, pekan 17 Agustus, proporsi pengambilan akhir pekan, rata-rata durasi sewa), 8 suku Fourier dengan periode 52,1775 pekan, dan moving average 4 pekan.

**Model.** Huber dipilih sebagai model final sebelum holdout dibuka, dengan Ridge, Gradient Boosting, Holt damped trend, MA4, seasonal naive, naive, dan blend NNLS sebagai pembanding.

**Evaluasi.** Holdout 30 pekan terakhir dengan protokol rolling-origin. Dua fitur perilaku sewa baru diketahui setelah pekan berjalan, jadi di holdout keduanya diisi rata-rata bulan yang sama dari data latih. Ini membuat angka holdout mengukur kondisi pemakaian sebenarnya, bukan kondisi ideal.

| Model | MAE | RMSE | MAPE | MASE |
|---|---|---|---|---|
| Huber | 9,69 | 12,14 | 19,3% | 0,638 |
| Ridge | 9,98 | 12,33 | 20,1% | 0,657 |
| MA4 | 12,94 | 15,25 | 25,7% | 0,852 |
| Seasonal naive | 15,33 | 19,94 | 29,3% | 1,009 |

Huber lebih rendah 3,25 unit dari MA4. Interval bootstrap selisih MAE [+0,07; +5,92] tidak memuat nol, tetapi uji Diebold-Mariano berkoreksi Harvey-Leybourne-Newbold memberi p 0,067. Keunggulannya nyata pada data ini, belum kuat secara statistik pada taraf 5%.

Cakupan interval 90% pada holdout 83,3%, di bawah nominal. Interval layak dibaca sebagai rentang kasar, bukan jaminan.

**Ablasi fitur.** Tidak ada kelompok fitur yang signifikan pada 30 pekan holdout. Mencopot kalender dan libur menaikkan MAE 0,73 unit (p 0,434). Mencopot Fourier justru menurunkan MAE 1,16 unit (p 0,275). Mencopot perilaku sewa menurunkan 0,54 unit (p 0,367). `ma4` tidak berpengaruh (p 0,743). Pemilihan fitur karena itu mengikuti pertimbangan domain dan hasil holdout, bukan klaim bahwa setiap kelompok terbukti berguna.

**Keluaran.** `forecast.json` memuat ramalan 4 pekan beserta interval dan metrik. `model_forecast.json` memuat koefisien, scaler, kalender bulanan, dan nilai terakhir sehingga backend bisa memprediksi tanpa scikit-learn. `model_forecast.joblib` untuk Python. `predict_forecast.py --cek` membuktikan dua bentuk model menghasilkan ramalan yang sama.

## 9. Validasi di luar sampel

Ada dua sumber aktual, dan keduanya sintetis:

1. Snapshot repositori, berhenti 6 November 2026. Pekan 2026-11-02 hanya tercatat 5 dari 7 hari.
2. Basis data dev setelah backfill, mencakup sampai 6 Desember 2026. Pesanan hasil backfill ditandai di kolom `catatan`.

Perbandingan memakai pesanan backfill saja karena pesanan lama di pekan 11-16 dan 11-23 berasal dari pengujian fitur dengan volume tidak wajar (12 pesanan, 75 unit dalam satu pekan).

| Pekan | Hari | Ramalan | Aktual backfill | Galat | Di dalam interval 90% |
|---|---|---|---|---|---|
| 2026-11-02 | 2 | 41 | 16 | tidak dihitung | ya |
| 2026-11-09 | 7 | 41 | 54 | +13 | ya, batas atas 56 |
| 2026-11-16 | 7 | 40 | 46 | +6 | ya |
| 2026-11-23 | 7 | 38 | 30 | -8 | ya |

Tiga pekan lengkap memberi MAE 9,0 unit, dekat dengan MAE holdout 9,69. Semua aktual masuk interval 90%.

Angka ini tidak boleh dibaca sebagai bukti akurasi di toko nyata. Pesanan backfill dibangkitkan oleh generator yang sama dengan data latih, jadi yang diukur adalah apakah model mengikuti pola generator, bukan apakah model memprediksi permintaan Sabana. Yang bisa disimpulkan: pipeline berjalan, ramalan konsisten dengan pola yang dipelajari, dan intervalnya menampung aktual.

Untuk akurasi nyata, transaksi harus berasal dari nota mitra. Setelah itu jalankan kueri berikut dan bandingkan dengan `outputs/forecast.json`:

```
SELECT p.tanggal_ambil, COUNT(DISTINCT p.id_pesanan) pesanan, SUM(i.jumlah_sewa) unit
FROM pesanan p LEFT JOIN item_pesanan i ON i.id_pesanan = p.id_pesanan
WHERE p.status_sewa IN ('DISIAPKAN','DIAMBIL','DIKEMBALIKAN')
  AND p.tanggal_ambil BETWEEN '2026-11-02' AND '2026-11-29'
GROUP BY p.tanggal_ambil;
```

Jangan menjalankan ulang notebook 03 hanya untuk mengejar tanggal karena holdout bergeser dan semua metrik yang dilaporkan berubah.

## 10. Keterbatasan

- Semua transaksi sintetis. Model dan rekomendasi perlu dilatih ulang pada nota asli mitra sebelum dipakai untuk keputusan uang.
- Model berhenti di pekan 26 Oktober 2026 dan tidak maju sendiri. Memajukan ramalan menuntut pembangunan ulang dataset dan notebook 03.
- Ablasi tidak memisahkan kontribusi tiap kelompok fitur secara signifikan sehingga besaran pengaruh fitur belum bisa dikuantifikasi.
- Fitur eksogen seperti cuaca dan jadwal promosi belum tersedia.
- Cakupan interval 83,3% pada holdout, di bawah target 90%.
- Rekap pengeluaran (fitur 6.2) belum masuk `main` sehingga rasio biaya di laporan ini hanya konteks, bukan analisis margin.

## 11. Artefak dan cara menjalankan

| Berkas | Isi |
|---|---|
| `schema/schema_database_sabana.sql` | DDL 13 tabel, 9 foreign key |
| `docs/schema_kamus_teknis.md` | Tipe, nullability, default, key per kolom |
| `docs/erd_sabana.md` | ERD dan penjelasan relasi |
| `docs/insight_bisnis.md` | Masalah, pertanyaan bisnis, rekomendasi |
| `docs/integrasi_forecast.md` | Kontrak tabel dan cara backend memakai ramalan |
| `docs/referensi_forecasting.md` | Rujukan metode dengan DOI |
| `notebooks/01` sampai `03` | Wrangling, rekap pendapatan, peramalan |
| `scripts/pipeline_cleansing_automation.py` | Pipeline tiga langkah |
| `scripts/validasi_ramalan.py` | Perbandingan ramalan dengan aktual |
| `outputs/` | Ramalan, metrik, ablasi, gambar evaluasi |

Menjalankan:

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts/pipeline_cleansing_automation.py --dry-run
.venv\Scripts\python scripts/predict_forecast.py --cek
.venv\Scripts\python scripts/validasi_ramalan.py
```

Skrip yang menyentuh basis data membaca kredensial dari `.env`, yang tidak ikut di-commit.
