# ERD Sabana Adventure

Digenerate dari 7 foreign key constraint di database live `sabana_db`, 2026-11-19 19:39 SE Asia Standard Time.

Catatan: Tabel `riwayat_status` juga memiliki index `fk_riwayat_pesanan` pada kolom `id_pesanan` yang merujuk secara logis ke `pesanan.id_pesanan`, namun belum memiliki foreign key constraint pada DDL live.

```mermaid
erDiagram
    kategori ||--o{ alat : "id_kategori ke id_kategori"
    pesanan ||--o{ item_pesanan : "id_pesanan ke id_pesanan"
    alat ||--o{ item_pesanan : "id_alat ke id_alat"
    pesanan ||--o{ jaminan : "id_pesanan ke id_pesanan"
    alat ||--o{ pengeluaran : "id_alat ke id_alat"
    pelanggan ||--o{ pesanan : "id_pelanggan ke id_pelanggan"
    alat ||--o{ rekap_harian_stok : "id_alat ke id_alat"
```
