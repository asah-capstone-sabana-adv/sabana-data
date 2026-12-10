# Integrasi Dasbor Pemantauan Bisnis dan Rekap Pengeluaran

Fitur DS 4 (4.1 angka ringkasan dan filter, 4.2 sematan ke panel admin) dan sub-fitur 6.2 rekap
pengeluaran. Pemilik: Naufal. Cadangan: Akbar. Pembaruan terakhir: 2026-12-06.

## 1. Letak setiap bagian dan alasannya

| Bagian | Letak | Alasan |
|---|---|---|
| Perhitungan angka dasbor | `sabana-web/backend/src/services/dashboard.service.js`, endpoint `GET /api/v1/dashboard/summary` | Plan meminta dasbor "membaca data terbaru langsung dari DB". Backend Express adalah satu-satunya layanan yang memegang koneksi TiDB dan JWT pegawai; frontend tidak boleh menyimpan kredensial DB. Angka dihitung dengan SQL saat diminta, jadi pesanan yang baru diubah statusnya langsung terlihat. |
| Tampilan dasbor | `sabana-web/frontend/src/components/dashboard/DsMonitoringDashboard.tsx`, disematkan di **Beranda → Insight Bisnis** | Tab Insight Bisnis sudah menjadi tempat hasil tim Data Science (panel prediksi 4 minggu). Menaruh dasbor di sini tidak menambah tab baru di navigasi mobile, tidak mengubah logika swipe antar-tab, dan menyatukan semua angka DS di satu tempat yang dikenal pegawai. Dasbor di atas, prediksi di bawah: kondisi sekarang dulu, ramalan sesudahnya. |
| Lapisan API frontend | `sabana-web/frontend/src/api/dashboard.ts` | Mengikuti pola `api/insights.ts`: satu klien Axios dengan token, plus mode mock untuk demo publik di Vercel. |
| Rekap pengeluaran historis | `sabana-data/scripts/rekap_pengeluaran.py` + `notebooks/04_rekap_pengeluaran.ipynb` → `outputs/rekap_pengeluaran_*` | Sejajar dengan rekap pendapatan (notebook 02). Analisis historis, grafik, dan rekomendasi ditempatkan di repositori Data; rumusnya satu skrip supaya notebook, berkas CSV, dan dasbor memakai definisi yang sama. |
| Rekap pengeluaran per periode (live) | Bagian "Rekap keuangan" pada dasbor | Pegawai perlu melihat pengeluaran bulan berjalan tanpa menunggu notebook dijalankan ulang. |
| Serah terima ke backend | `sabana-docs/integration/ds-outputs/ringkasan_rekap_pengeluaran.json` | Mengikuti alur serah terima yang sudah ada untuk `forecast.json`. |

## 2. Alur data

```
Pegawai mengubah pesanan / mencatat pengeluaran
        │
        ▼
TiDB sabana_db  ── pesanan, item_pesanan, alat, kategori, pengeluaran
        │  SQL agregasi saat diminta (7 query paralel)
        ▼
Backend  GET /api/v1/dashboard/summary?start&end&category_id
        │  cache 30 detik, dibersihkan setiap pesanan berubah (prefix insights:)
        ▼
Frontend DsMonitoringDashboard  (muat ulang otomatis tiap 60 detik saat tab terlihat)
```

Rekap historis berjalan terpisah: `rekap_pengeluaran.py --sumber db --tulis` membaca tabel yang sama
dan menulis `outputs/`.

## 3. Definisi angka

Semua definisi sama dengan notebook 02, notebook 04, dan pipeline `rekap_harian_stok`.

| Angka | Rumus | Catatan |
|---|---|---|
| Jumlah pesanan | Pesanan `DISIAPKAN` + `DIAMBIL` + `DIKEMBALIKAN` dengan `tanggal_ambil` di rentang | `DIAJUKAN` dan `BATAL` ditampilkan terpisah |
| Pendapatan | Σ `total_biaya` pesanan `DIKEMBALIKAN` | Dengan filter kategori: Σ `subtotal` item kategori itu |
| Nilai pesanan berjalan | Σ nilai pesanan `DISIAPKAN` + `DIAMBIL` | Belum dihitung pendapatan |
| Unit disewa | Σ `jumlah_sewa` item pesanan sah | |
| Alat terlaris | 5 alat dengan unit terbanyak; seri diurutkan pendapatan lalu kode alat | |
| Stok sedang disewa (saat ini) | Unit pada pesanan `DIAMBIL` ÷ `total_stok` alat aktif | Tidak bergantung filter tanggal; sama dengan `/overview/stock-summary` |
| Rata-rata stok tersewa di periode | Σ (`jumlah_sewa` × hari tumpang-tindih) ÷ (`total_stok` × jumlah hari) | Hari sewa inklusif ambil s/d kembali, sama dengan `rekap_harian_stok` |
| Pembanding | Periode dengan panjang sama tepat sebelum rentang | Perubahan `null` bila periode pembanding nol |
| Pengeluaran | Σ `pengeluaran.nominal` dengan `tanggal` di rentang | Dengan filter kategori: hanya biaya yang `id_alat`-nya di kategori itu |
| Laba operasional kotor | Pendapatan − pengeluaran | Belum dikurangi gaji, sewa tempat, pajak, penyusutan |
| Granularitas tren | ≤ 45 hari: harian; ≤ 182 hari: pekanan (Senin); selebihnya bulanan | Periode tanpa transaksi tetap muncul bernilai 0 |

## 4. Kontrak endpoint

`GET /api/v1/dashboard/summary` - butuh header `Authorization: Bearer <token pegawai>`.

| Parameter | Wajib | Format | Bawaan |
|---|---|---|---|
| `start` | tidak | `YYYY-MM-DD` | `end` − 29 hari |
| `end` | tidak | `YYYY-MM-DD` | hari ini (WIB) |
| `category_id` | tidak | bilangan bulat `kategori.id_kategori` | semua kategori |

| Status | Kode | Kapan |
|---|---|---|
| 200 | - | Berhasil. Rentang tanpa data tetap 200 dengan angka 0 |
| 401 | `UNAUTHORIZED` | Token tidak ada atau kedaluwarsa |
| 404 | `CATEGORY_NOT_FOUND` | `category_id` tidak ada |
| 422 | `VALIDATION_ERROR` | Format tanggal salah, `start` > `end`, rentang > 1.097 hari, `category_id` bukan angka |
| 503 | `DATABASE_UNAVAILABLE` | Koneksi basis data gagal |

Struktur respons lengkap ada di `sabana-docs/contracts/openapi.app.yaml` (`DashboardSummary`) dan
tipe TypeScript `DashboardSummaryDTO` di `frontend/src/api/dashboard.ts`. Contoh ringkas (Oktober 2026,
data sintetis):

```json
{"data": {
  "filter": {"start": "2026-10-01", "end": "2026-10-31", "jumlah_hari": 31, "kategori_id": null, "granularitas_tren": "hari"},
  "ringkasan": {"jumlah_pesanan": 70, "unit_disewa": 227, "pendapatan": 3879500, "tingkat_batal_persen": 4.11},
  "pembanding": {"perubahan_persen": {"jumlah_pesanan": -17.65, "pendapatan": 3.51, "unit_disewa": -10.28}},
  "alat_terlaris": [{"id_alat": "TDR-02", "nama_alat": "Sleeping Bag Polar Bulu Tebal", "unit_disewa": 17}],
  "stok": {"total_stok": 719, "sedang_disewa": 17, "persen_sedang_disewa": 2.36, "utilisasi_periode_persen": 2.62},
  "keuangan": {"pendapatan": 3879500, "pengeluaran": 1441000, "laba_operasional_kotor": 2438500, "rasio_biaya_persen": 37.14}
}}
```

## 5. Verifikasi yang sudah dilakukan

Pengujian 2026-12-06 langsung ke TiDB Cloud `sabana_db` (2.608 pesanan, 6.226 item, 48 alat, 580
pengeluaran). Angka endpoint dibandingkan dengan perhitungan pandas yang membaca tabel mentah TiDB
secara terpisah dari kode backend. Semua skenario cocok persis (jumlah pesanan per status, unit,
pendapatan, nilai berjalan, pelanggan unik, lima alat terlaris, stok sedang disewa, utilisasi,
pengeluaran, laba):

| Skenario | Pesanan sah | Pendapatan | Pengeluaran | Stok sedang disewa | Utilisasi periode |
|---|---|---|---|---|---|
| 30 hari terakhir (7 Nov - 6 Des 2026) | 28 | Rp400.000 | Rp329.000 | 8,68% | 1,57% |
| Oktober 2026 | 70 | Rp3.879.500 | Rp1.441.000 | 8,68% | 2,66% |
| Oktober 2026, Tenda | 21 | Rp1.494.500 | Rp210.000 | 10,91% | 3,75% |
| Nov - Des 2026, Alat Tidur | 11 | Rp34.500 | Rp0 | 9,47% | 0,98% |
| Jun - Agu 2025, Tenda | 62 | Rp4.428.500 | Rp1.074.000 | 10,91% | 3,24% |
| Seluruh histori (2024 - 2026) | 2.490 | Rp117.092.500 | Rp55.494.000 | 8,68% | 2,44% |

- Pendapatan seluruh histori di dasbor (Rp117.092.500) lebih besar dari notebook 02 dan
  `rekap_pengeluaran.py` (Rp115.972.500) karena dasbor ikut menghitung pesanan dari aplikasi setelah
  batas historis 16 November 2026. Dengan batas yang sama, angkanya identik.
- `rekap_pengeluaran.py --sumber db` terhadap TiDB menghasilkan angka yang sama dengan sumber CSV
  (580 transaksi, Rp55.494.000, rasio biaya 47,85%).
- Galat diuji: 422 untuk `start` > `end`, tanggal salah format, rentang > 1.097 hari, dan
  `category_id` bukan angka; 404 untuk kategori tidak dikenal; 401 tanpa token.
- 6 uji unit backend (`tests/dashboard.test.js`) dan 4 uji unit frontend (`utils/dashboardFilters.test.ts`).

## 6. Menjalankan

```bash
# sabana-web/backend/.env  (jangan di-commit)
#   DB_HOST=<host TiDB>  DB_PORT=4000  DB_USER=<user>  DB_PASSWORD=<password>
#   DB_NAME=sabana_db  DB_SSL=true  JWT_SECRET=<string acak minimal 32 karakter>
cd sabana-web/backend && npm install && npm run dev

# sabana-web/frontend/.env.local
#   VITE_API_URL=/api/v1  VITE_USE_MOCK=false
cd sabana-web/frontend && npm install && npm run dev

# Rekap pengeluaran dari TiDB (sabana-data/.env berisi DB_* yang sama)
cd sabana-data && python scripts/rekap_pengeluaran.py --sumber db          # cek saja
cd sabana-data && python scripts/rekap_pengeluaran.py --sumber db --tulis  # tulis outputs/
```

Masuk dengan akun pegawai yang terdaftar di TiDB, lalu buka **Beranda → Insight Bisnis**.

## 7. Keterbatasan

- Seluruh angka saat ini dari data sintetis. Sebelum dipakai untuk keputusan, isi basis data dengan
  nota riil dan bandingkan ulang angka dasbor dengan buku kas toko.
- Persentase stok tersewa memakai `total_stok` saat ini; bila stok pernah ditambah atau di-afkir,
  utilisasi periode lampau sedikit bergeser.
- Pendapatan diakui saat pesanan `DIKEMBALIKAN`, menurut `tanggal_ambil`. Pesanan yang belum
  dikembalikan hanya muncul sebagai nilai berjalan.
- Pengeluaran yang tidak dicatat di tabel (gaji, sewa tempat) tidak terlihat di dasbor.
- Mode mock (demo publik) menampilkan cuplikan Oktober 2026 dan tidak menghitung ulang saat filter diubah.
