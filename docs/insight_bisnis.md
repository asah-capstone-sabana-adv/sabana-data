# Insight Bisnis Sabana Adventure Jombor

Dokumen ini menjawab Main Quest Data Science: masalah mitra, pertanyaan bisnis, dan rekomendasi dari data. Angka dihitung dari `data/cleaned/` (2.565 pesanan, 1 Januari 2024 sampai batas historis 16 November 2026) dan `data/processed/dataset_forecasting_mingguan_sabana.csv` (148 pekan). Seluruh transaksi sintetis dan berlabel `sintetis` di setiap tabel.

## 1. Masalah mitra

Wawancara 21 Oktober 2026 mencatat tiga keluhan pegawai toko:

1. Saat ramai, chat WhatsApp ditunda karena pegawai melayani antrean di toko. Balasan baru dikirim ketika toko sepi.
2. Barang yang sudah dibooking kadang belum siap ketika pelanggan datang karena penyewa sebelumnya terlambat mengembalikan atau barang masih dicuci. Pegawai lalu mencari unit pengganti.
3. Satu pesanan dicatat dua kali, dari WhatsApp ke buku lalu ke nota rangkap dua. Saat ramai, risiko salah jumlah barang naik.

Ketiganya soal waktu dan ketersediaan, bukan harga. Pertanyaan di bagian 2 karena itu diarahkan ke kapan permintaan datang, barang apa yang menahan permintaan, dan seberapa mendadak pesanan masuk.

## 2. Pertanyaan bisnis

- **P1.** Kapan permintaan memuncak dan berapa besar lonjakannya dibanding bulan biasa?
- **P2.** Alat dan kategori mana yang menanggung permintaan itu, dan mana yang menyumbang pendapatan terbesar?
- **P3.** Seberapa mendadak pesanan masuk dan seberapa sering batal?

## 3. Jawaban

### P1. Puncak permintaan

Rata-rata pesanan per bulan pada 2024 dan 2025: Agustus 108,5; Juni 96; Juli 91,5; September 88,5; Maret dan Mei 74,5; Februari 45,5. Agustus menerima 2,38 kali pesanan Februari.

Juni sampai September menyerap 1.113 pesanan (45,3%) dan Rp52.041.000, atau 44,9% dari total pendapatan Rp115.972.500. Hampir separuh pesanan setahun datang dari empat bulan itu.

Hari pengambilan menumpuk di sekitar akhir pekan: Jumat 862 pesanan, Sabtu 573, Kamis 369, Minggu 232, Senin 144, Selasa 141, Rabu 134. Kamis sampai Sabtu mencakup 1.804 pesanan (73,5%). Jumat sendirian 35,1%.

Pada level pekan, median 48,5 unit dengan p90 75 unit. Pekan terbesar 126 unit, hampir tiga kali median.

### P2. Alat yang menanggung permintaan

| Kategori | Unit | Pendapatan | Porsi nilai | Rata-rata per unit |
|---|---|---|---|---|
| Tenda | 776 | Rp43.018.000 | 37,1% | Rp55.436 |
| Masak & Makan | 1.956 | Rp21.676.000 | 18,7% | Rp11.082 |
| Furnitur & Aksesori | 957 | Rp12.360.000 | 10,7% | Rp12.915 |
| Carrier & Tas | 658 | Rp12.221.500 | 10,5% | Rp18.574 |
| Sepatu & Pakaian | 765 | Rp10.347.500 | 8,9% | Rp13.526 |
| Alat Tidur | 1.479 | Rp9.015.000 | 7,8% | Rp6.095 |

Tenda hanya 10,1% dari 7.705 unit yang disewa, tetapi menyumbang 37,1% pendapatan. Alat tidur sebaliknya: 19,2% unit, 7,8% nilai. Dua kategori lain, Shelter & Camp dan Penerangan, masing-masing 4,8% dan 1,5% nilai.

Lima alat teratas menyumbang 36,0% nilai item. Puncaknya Tenda Tendaki Borneo / Java 4 dengan Rp14.020.000 dari 292 unit, atau 12,1% pendapatan.

### P3. Mendadak atau terencana

Median jarak antara booking dan pengambilan hanya 1 hari. Sebanyak 860 pesanan (35,0%) dipesan pada hari pengambilan, 745 pesanan (30,3%) sehari sebelumnya. Totalnya 65,4% masuk dalam 24 jam terakhir.

Durasi sewa median 2 hari dan 1.593 dari 2.455 pesanan (64,9%) tepat 2 hari. Ini sesuai dengan aturan toko bahwa 2 hari dihitung 1 hari sewa.

Pesanan batal 104 (4,05%) dengan nilai Rp4.885.500. Tanpa uang muka, pembatalan baru ketahuan saat pelanggan tidak datang.

## 4. Rekomendasi

**a. Siapkan stok per musim, bukan rata sepanjang tahun.** Tambah unit tenda dan alat tidur sebelum Juni karena Juni sampai September menanggung 45,3% pesanan. Puncak Agustus 2,38 kali Februari sehingga jumlah pegawai dan stok rak sebaiknya mengikuti pola itu, bukan rata-rata tahunan.

**b. Perkuat Jumat pagi.** Sepertiga pengambilan terjadi hari Jumat, dan 73,5% dalam rentang Kamis sampai Sabtu. Dua pegawai fokus serah terima, satu memegang chat, satu menyiapkan alat yang dicuci. Barang yang kembali Minggu sebaiknya langsung masuk cucian malam supaya siap Kamis.

**c. Konfirmasi H-1 untuk semua booking.** 35,0% pesanan dibuat pada hari pengambilan, jadi ketersediaan harus akurat per tanggal, bukan per hari ini. Pengingat H-1 memberi kesempatan pelanggan membatalkan lebih awal sehingga unit bisa ditawarkan ke penyewa lain. Ini menekan kerugian dari 4,05% pembatalan tanpa perlu uang muka.

**d. Perlakukan cuci sebagai bagian dari ketersediaan.** Laundry menyerap Rp17.381.000, atau 31,3% dari Rp55.494.000 pengeluaran, dengan 233 transaksi. Karena durasi sewa median 2 hari, keterlambatan cuci langsung mengurangi unit yang bisa disewakan akhir pekan.

**e. Jaga ketersediaan alat pendamping, bukan hanya tenda.** Alat tidur dan alat masak menyumbang 26,5% nilai dan sering dipinjam bersama tenda. Item murah seperti matras dan sleeping bag sering dianggap aman, padahal jumlah unitnya yang menahan pesanan rombongan.

**f. Pakai ramalan 4 pekan untuk menyiapkan, bukan memutuskan beli.** Median 48,5 unit per pekan dan p90 75 unit memberi rentang persiapan. Notebook 03 menghasilkan `forecast.json` dan tabel `forecast_mingguan` yang bisa dibaca backend tanpa menjalankan model.

## 5. Batas pembacaan

- Data sintetis. Polanya mengikuti asumsi generator (musim kemarau, akhir pekan, durasi 2 hari), jadi angka ini menunjukkan pola pada data, bukan bukti perilaku pelanggan nyata.
- Hanya 399 pelanggan di data dan 99,0% punya lebih dari satu pesanan. Itu artefak sintetis dan bukan retensi nyata sehingga tidak dipakai sebagai temuan.
- Rekap pendapatan memakai pesanan berstatus `DIKEMBALIKAN`. Lima pesanan masih `DIAMBIL` dan satu `DISIAPKAN` saat snapshot, jadi tidak masuk angka.
- Pengeluaran Rp55.494.000 mencakup pembelian alat Rp11.081.000. Rasio 47,9% terhadap pendapatan bukan margin karena pembelian alat adalah belanja modal.
- Data berhenti 16 November 2026. Ramalan berhenti 23 November dan tidak maju sendiri; memajukannya berarti membangun ulang dataset dan notebook 03.

## 6. Sumber angka

- `data/cleaned/clean_transaksi_pesanan.csv`, `clean_transaksi_item_pesanan.csv`, `clean_transaksi_pengeluaran.csv`
- `data/processed/dataset_forecasting_mingguan_sabana.csv`
- `outputs/ringkasan_rekap_pendapatan.json`, `outputs/metrik_holdout_forecasting.csv`
- `notebooks/01_wrangling_data_transaksi.ipynb`, `02_rekap_pendapatan.ipynb`, `03_forecasting_peramalan_mingguan.ipynb`
