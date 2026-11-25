# ERD Sabana Adventure

Digenerate dari 9 foreign key constraint di database live `sabana_db`, 2026-11-25 14:19 SE Asia Standard Time.

Catatan: Tabel `riwayat_status` memiliki index `fk_riwayat_pesanan` pada kolom `id_pesanan` yang merujuk secara logis ke `pesanan.id_pesanan`, namun belum ada foreign key constraint pada DDL live. Tabel `riwayat_kondisi_stok` juga hanya memiliki index `idx_riwayat_kondisi_alat` tanpa constraint.

```mermaid
erDiagram
    kategori ||--o{ alat : "id_kategori ke id_kategori"
    pesanan ||--o{ item_pesanan : "id_pesanan ke id_pesanan"
    alat ||--o{ item_pesanan : "id_alat ke id_alat"
    pesanan ||--o{ jaminan : "id_pesanan ke id_pesanan"
    alat ||--o{ pengeluaran : "id_alat ke id_alat"
    pelanggan ||--o{ pesanan : "id_pelanggan ke id_pelanggan"
    alat ||--o{ rekap_harian_stok : "id_alat ke id_alat"
    pegawai ||--o{ riwayat_ekstraksi_ai : "id_pegawai ke id_pegawai"
    pesanan ||--o{ riwayat_ekstraksi_ai : "id_pesanan ke id_pesanan"
```
