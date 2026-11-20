# sabana-data

Data dan analisis untuk **Sabana Adventure Jombor**, usaha persewaan alat camping di Sleman. Repo ini berisi bagian Data Science dari capstone Asah 2026, tim A26-CS204.

Seluruh data bersifat sintetis. Tidak ada data pribadi pelanggan di repo ini.

## Yang ada di repo ini

| Sub-fitur | Isi | Lokasi |
|---|---|---|
| 1.1 Skema relasional | DDL 10 tabel, ERD, kamus teknis | `schema/`, `docs/` |
| 2.1 Data mentah untuk LP AI | 750 chat WhatsApp sintetis | `data/raw/chat_whatsapp_sintetis.jsonl` |
| 2.3 Data berlabel dan split | 864 pasangan frasa ke alat, train/test | `data/processed/`, `data/raw/istilah_alat.csv` |
| 3.1 Pembuatan data sintetis | Simulasi transaksi dari 48 alat | `scripts/generate_synthetic_transactions.py` |
| 3.2 Wrangling | Pemeriksaan dan pembersihan 5 tabel | `notebooks/01_wrangling_data_transaksi.ipynb`, `data/cleaned/` |

Rekap pendapatan (6.1), forecasting (5.1-5.2), dashboard (4.x), dan folder `outputs/` belum ada di repo ini. Kamus data bisnis (1.2), kamus dataset (2.2), dan rekap pengeluaran (6.2) adalah porsi Naufal.

## Sumber data

- **Basis data dev:** TiDB `sabana_db`, khusus pengembangan, berisi data sintetis. Semua skrip analitik memakai batas `tanggal_ambil <= 2026-11-16` agar pesanan pengajuan dan pengujian tidak ikut terhitung.
- **Chat:** 750 baris sintetis, 500 mengikuti format booking toko dan 250 casual, dibagi 375 per anggota.
- **Nomor WhatsApp:** disimpan dengan kode negara, misalnya `6281339958838`, bukan `08...`. Format tampilan diatur di sisi aplikasi.

Kredensial basis data tidak disimpan di repo. Salin `.env.example` menjadi `.env` lalu isi nilainya.

## Struktur

```
sabana-data/
├─ data/
│  ├─ raw/           chat sintetis, istilah alat
│  ├─ processed/     pasangan frasa dan split train/test
│  └─ cleaned/       lima tabel transaksi hasil wrangling
├─ notebooks/        analisis dan pemeriksaan data
├─ schema/           DDL dari SHOW CREATE TABLE
├─ docs/             ERD dan kamus teknis
├─ scripts/          generator, wrangling, split
├─ .env.example
├─ requirements.txt
└─ README.md
```

## Cara menjalankan

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install jupyter
jupyter notebook
```

Skrip yang membaca basis data butuh `.env`:

```bash
cp .env.example .env
python scripts/wrangle_transactions.py
```

Generator dan split tidak menulis ke basis data. Keluarannya file CSV atau JSONL di folder yang ditentukan lewat `--out-dir`.

## Angka kunci

Angka di bawah berasal dari basis data dev pada 20 November 2026, bukan dari rekaman transaksi asli.

- 2.564 pesanan historis, 6.089 item, 2.461 jaminan, 400 pelanggan
- Omset pesanan tidak batal: Rp 116.229.500
- 0 duplikat, 0 orphan antartabel, 0 selisih `total_biaya` terhadap `SUM(subtotal)`
- 750 chat, 864 pasangan frasa, 48 alat

## Keterbatasan

- Data transaksi sintetis mengikuti parameter toko: tarif 2H1M/3H2M/4H3M, keramaian Jumat sampai Minggu, musim pendakian Juni sampai September. Polanya masuk akal, tetapi bukan perilaku pelanggan sungguhan.
- `scripts/generate_synthetic_transactions.py` mensimulasikan pola tersebut dan **bukan** sumber isi basis data. Menjalankannya menghasilkan 2.507 pesanan, sementara basis data berisi 2.564 karena pernah ditambah pesanan pengajuan, pengujian, dan penyesuaian stok.
- Chat sintetis dibuat untuk melatih ekstraksi pesanan. Pelabelan dan evaluasi model dilakukan tim LP AI, bukan di repo ini.

## Pemilik

Data Science: Muhammad Akbar Pradana, Naufal Atmaja Faadihilah.
