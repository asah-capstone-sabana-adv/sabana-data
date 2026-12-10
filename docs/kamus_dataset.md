# Kamus Data Dataset Sabana

Sub-fitur 2.2. Pemilik: Naufal. Cadangan: Akbar. Pembaruan terakhir: 2026-12-06.

Dokumen ini menjelaskan isi tiap kolom pada **berkas dataset** di repositori `sabana-data`, cara
berkas itu dibuat, dan aturan memakainya. Kolom tabel basis data dijelaskan terpisah di
[`kamus_data.md`](kamus_data.md).

Semua dataset di bawah ini **sintetis**: dibangkitkan dengan seed 42 dari katalog 48 alat resmi,
bukan chat atau nota riil pelanggan. Kolom `sumber_data` bernilai `sintetis` pada setiap berkas yang
memilikinya. Enkoding UTF-8, pemisah CSV koma, desimal titik.

## Daftar berkas

| Kelompok | Berkas | Baris | Dibuat oleh | Dipakai oleh |
|---|---|---|---|---|
| Chat berlabel | `data/raw/chat_whatsapp_sintetis.jsonl` | 750 chat | pembangkit chat | layanan AI (evaluasi ekstraksi) |
| | `data/processed/chat_whatsapp_train.jsonl` | 600 chat | `split_labeled_dataset.py` | layanan AI (latih/aturan) |
| | `data/processed/chat_whatsapp_test.jsonl` | 150 chat | `split_labeled_dataset.py` | layanan AI (uji) |
| Istilah alat | `data/raw/istilah_alat.csv` | 432 frasa | pelabelan manual (Akbar, Naufal) | bahan pasangan berlabel |
| Pasangan berlabel | `data/processed/dataset_ground_truth_chat_sabana.csv` | 864 pasangan | `split_labeled_dataset.py` | acuan lengkap |
| | `data/processed/dataset_chat_train.csv` | 682 pasangan | `split_labeled_dataset.py` | latih model pencocokan nama alat |
| | `data/processed/dataset_chat_test.csv` | 182 pasangan | `split_labeled_dataset.py` | uji model pencocokan nama alat |
| Transaksi bersih | `data/cleaned/clean_transaksi_*.csv` | 5 berkas | `wrangle_transactions.py` | notebook 02, 04, dasbor lokal |
| Deret waktu | `data/processed/dataset_forecasting_mingguan_sabana.csv` | 148 pekan | `build_weekly_forecasting_dataset.py` | notebook 03 |
| Hasil rekap | `outputs/rekap_pendapatan_*.csv`, `outputs/rekap_pengeluaran_*.csv` | lihat bagian 6 | notebook 02, 04 | backend, laporan |

---

## 1. Chat WhatsApp berlabel (`*.jsonl`)

Satu baris JSON = satu chat pemesanan beserta jawaban benarnya (label). Dipakai untuk menguji
apakah ekstraksi AI menghasilkan pesanan yang sama dengan label.

| Field | Tipe | Arti | Aturan / nilai |
|---|---|---|---|
| `id` | string | Kode chat | `chat-NNN`, unik. `chat-001`…`chat-375` dilabeli Akbar, `chat-376`…`chat-750` dilabeli Naufal |
| `today` | string (YYYY-MM-DD) | Tanggal "hari ini" saat chat dikirim | Acuan untuk tanggal relatif seperti "besok", "lusa" |
| `kind` | string | Gaya penulisan | `format_toko` (500; memakai template booking toko) atau `casual` (250; bahasa bebas) |
| `text` | string | Isi chat mentah | Boleh berisi typo, singkatan, emoji, baris kosong |
| `tags` | array string | Kesulitan yang sengaja dimasukkan | Lihat tabel tag. Satu chat bisa punya beberapa tag |
| `order.customer_name` | string, opsional | Nama pelanggan yang benar | Ada pada 552 chat; tidak ada bila chat tidak menyebut nama |
| `order.pickup_date` | string/null, opsional | Tanggal ambil yang benar | YYYY-MM-DD; `null` bila chat tidak menyebut tanggal (tag `tanggal_hilang`) |
| `order.return_date` | string, opsional | Tanggal kembali | Hanya 33 chat yang menyebutnya |
| `order.items[].nama` | string | Nama alat yang benar | Persis `alat.nama_alat` di katalog, **kecuali** item dengan `catatan = tidak_ada` |
| `order.items[].jumlah` | int/null | Jumlah unit | `null` bila chat tidak menyebut jumlah (tag `atribut_kosong`); jangan diisi 1 secara otomatis saat evaluasi |
| `order.items[].catatan` | string, opsional | Penanda khusus | `tidak_ada`: barang yang diminta tidak dijual toko (174 item, mis. "tenda beach", "jas hujan"); `nama` berisi teks asli pelanggan |

**Tag kesulitan**

| Tag | Jumlah chat | Arti |
|---|---|---|
| `qty_format` | 616 | Jumlah ditulis beragam: `x3`, `(4)`, `2 buah`, `1x` |
| `atribut_kosong` | 457 | Ada atribut yang tidak disebut (jumlah, nama, atau tanggal) |
| `qty_vs_size` | 415 | Angka yang bukan jumlah: ukuran sepatu, liter carrier, kapasitas tenda ("tenda 8 orang") |
| `tanggal_variasi` | 301 | Tanggal relatif atau format lain ("lusa", "11 Oktober") |
| `singkatan` | 271 | Singkatan alat ("sb tebal", "nesting 308") |
| `casual` | 250 | Tanpa template toko |
| `typo` | 231 | Salah ketik nama alat |
| `item_tidak_ada` | 154 | Meminta barang yang tidak ada di katalog |
| `tanggal_hilang` | 150 | Tidak menyebut tanggal ambil |
| `judul_diubah` | 134 | Template toko dimodifikasi pelanggan (urutan atau teks baris judul berbeda) |

**Pembagian latih/uji chat.** 80:20 berstrata per `kind` dan per paruh pelabel (Akbar/Naufal),
seed 42. Hasil: 600 latih, 150 uji. Sebelum dibagi, skrip memastikan setiap `items[].nama` (selain
`tidak_ada`) ada di katalog live.

Contoh satu baris (dipersingkat):

```json
{"id": "chat-001", "today": "2026-11-14", "kind": "format_toko",
 "text": "…tanggal ambil…: 19-11-2026 jam 07.00 pagi\nNama…: Rina\n…1. sepatu uk 40\n2. tenda pramuka warna krem 4 buah…",
 "tags": ["atribut_kosong", "judul_diubah", "qty_format", "qty_vs_size"],
 "order": {"customer_name": "Rina", "pickup_date": "2026-11-19",
           "items": [{"nama": "Sepatu Hiking Gunung (Karrimor, Rei, Cotrek)", "jumlah": null},
                     {"nama": "Tenda Prisma Pramuka", "jumlah": 4}]}}
```

Perhatikan `sepatu uk 40`: angka 40 adalah ukuran, jadi `jumlah` bernilai `null`, bukan 40.

## 2. Istilah alat (`data/raw/istilah_alat.csv`)

Daftar cara pelanggan menyebut setiap alat. Bahan mentah untuk pasangan berlabel.

| Kolom | Tipe | Arti | Aturan | Contoh |
|---|---|---|---|---|
| `id_alat` | string | Alat yang dimaksud | Harus ada di `alat.id_alat`; 48 alat terwakili | `AKS-01` |
| `frasa` | string | Sebutan pelanggan | Huruf kecil, unik di seluruh berkas (432 frasa unik) | `trekpole` |

## 3. Pasangan berlabel (`dataset_ground_truth_chat_sabana.csv`, `dataset_chat_train.csv`, `dataset_chat_test.csv`)

Satu baris = satu tulisan pelanggan dan alat yang benar. Dipakai melatih dan menguji pencocokan nama
alat (fuzzy, TF-IDF, ranker) di `sabana-ai`.

| Kolom | Tipe | Arti | Aturan | Contoh |
|---|---|---|---|---|
| `id_pasangan` | int | Nomor pasangan | Unik 1..864, sama di ketiga berkas | `2` |
| `teks_mentah_chat` | string | Tulisan pelanggan | **Fitur masukan model** | `sewa trekking pole` |
| `id_alat` | string | Kode alat benar | **Label target**; 48 kelas | `AKS-01` |
| `nama_alat_resmi` | string | Nama katalog dari `id_alat` | Hanya untuk dibaca manusia; jangan dipakai sebagai fitur (bocor label) | `Trekking Pole Forclaz / Naturehike` |
| `kategori` | string | Kategori alat | 8 nilai; boleh dipakai analisis galat per kategori, bukan fitur | `Furnitur & Aksesori` |
| `tipe_variasi` | string | Bentuk tulisan | `nama_informal` (frasa saja) atau `kalimat_sewa` (frasa diawali "sewa ", "mau sewa ", "ready ", "ada ", "booking ") | `kalimat_sewa` |
| `split` | string | Kelompok | `train` atau `test`. Hanya ada di berkas train/test | `train` |

**Cara pembentukan.** Setiap frasa di `istilah_alat.csv` menghasilkan dua pasangan: frasa apa adanya
(`nama_informal`) dan frasa dengan awalan sewa acak (`kalimat_sewa`). 432 × 2 = 864 pasangan.

**Aturan pembagian (anti-bocor).** Pembagian 80:20 dilakukan **per alat** dan **per inti frasa**:
awalan sewa dibuang dulu, lalu semua pasangan dengan inti frasa yang sama masuk ke sisi yang sama.
Jadi "trekpol naturehike" dan "mau sewa trekpol naturehike" selalu sama-sama di `test`. Tidak ada
inti frasa yang muncul di latih dan uji sekaligus. Hasil 682 latih, 182 uji, seed 42.

**Cara pakai yang benar.**
- Latih hanya dengan `dataset_chat_train.csv`; laporkan metrik dari `dataset_chat_test.csv`.
- Jangan memilih hyperparameter dengan melihat skor test; gunakan validasi silang di dalam train.
- Untuk evaluasi per alat, kelompokkan menurut `id_alat`; beberapa alat hanya punya 1-2 inti frasa di test.

## 4. Transaksi bersih (`data/cleaned/`)

Hasil wrangling `wrangle_transactions.py` (notebook 01) dari basis data. Kolom sama dengan tabel di
`kamus_data.md`, **ditambah kolom turunan** berikut supaya analisis tidak perlu join ulang.

| Berkas | Baris | Kolom tambahan dibanding tabel DB |
|---|---|---|
| `clean_transaksi_pesanan.csv` | 2.565 | `nama_pelanggan`, `asal_wilayah` (dari `pelanggan`), `durasi_hari` (= `tanggal_kembali − tanggal_ambil + 1`), `sumber_data`. Tanpa `catatan` |
| `clean_transaksi_item_pesanan.csv` | 6.090 | `nama_alat`, `kategori` (dari `alat`/`kategori`), `sumber_data`. Tanpa `catatan` |
| `clean_transaksi_jaminan.csv` | 2.461 | `sumber_data` |
| `clean_transaksi_pelanggan.csv` | 400 | `sumber_data`. Hanya pelanggan yang punya pesanan |
| `clean_transaksi_pengeluaran.csv` | 580 | `sumber_data` |

Pemeriksaan yang dijalankan skrip (gagal = skrip berhenti): tidak ada nilai kosong pada kolom
wajib, tidak ada primary key ganda, `tanggal_kembali` tidak lebih awal dari `tanggal_ambil`, tidak ada
baris yatim (pesanan tanpa pelanggan, item/jaminan tanpa pesanan, item/pengeluaran dengan `id_alat`
di luar katalog), `total_biaya` sama dengan Σ `subtotal`, dan semua enum sah. Pembersihan: hanya
pesanan dengan `tanggal_ambil` ≤ batas historis 2026-11-16, spasi berlebih dipangkas, tanggal
diseragamkan ke ISO, nomor WhatsApp dinormalkan ke `62…`, dan `ukuran` kosong diisi `ALL`.
Status pesanan di berkas bersih: `DIKEMBALIKAN` 2.455, `BATAL` 104, `DIAMBIL` 5, `DISIAPKAN` 1.

## 5. Deret waktu mingguan (`dataset_forecasting_mingguan_sabana.csv`)

Satu baris = satu pekan Senin-Minggu, 2024-01-01 s/d 2026-10-26 (148 pekan). Pekan dihitung dari
`tanggal_ambil` pesanan berstatus `DISIAPKAN`, `DIAMBIL`, atau `DIKEMBALIKAN`. Dipakai notebook 03 untuk model peramalan.

| Kolom | Tipe | Peran | Arti | Contoh |
|---|---|---|---|---|
| `minggu_ke` | int | indeks | Nomor urut pekan, mulai 1 | `1` |
| `tanggal_senin` | date | indeks | Senin awal pekan | `2024-01-01` |
| `tahun` | int | fitur kalender | Tahun dari `tanggal_senin` | `2024` |
| `bulan` | int | fitur kalender | Bulan 1-12 dari `tanggal_senin` | `1` |
| `is_musim_pendakian` | 0/1 | fitur kalender | 1 bila bulan Juni-September (kemarau, musim ramai) | `0` |
| `jumlah_hari_libur` | int | fitur kalender | Hari libur nasional/cuti bersama dalam pekan (kalender 2024-2026 di skrip) | `1` |
| `is_minggu_17_agustus` | 0/1 | fitur kalender | 1 bila pekan memuat 17 Agustus | `0` |
| `target_total_transaksi` | int | target alternatif | Jumlah pesanan pekan itu | `14` |
| `target_unit_alat_disewa` | int | **target utama** | Total unit disewa | `42` |
| `proporsi_akhir_pekan` | float 0-1 | fitur perilaku | Porsi pesanan yang diambil Jumat-Minggu. **Baru diketahui setelah pekan berjalan**: saat meramal diisi rata-rata bulan yang sama dari data latih | `0.6429` |
| `rata_lama_sewa_hari` | float | fitur perilaku | Rata-rata durasi sewa (hari, inklusif). Perlakuan sama dengan `proporsi_akhir_pekan` | `2.21` |
| `target_pendapatan_sewa` | float | target kedua | Σ `total_biaya` pesanan pekan itu (Rupiah) | `582000.0` |
| `unit_tenda` | int | rincian | Unit kategori Tenda | `3` |
| `unit_carrier` | int | rincian | Unit kategori Carrier & Tas | `2` |
| `unit_alat_masak` | int | rincian | Unit kategori Masak & Makan | `14` |
| `unit_perlengkapan_tidur` | int | rincian | Unit kategori Alat Tidur | `6` |
| `sumber_data` | string | metadata | `sintetis` | `sintetis` |

Catatan: keempat kolom `unit_*` hanya mencakup 4 dari 8 kategori, sehingga jumlahnya lebih kecil dari
`target_unit_alat_disewa`. Pembagian evaluasi kronologis: 114 pekan development, 30 pekan holdout.
Jangan mengacak baris; model deret waktu harus dilatih dengan data yang lebih lama dari data uji.

## 6. Hasil rekap (`outputs/`)

### Rekap pendapatan (notebook 02, pemilik Akbar)

| Berkas | Kolom | Arti |
|---|---|---|
| `rekap_pendapatan_bulanan.csv` | `bulan`, `jumlah_pesanan`, `pendapatan`, `unit_disewa`, `rata_pesanan`, `sumber_data` | Pesanan `DIKEMBALIKAN` per bulan `tanggal_ambil` |
| `rekap_pendapatan_per_kategori.csv` | `nama_kategori`, `jumlah_item_baris`, `unit_disewa`, `pendapatan`, `porsi_pendapatan_%`, `sumber_data` | Σ `subtotal` per kategori |
| `rekap_pendapatan_per_alat.csv` | `id_alat`, `nama_alat`, `nama_kategori`, `jumlah_transaksi`, `unit_disewa`, `pendapatan`, `porsi_pendapatan_%`, `sumber_data` | Σ `subtotal` per alat |
| `ringkasan_rekap_pendapatan.json` | lihat berkas | Ringkasan untuk backend (`/insights`) |

### Rekap pengeluaran (notebook 04, pemilik Naufal)

Dibuat `scripts/rekap_pengeluaran.py` (dipanggil notebook 04). Dasar: tabel `pengeluaran` menurut
`tanggal`, dengan pembanding pendapatan pesanan `DIKEMBALIKAN` menurut `tanggal_ambil`; batas
historis 2026-11-16.

**`rekap_pengeluaran_bulanan.csv`** - satu baris per bulan (35 baris).

| Kolom | Tipe | Arti |
|---|---|---|
| `bulan` | YYYY-MM | Bulan |
| `jumlah_transaksi` | int | Jumlah baris pengeluaran |
| `total_pengeluaran` | float | Σ `nominal` |
| `laundry`, `perbaikan`, `pembelian_alat`, `operasional`, `lainnya` | float | Σ `nominal` per jenis; jumlahnya = `total_pengeluaran` |
| `pendapatan_sewa` | float | Σ `total_biaya` pesanan `DIKEMBALIKAN` |
| `laba_operasional_kotor` | float | `pendapatan_sewa − total_pengeluaran`; belum dikurangi gaji, sewa tempat, pajak, penyusutan |
| `rasio_biaya_%` | float | `total_pengeluaran / pendapatan_sewa × 100`; kosong bila pendapatan 0 |
| `sumber_data` | string | `sintetis` |

**`rekap_pengeluaran_per_jenis.csv`** - satu baris per jenis (5 baris).

| Kolom | Arti |
|---|---|
| `jenis` | Enum jenis pengeluaran |
| `jumlah_transaksi`, `total_pengeluaran` | Banyak transaksi dan totalnya |
| `rata_rata`, `median`, `minimum`, `maksimum` | Statistik nominal per transaksi |
| `porsi_%` | Bagian dari seluruh pengeluaran |
| `terikat_alat` | `ya` untuk LAUNDRY, PERBAIKAN, PEMBELIAN_ALAT; `tidak` untuk OPERASIONAL, LAINNYA |
| `sumber_data` | `sintetis` |

**`rekap_pengeluaran_per_alat.csv`** - satu baris per alat (48 baris), hanya biaya terikat alat.

| Kolom | Arti |
|---|---|
| `id_alat`, `nama_alat`, `nama_kategori` | Identitas alat |
| `biaya_laundry`, `biaya_perbaikan`, `biaya_pembelian_alat` | Σ `nominal` per jenis |
| `jumlah_transaksi` | Banyak transaksi pengeluaran alat itu |
| `total_biaya_perawatan` | Jumlah ketiga biaya |
| `unit_disewa`, `pendapatan_sewa` | Dari item pesanan `DIKEMBALIKAN` alat itu |
| `rasio_perawatan_%` | `total_biaya_perawatan / pendapatan_sewa × 100` |
| `biaya_per_unit_sewa` | `total_biaya_perawatan / unit_disewa` |
| `sumber_data` | `sintetis` |

Peringatan: baris `TND-04` memuat 123 laundry gabungan (Rp9,87 juta) sehingga rasionya tidak mewakili
tenda itu saja. Lihat `temuan_kualitas` di JSON.

**`rekap_pengeluaran_per_kategori.csv`** - agregasi berkas per alat ke 8 kategori: `nama_kategori`,
`jumlah_transaksi`, `total_biaya_perawatan`, `pendapatan_sewa`, `rasio_perawatan_%`, `sumber_data`.

**`ringkasan_rekap_pengeluaran.json`**

| Field | Arti |
|---|---|
| `skema_versi`, `dibuat_pada`, `sumber_data`, `batas_historis` | Metadata |
| `rentang_tanggal.mulai/akhir` | Tanggal pengeluaran pertama dan terakhir |
| `pengeluaran.jumlah_transaksi/total/rata_per_bulan` | Total; rata-rata hanya atas bulan lengkap |
| `pengeluaran.terikat_alat/biaya_toko_umum` | Pemisahan biaya alat dan biaya toko |
| `per_jenis[]` | `jenis`, `jumlah_transaksi`, `total`, `porsi_persen` |
| `pendapatan_sewa`, `laba_operasional_kotor`, `rasio_biaya_persen` | Perbandingan dengan pendapatan |
| `bulan_pengeluaran_tertinggi` | `bulan`, `total` |
| `jumlah_bulan_defisit`, `bulan_defisit` | Bulan lengkap dengan laba operasional kotor < 0 |
| `alat_biaya_perawatan_tertinggi` | Alat dengan biaya perawatan terbesar dan rasionya |
| `temuan_kualitas[]` | Temuan data yang memengaruhi tafsiran (mis. laundry gabungan) |
| `catatan[]` | Keterbatasan yang wajib ikut ditampilkan bila angka dipakai |
