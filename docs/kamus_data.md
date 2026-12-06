# Kamus Data `sabana_db`

> **Sub-fitur 1.2** · Pemilik: Naufal · Cadangan: Akbar · Pembaruan: 6 Desember 2026
> Basis data: TiDB Cloud `sabana_db` (kompatibel MySQL 8)

Kamus ini menjelaskan **arti bisnis dan aturan** setiap kolom di basis data Sabana Adventure Jombor,
supaya tim Full-Stack, AI, dan Data memakai definisi yang sama tanpa menebak.

| Butuh apa? | Buka |
|---|---|
| Arti kolom, aturan nilai, contoh | Dokumen ini |
| Struktur teknis mentah (tipe, default, index) | [`schema_kamus_teknis.md`](schema_kamus_teknis.md) |
| Diagram relasi | [`erd_sabana.md`](erd_sabana.md) |
| DDL resmi | [`../schema/schema_database_sabana.sql`](../schema/schema_database_sabana.sql) |
| Isi berkas dataset (CSV, JSONL) | [`kamus_dataset.md`](kamus_dataset.md) |

Bila dokumen ini berbeda dengan DDL, **DDL yang benar**, dan dokumen ini wajib diperbaiki.

## Daftar isi

1. [Konvensi umum](#1-konvensi-umum)
2. [Peta tabel](#2-peta-tabel)
3. [Tabel master](#3-tabel-master): `kategori`, `alat`, `pelanggan`, `pegawai`
4. [Tabel transaksi](#4-tabel-transaksi): `pesanan`, `item_pesanan`, `jaminan`, `pengeluaran`
5. [Tabel hasil pipeline Data Science](#5-tabel-hasil-pipeline-data-science): `rekap_harian_stok`, `forecast_mingguan`
6. [Tabel log dan audit](#6-tabel-log-dan-audit): `riwayat_status`, `riwayat_kondisi_stok`, `riwayat_ekstraksi_ai`
7. [Aturan bisnis lintas tabel](#7-aturan-bisnis-lintas-tabel)
8. [Temuan kualitas data](#8-temuan-kualitas-data)

**Cara membaca tabel kolom.** Kolom *Wajib* berisi ✓ bila `NOT NULL`. Penanda kunci ditulis di kolom
*Arti*: **PK** primary key, **FK** foreign key, **UQ** unik, **GEN** kolom terhitung otomatis.
Aturan yang panjang ditulis sebagai poin di bawah tabelnya.

---

## 1. Konvensi umum

| Hal | Aturan |
|---|---|
| Tanggal | Kolom `date` tanpa jam. Kolom `datetime`/`timestamp` dalam waktu toko **WIB (UTC+7)**. "Hari ini" dihitung dengan zona `Asia/Jakarta`. |
| Uang | Rupiah utuh pada `decimal(…,2)`; dua digit desimal selalu `00`. Format `Rp` dan titik ribuan hanya di tampilan. |
| Nomor WhatsApp | Format E.164 tanpa `+`, diawali `62` (mis. `6281339958838`). Format `08…` hanya di tampilan. |
| Enum | HURUF_BESAR dengan garis bawah. API dan basis data selalu memakai nilai asli; tampilan boleh Title Case. |
| Lama sewa | Dihitung **inklusif**: ambil 5 Okt, kembali 6 Okt = 2 hari. |
| Asal data | Transaksi saat ini **sintetis**, dibangkitkan `scripts/generate_synthetic_transactions.py`, bukan nota riil mitra. |
| Data pribadi | Nama, nomor WhatsApp, teks chat, dan identitas jaminan tidak boleh disalin ke dataset publik, log, atau slide tanpa disamarkan. |

## 2. Peta tabel

Jumlah baris diambil dari TiDB pada 6 Desember 2026.

| Kelompok | Tabel | Satu baris berarti | Ditulis oleh | Baris |
|---|---|---|---|---:|
| Master | `kategori` | Satu kategori alat | Admin | 8 |
| | `alat` | Satu **jenis** alat (bukan satu unit fisik) | Admin, transisi stok | 48 |
| | `pelanggan` | Satu penyewa | Form pesanan | 409 |
| | `pegawai` | Satu akun login panel admin | Admin | 6 |
| Transaksi | `pesanan` | Satu nota sewa | Form pesanan, ubah status | 2.608 |
| | `item_pesanan` | Satu baris alat dalam nota | Form pesanan, pengembalian | 6.226 |
| | `jaminan` | Identitas yang dititipkan untuk satu pesanan | Serah terima alat | 2.476 |
| | `pengeluaran` | Satu transaksi uang keluar | Pegawai, admin | 580 |
| Hasil pipeline DS | `rekap_harian_stok` | Unit tersewa satu alat pada satu tanggal | Pipeline harian | 50.784 |
| | `forecast_mingguan` | Ramalan satu pekan | Pipeline harian | 4 |
| Log dan audit | `riwayat_status` | Satu perubahan status pesanan | Backend otomatis | 64 |
| | `riwayat_kondisi_stok` | Satu perpindahan kondisi stok | Backend otomatis | 60 |
| | `riwayat_ekstraksi_ai` | Satu permintaan ekstraksi chat | Backend otomatis | 15 |

**Relasi utama**

```
kategori ──< alat ──< item_pesanan >── pesanan >── pelanggan
               │                         │  │
               │                         │  └── jaminan (maks. 1 per pesanan)
               │                         └──< riwayat_status (tanpa FK, lihat temuan)
               ├──< pengeluaran (id_alat boleh kosong)
               ├──< rekap_harian_stok
               └──< riwayat_kondisi_stok

pegawai ──< riwayat_ekstraksi_ai >── pesanan (boleh kosong)
```

`A ──< B` berarti satu baris A punya banyak baris B.

---

## 3. Tabel master

### `kategori`

Kelompok alat untuk katalog, filter dasbor, dan rekap. Isi saat ini: Alat Tidur, Carrier & Tas,
Furnitur & Aksesori, Masak & Makan, Penerangan, Sepatu & Pakaian, Shelter & Camp, Tenda.

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_kategori` | int | ✓ | **PK**, nomor kategori (auto increment) | `1` |
| `nama_kategori` | varchar(50) | ✓ | **UQ**, nama yang tampil di aplikasi | `Tenda` |
| `keterangan` | text | | Penjelasan bebas | `NULL` |

- `id_kategori` bisa melompat karena TiDB mengalokasikan nomor per blok. Jangan mengandalkan urutan 1-8;
  ambil id dari basis data.
- Gunakan `&` bukan "dan" pada nama supaya konsisten.

### `alat`

Katalog alat sewa. Satu baris adalah satu **jenis** alat; jumlah unit fisiknya ada di `total_stok`.

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_alat` | varchar(20) | ✓ | **PK**, kode alat | `TND-04` |
| `id_kategori` | int | ✓ | **FK** → `kategori` | `1` |
| `nama_alat` | varchar(100) | ✓ | Nama resmi di katalog | `Tenda Tendaki Borneo / Java 4` |
| `gambar_url` | varchar(255) | | Foto produk | `/assets/products/tenda_java2.jpg` |
| `kapasitas_unit` | varchar(30) | | Kapasitas/ukuran untuk pelanggan | `4-5 Orang` |
| `harga_per_hari` | decimal(10,2) | ✓ | **Tarif paket 1-2 hari (2H1M) per unit** | `40000.00` |
| `harga_3hari` | decimal(10,2) | | Tarif paket 3 hari (3H2M) per unit | `60000.00` |
| `total_stok` | int | ✓ | Jumlah unit yang dimiliki toko | `15` |
| `stok_kotor` | int | ✓ | Unit kembali kotor, menunggu dicuci | `2` |
| `stok_dicuci` | int | ✓ | Unit sedang di laundry | `1` |
| `stok_rusak` | int | ✓ | Unit rusak, belum diperbaiki | `0` |
| `stok_diperbaiki` | int | ✓ | Unit sedang diperbaiki | `0` |
| `stok_tersedia` | int | | **GEN**, unit yang ada di gudang dan layak sewa | `12` |
| `is_active` | tinyint(1) | ✓ | `1` masih ditawarkan, `0` disembunyikan | `1` |
| `created_at` | timestamp | ✓ | Waktu dibuat (otomatis) | `2026-11-01 10:00:00` |
| `updated_at` | timestamp | ✓ | Waktu terakhir diubah (otomatis) | `2026-12-01 08:12:44` |

- **Prefiks kode alat:** `TND` tenda, `TDR` alat tidur, `CAR` carrier, `MSK` masak, `LMP` lampu,
  `SPT` sepatu, `PKN` pakaian, `SLT` shelter, `FNT` furnitur, `AKS` aksesori. Kode tidak boleh diubah
  setelah dipakai pesanan.
- **`harga_per_hari` bukan tarif harian.** Sewa 1 atau 2 hari sama-sama dikenai nilai ini satu kali.
  Aturan lengkap ada di [bagian 7](#tarif-sewa).
- **`stok_tersedia`** = `total_stok − stok_kotor − stok_dicuci − stok_rusak − stok_diperbaiki`.
  Nilai ini **belum dikurangi** unit yang sedang dibawa pelanggan; backend mengurangkan unit pesanan
  `DIAMBIL` saat menghitung stok siap sewa.
- Semua kolom stok ≥ 0, bawaan 0. `total_stok` berkurang bila unit di-afkir.
- Alat dengan `is_active = 0` tidak tampil di katalog dan tidak dihitung di stok dasbor.
- `nama_alat` juga menjadi label pencocokan pada dataset chat berlabel.

### `pelanggan`

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_pelanggan` | varchar(20) | ✓ | **PK**, kode pelanggan `CUST-NNNN` | `CUST-0001` |
| `nama_pelanggan` | varchar(100) | ✓ | Nama sesuai kontak WhatsApp/KTP | `Ilham Santoso` |
| `no_whatsapp` | varchar(20) | ✓ | Nomor WhatsApp, format `62…` | `6281339958838` |
| `asal_wilayah` | enum | ✓ | `JOGJA` (DIY) atau `LUAR_JOGJA`; bawaan `JOGJA` | `LUAR_JOGJA` |

- Nomor `CUST-` berikutnya dibuat backend. Spasi berlebih pada nama dirapikan.
- Backend mencari pelanggan lama berdasarkan `no_whatsapp`, tetapi kolom ini **tidak unik** di DDL
  (lihat [temuan](#8-temuan-kualitas-data)).
- `asal_wilayah` dipakai untuk segmentasi pelanggan.

### `pegawai`

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_pegawai` | int | ✓ | **PK**, nomor akun | `1` |
| `email` | varchar(100) | ✓ | **UQ**, dipakai untuk login (huruf kecil) | `admin@sabana.id` |
| `nama` | varchar(50) | ✓ | Nama tampilan | `Admin Toko` |
| `password_hash` | varchar(255) | ✓ | Hash bcrypt kata sandi | `$2a$10$…` |

- `password_hash` **tidak pernah** dikirim ke frontend, log, atau dataset.

---

## 4. Tabel transaksi

### `pesanan`

Kepala nota sewa. `status_sewa` menentukan apakah pesanan dihitung sebagai transaksi dan pendapatan
(lihat [status pesanan](#status-pesanan)).

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_pesanan` | varchar(30) | ✓ | **PK**, nomor pesanan/resi | `ORD-202610-0012` |
| `id_pelanggan` | varchar(20) | ✓ | **FK** → `pelanggan` | `CUST-0052` |
| `sumber_pesanan` | enum | ✓ | Jalur masuk pesanan | `CHAT_AI` |
| `tanggal_booking` | datetime | ✓ | Waktu pesanan dibuat | `2026-10-03 19:30:00` |
| `tanggal_ambil` | date | ✓ | Hari alat diambil | `2026-10-05` |
| `tanggal_kembali` | date | ✓ | Hari alat **dijadwalkan** kembali | `2026-10-06` |
| `total_biaya` | decimal(12,2) | ✓ | Nilai sewa seluruh nota | `99000.00` |
| `metode_bayar` | enum | ✓ | `TUNAI` (bawaan), `QRIS`, `TRANSFER` | `QRIS` |
| `status_sewa` | enum | ✓ | Tahap pesanan; bawaan `DIAJUKAN` | `DIKEMBALIKAN` |
| `catatan` | text | | Catatan pegawai/pelanggan | `Ambil jam 16.00` |

- **Format `id_pesanan`:** `ORD-YYYYMM-NNNN`. `YYYYMM` diambil dari **tanggal ambil**, nomor urut per bulan.
- **`sumber_pesanan`:** `KATALOG_ONLINE` pelanggan memesan sendiri, `CHAT_AI` chat WhatsApp diekstrak
  AI, `OFFLINE_WALKIN` datang langsung ke toko.
- **`tanggal_ambil` adalah dasar periode** untuk rekap pendapatan, peramalan, dan dasbor.
- `tanggal_kembali` ≥ `tanggal_ambil`. Pesanan `DIAMBIL` yang melewati tanggal ini dianggap **terlambat**.
- `tanggal_booking` paling lambat `tanggal_ambil` + 1 hari.
- **`total_biaya` = Σ `item_pesanan.subtotal`**, tanpa denda dan tanpa DP. Terverifikasi cocok pada
  seluruh 2.608 pesanan di TiDB.

### `item_pesanan`

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_item` | int | ✓ | **PK**, nomor baris (auto increment) | `1` |
| `id_pesanan` | varchar(30) | ✓ | **FK** → `pesanan` | `ORD-202401-0001` |
| `id_alat` | varchar(20) | ✓ | **FK** → `alat` | `MSK-03` |
| `jumlah_sewa` | int | ✓ | Jumlah unit disewa (≥ 1) | `1` |
| `ukuran` | varchar(20) | ✓ | Ukuran/varian; `ALL` bila tanpa ukuran | `42` |
| `subtotal` | decimal(12,2) | ✓ | Nilai baris | `9000.00` |
| `jumlah_kotor` | int | ✓ | Unit yang kembali kotor | `0` |
| `jumlah_rusak` | int | ✓ | Unit yang kembali rusak | `0` |
| `catatan` | varchar(150) | | Catatan baris | `warna hijau` |

- `subtotal` = harga per unit menurut [aturan tarif](#tarif-sewa) × `jumlah_sewa`.
- `jumlah_sewa` tidak boleh melebihi stok siap pada tanggal sewa.
- `jumlah_kotor` dan `jumlah_rusak` diisi saat pengembalian, dengan syarat
  `0 ≤ jumlah_kotor + jumlah_rusak ≤ jumlah_sewa`. Nilainya menambah `alat.stok_kotor` dan `alat.stok_rusak`.

### `jaminan`

Identitas fisik yang dititipkan saat pengambilan. **Foto identitas tidak disimpan.**

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_jaminan` | int | ✓ | **PK**, nomor jaminan | `1` |
| `id_pesanan` | varchar(30) | ✓ | **FK** + **UQ** → `pesanan`; maks. satu jaminan per pesanan | `ORD-202401-0001` |
| `jenis_identitas` | enum | ✓ | `KTP`, `SIM`, `KTM`, `KARTU_PELAJAR` | `KTM` |
| `status_titip` | enum | ✓ | `DITAHAN` (di toko) atau `DIKEMBALIKAN` | `DIKEMBALIKAN` |
| `catatan_verifikasi` | varchar(150) | | Catatan pemeriksaan | `KTM a.n. Tri Hakim (Terverifikasi meja kasir)` |

- Jangan menulis nomor identitas lengkap di `catatan_verifikasi`.

### `pengeluaran`

Uang keluar untuk operasional. Sumber rekap pengeluaran (sub-fitur 6.2) dan bagian keuangan dasbor.

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_pengeluaran` | int | ✓ | **PK**, nomor transaksi | `1` |
| `tanggal` | date | ✓ | Tanggal uang dibayarkan (dasar periode rekap) | `2024-01-05` |
| `jenis` | enum | ✓ | Pos biaya, lihat tabel di bawah | `PEMBELIAN_ALAT` |
| `id_alat` | varchar(20) | | **FK** → `alat`, alat yang dibebani biaya | `MSK-11` |
| `nominal` | decimal(12,2) | ✓ | Jumlah uang (> 0) | `240000.00` |
| `keterangan` | varchar(150) | | Uraian barang/jasa | `Kulakan gas kaleng baru` |

| `jenis` | Contoh biaya | `id_alat` |
|---|---|---|
| `LAUNDRY` | Cuci tenda, sleeping bag, sepatu, pakaian | Wajib diisi |
| `PERBAIKAN` | Servis frame, resleting, sol, tambal | Wajib diisi |
| `PEMBELIAN_ALAT` | Beli unit baru, ganti unit rusak, kulakan barang habis pakai (gas) | Wajib diisi |
| `OPERASIONAL` | Listrik, internet, bensin, ATK, kemasan, kebersihan | Kosong |
| `LAINNYA` | Di luar pos di atas (konsumsi pegawai musiman, parkir) | Kosong |

- Laundry gabungan beberapa alat sebaiknya dicatat **tanpa** `id_alat` (lihat [temuan](#8-temuan-kualitas-data)).
- Gaji pegawai, sewa tempat, pajak, dan penyusutan **tidak** dicatat di tabel ini. Karena itu selisih
  pendapatan dan pengeluaran disebut *laba operasional kotor*, bukan laba bersih.

---

## 5. Tabel hasil pipeline Data Science

### `rekap_harian_stok`

Unit tersewa per alat per hari. Diisi `pipeline_cleansing_automation.py` setiap 00:00 WIB. Data saat
ini mencakup 1 Januari 2024 s/d 5 Desember 2026.

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `tanggal` | date | ✓ | **PK** gabungan, hari snapshot | `2026-10-05` |
| `id_alat` | varchar(20) | ✓ | **PK** gabungan, **FK** → `alat` | `TND-04` |
| `total_disewa` | int | ✓ | Unit tersewa hari itu | `3` |
| `sisa_stok` | int | ✓ | Unit tidak tersewa | `12` |

- `total_disewa` = Σ `jumlah_sewa` pesanan sah (`DISIAPKAN`, `DIAMBIL`, `DIKEMBALIKAN`) yang
  `tanggal`-nya berada di antara `tanggal_ambil` dan `tanggal_kembali` (inklusif).
- `sisa_stok` = `max(total_stok − total_disewa, 0)`.
- Pipeline menulis ulang dua hari terakhir setiap kali jalan, karena status pesanan bisa berubah setelah snapshot.

### `forecast_mingguan`

Ramalan 4 pekan dari model Huber. Ditulis `publish_forecast.py`; kontrak lengkap di
[`integrasi_forecast.md`](integrasi_forecast.md).

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_forecast` | int | ✓ | **PK** | `1` |
| `versi_skema` | smallint | ✓ | Versi format `forecast.json` (bawaan 1) | `1` |
| `model` | varchar(40) | ✓ | Nama model | `Huber (kalender + level)` |
| `horizon` | tinyint | ✓ | Pekan ke-1 s/d ke-4 dari titik ramal | `1` |
| `pekan_mulai` | date | ✓ | Senin awal pekan | `2026-11-02` |
| `pekan_selesai` | date | ✓ | Minggu akhir pekan (`pekan_mulai` + 6) | `2026-11-08` |
| `unit_ramalan` | decimal(8,2) | ✓ | Ramalan unit disewa sepekan | `41.00` |
| `unit_bawah`, `unit_atas` | decimal(8,2) | ✓ | Batas interval prediksi 90% | `20.00`, `57.00` |
| `pendapatan_ramalan` | decimal(14,2) | ✓ | Ramalan pendapatan sepekan | `624240.00` |
| `pendapatan_bawah`, `pendapatan_atas` | decimal(14,2) | ✓ | Batas interval prediksi 90% | `283699.00`, `1165225.00` |
| `dihitung_pada` | datetime | ✓ | Waktu ramalan dihitung (otomatis) | `2026-12-02 22:52:00` |

- Berlaku `unit_bawah ≤ unit_ramalan ≤ unit_atas`; aturan yang sama untuk pendapatan.
- `model` diisi dari `model_unit` di `forecast.json`. Saat publikasi ulang, pekan lama milik model yang
  sama dihapus.

---

## 6. Tabel log dan audit

### `riwayat_status`

Jejak setiap perubahan `pesanan.status_sewa`, untuk audit dan linimasa pesanan.

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_riwayat` | int | ✓ | **PK** | `1` |
| `id_pesanan` | varchar(30) | ✓ | Pesanan yang berubah (ber-index, **tanpa FK**) | `ORD-202612-0001` |
| `status` | varchar(20) | ✓ | Status baru, salah satu nilai `status_sewa` | `DIAMBIL` |
| `changed_at` | datetime | ✓ | Waktu perubahan (otomatis) | `2026-12-01 09:10:00` |
| `changed_by` | varchar(50) | | Pelaku: email/nama pegawai atau `sistem` | `pegawai1` |
| `note` | varchar(255) | | Catatan perubahan | `Jaminan KTP diterima` |

### `riwayat_kondisi_stok`

Jejak perpindahan kondisi unit (lihat [alur kondisi stok](#alur-kondisi-stok)).

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_riwayat` | int | ✓ | **PK** | `1` |
| `id_alat` | varchar(20) | ✓ | **FK** → `alat` | `TND-04` |
| `from_condition` | varchar(20) | ✓ | Kondisi asal | `KOTOR` |
| `to_condition` | varchar(20) | ✓ | Kondisi tujuan | `DICUCI` |
| `quantity` | int | ✓ | Jumlah unit dipindah (≥ 1) | `2` |
| `note` | varchar(255) | | Catatan | `Masuk laundry` |
| `created_at` | timestamp | ✓ | Waktu (otomatis) | `2026-12-01 10:00:00` |

- Nilai kondisi: `READY`, `KOTOR`, `DICUCI`, `RUSAK`, `DIPERBAIKI`; `to_condition` juga bisa `AFKIR`.

### `riwayat_ekstraksi_ai`

Log setiap permintaan ekstraksi chat WhatsApp ke layanan AI, untuk audit dan evaluasi model.

| Kolom | Tipe | Wajib | Arti | Contoh |
|---|---|:-:|---|---|
| `id_ekstraksi` | int | ✓ | **PK** | `1` |
| `request_id` | varchar(36) | ✓ | **UQ**, UUID permintaan (sama dengan header ke layanan AI) | `5f0c…` |
| `id_pegawai` | int | | **FK** → `pegawai`, yang menempel chat | `1` |
| `id_pesanan` | varchar(30) | | **FK** → `pesanan`; kosong bila draf tidak disimpan | `ORD-202612-0003` |
| `chat_text` | text | ✓ | Teks chat asli (berisi data pribadi) | `Nama: Rina …` |
| `status` | enum | ✓ | `SUCCESS` atau `FAILED` (bawaan) | `SUCCESS` |
| `error_code` | varchar(50) | | Kode galat bila gagal | `AI_TIMEOUT` |
| `error_message` | text | | Pesan galat | |
| `extracted_draft` | json | | Draf pesanan, struktur mengikuti `openapi.ai-service.yaml` | `{"items": […]}` |
| `created_at` | datetime | ✓ | Waktu (otomatis) | `2026-12-01 10:00:00` |

---

## 7. Aturan bisnis lintas tabel

### Status pesanan

| Status | Arti | Bisa berubah ke | Pesanan sah | Pendapatan | Menempati stok |
|---|---|---|:-:|:-:|---|
| `DIAJUKAN` | Masuk, belum dikonfirmasi toko | `DISIAPKAN`, `DIAMBIL`, `BATAL` | | | |
| `DISIAPKAN` | Dikonfirmasi, alat disiapkan | `DIAMBIL`, `BATAL` | ✓ | nilai berjalan | ya (dipesan) |
| `DIAMBIL` | Alat sudah dibawa pelanggan | `DIKEMBALIKAN` | ✓ | nilai berjalan | ya (sedang disewa) |
| `DIKEMBALIKAN` | Alat kembali, transaksi selesai | - | ✓ | ✓ | ya, untuk hari historis |
| `BATAL` | Dibatalkan | - | | | |

Definisi ini dipakai bersama oleh notebook 02 (rekap pendapatan), notebook 04 (rekap pengeluaran),
pipeline `rekap_harian_stok`, dan endpoint dasbor `GET /api/v1/dashboard/summary`.

### Tarif sewa

Dipakai `estimate.service.js` dan pembangkit data sintetis. Lama sewa dihitung inklusif.

| Lama sewa | Harga per unit |
|---|---|
| 1-2 hari | `harga_per_hari` |
| 3 hari | `harga_3hari`; bila kosong, `round(1,5 × harga_per_hari)` |
| Lebih dari 3 hari | `round(hari ÷ 2 × harga_per_hari)` |

Contoh: tenda `harga_per_hari` Rp40.000 disewa 4 hari → `round(4 ÷ 2 × 40.000)` = Rp80.000 per unit.

### Alur kondisi stok

Dijaga backend dan dicatat di `riwayat_kondisi_stok`.

```
READY ──> KOTOR ──> DICUCI ──────> READY
  │         │
  └──> RUSAK ──> DIPERBAIKI ──> READY
          │
KOTOR / RUSAK ──> AFKIR  (unit dibuang, total_stok berkurang)
```

---

## 8. Temuan kualitas data

Temuan dicatat di sini, tidak diperbaiki diam-diam.

| # | Temuan | Dampak | Usulan | Pemilik |
|---|---|---|---|---|
| 1 | `riwayat_status.id_pesanan` tanpa FK | Jejak status bisa menunjuk pesanan yang tidak ada (saat ini belum terjadi) | Tambah FK `ON DELETE CASCADE` | Full-Stack |
| 2 | `pelanggan.no_whatsapp` tidak unik di DDL | Satu orang bisa tercatat dua kali sehingga pelanggan unik terhitung lebih (saat ini 409 nomor, semua unik) | Tambah UQ | Full-Stack |
| 3 | 123 laundry gabungan "tenda dan sleeping bag" (Rp9,87 juta) seluruhnya tercatat ke `TND-04` | Biaya perawatan `TND-04` tampak 78% dari pendapatannya; tanpa biaya bersama hanya 7,6% | Izinkan laundry gabungan tanpa `id_alat` di form pengeluaran | Full-Stack, Data |
| 4 | `harga_3hari` lebih kecil dari `harga_per_hari` pada `AKS-03` (Rp4.500 vs Rp5.000) | Paket 3 hari lebih murah daripada 1-2 hari | Konfirmasi tarif ke mitra | Data |
| 5 | Beberapa keterangan pengeluaran sintetis tidak sesuai alatnya (mis. "Ganti sol dan tali sepatu" pada `MSK-11`) | Keterangan tidak bisa dipakai untuk analisis teks | Perbaiki pembangkit data sintetis | Data |
| 6 | `tanggal_kembali` adalah jadwal, bukan waktu kembali aktual | Keterlambatan tidak bisa diukur dari data historis | Pertimbangkan kolom `waktu_kembali_aktual` | Full-Stack |
