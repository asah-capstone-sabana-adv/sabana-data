-- Skema sabana_db, digenerate dari database live TiDB
-- Waktu ekspor: 2026-12-01 14:22 SE Asia Standard Time
-- Cakupan: 13 tabel, 97 kolom, 9 foreign key
-- Sumber: SHOW CREATE TABLE, bukan tulisan tangan.
-- Jangan dijalankan ke database berisi data tanpa backup lebih dulu.

CREATE TABLE `kategori` (
  `id_kategori` int NOT NULL AUTO_INCREMENT,
  `nama_kategori` varchar(50) NOT NULL,
  `keterangan` text DEFAULT NULL,
  PRIMARY KEY (`id_kategori`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `nama_kategori` (`nama_kategori`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30002;

CREATE TABLE `alat` (
  `id_alat` varchar(20) NOT NULL,
  `id_kategori` int NOT NULL,
  `nama_alat` varchar(100) NOT NULL,
  `gambar_url` varchar(255) DEFAULT NULL,
  `kapasitas_unit` varchar(30) DEFAULT NULL,
  `harga_per_hari` decimal(10,2) NOT NULL,
  `harga_3hari` decimal(10,2) DEFAULT NULL,
  `total_stok` int NOT NULL,
  `stok_tersedia` int GENERATED ALWAYS AS (`total_stok` - `stok_kotor` - `stok_dicuci` - `stok_rusak` - `stok_diperbaiki`) VIRTUAL,
  `stok_kotor` int NOT NULL DEFAULT '0',
  `stok_dicuci` int NOT NULL DEFAULT '0',
  `stok_rusak` int NOT NULL DEFAULT '0',
  `stok_diperbaiki` int NOT NULL DEFAULT '0',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_alat`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_1` (`id_kategori`),
  CONSTRAINT `fk_1` FOREIGN KEY (`id_kategori`) REFERENCES `kategori` (`id_kategori`) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;

CREATE TABLE `pelanggan` (
  `id_pelanggan` varchar(20) NOT NULL,
  `nama_pelanggan` varchar(100) NOT NULL,
  `no_whatsapp` varchar(20) NOT NULL,
  `asal_wilayah` enum('JOGJA','LUAR_JOGJA') NOT NULL DEFAULT 'JOGJA',
  PRIMARY KEY (`id_pelanggan`) /*T![clustered_index] CLUSTERED */
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;

CREATE TABLE `pesanan` (
  `id_pesanan` varchar(30) NOT NULL,
  `id_pelanggan` varchar(20) NOT NULL,
  `sumber_pesanan` enum('KATALOG_ONLINE','CHAT_AI','OFFLINE_WALKIN') NOT NULL,
  `tanggal_booking` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `tanggal_ambil` date NOT NULL,
  `tanggal_kembali` date NOT NULL,
  `total_biaya` decimal(12,2) NOT NULL DEFAULT '0.00',
  `metode_bayar` enum('TUNAI','QRIS','TRANSFER') NOT NULL DEFAULT 'TUNAI',
  `status_sewa` enum('DIAJUKAN','DISIAPKAN','DIAMBIL','DIKEMBALIKAN','BATAL') NOT NULL DEFAULT 'DIAJUKAN',
  `catatan` text DEFAULT NULL,
  PRIMARY KEY (`id_pesanan`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_1` (`id_pelanggan`),
  CONSTRAINT `fk_1` FOREIGN KEY (`id_pelanggan`) REFERENCES `pelanggan` (`id_pelanggan`) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;

CREATE TABLE `item_pesanan` (
  `id_item` int NOT NULL AUTO_INCREMENT,
  `id_pesanan` varchar(30) NOT NULL,
  `id_alat` varchar(20) NOT NULL,
  `jumlah_sewa` int NOT NULL,
  `ukuran` varchar(20) NOT NULL DEFAULT 'ALL',
  `subtotal` decimal(12,2) NOT NULL DEFAULT '0.00',
  `jumlah_kotor` int NOT NULL DEFAULT '0',
  `jumlah_rusak` int NOT NULL DEFAULT '0',
  `catatan` varchar(150) DEFAULT NULL,
  PRIMARY KEY (`id_item`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_2` (`id_alat`),
  UNIQUE KEY `uq_pesanan_alat_ukuran` (`id_pesanan`,`id_alat`,`ukuran`),
  CONSTRAINT `fk_1` FOREIGN KEY (`id_pesanan`) REFERENCES `pesanan` (`id_pesanan`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_2` FOREIGN KEY (`id_alat`) REFERENCES `alat` (`id_alat`) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=240002;

CREATE TABLE `jaminan` (
  `id_jaminan` int NOT NULL AUTO_INCREMENT,
  `id_pesanan` varchar(30) NOT NULL,
  `jenis_identitas` enum('KTP','SIM','KTM','KARTU_PELAJAR') NOT NULL,
  `status_titip` enum('DITAHAN','DIKEMBALIKAN') NOT NULL DEFAULT 'DITAHAN',
  `catatan_verifikasi` varchar(150) DEFAULT NULL,
  PRIMARY KEY (`id_jaminan`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `id_pesanan` (`id_pesanan`),
  CONSTRAINT `fk_1` FOREIGN KEY (`id_pesanan`) REFERENCES `pesanan` (`id_pesanan`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=210002;

CREATE TABLE `pengeluaran` (
  `id_pengeluaran` int NOT NULL AUTO_INCREMENT,
  `tanggal` date NOT NULL,
  `jenis` enum('LAUNDRY','PERBAIKAN','PEMBELIAN_ALAT','OPERASIONAL','LAINNYA') NOT NULL,
  `id_alat` varchar(20) DEFAULT NULL,
  `nominal` decimal(12,2) NOT NULL,
  `keterangan` varchar(150) DEFAULT NULL,
  PRIMARY KEY (`id_pengeluaran`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_pengeluaran_alat` (`id_alat`),
  CONSTRAINT `fk_pengeluaran_alat` FOREIGN KEY (`id_alat`) REFERENCES `alat` (`id_alat`) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=60002;

CREATE TABLE `rekap_harian_stok` (
  `tanggal` date NOT NULL,
  `id_alat` varchar(20) NOT NULL,
  `total_disewa` int NOT NULL DEFAULT '0',
  `sisa_stok` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`tanggal`,`id_alat`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_1` (`id_alat`),
  CONSTRAINT `fk_1` FOREIGN KEY (`id_alat`) REFERENCES `alat` (`id_alat`) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;

CREATE TABLE `pegawai` (
  `id_pegawai` int NOT NULL AUTO_INCREMENT,
  `email` varchar(100) NOT NULL,
  `nama` varchar(50) NOT NULL DEFAULT '',
  `password_hash` varchar(255) NOT NULL,
  PRIMARY KEY (`id_pegawai`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `uq_pegawai_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=90001;

CREATE TABLE `riwayat_status` (
  `id_riwayat` int NOT NULL AUTO_INCREMENT,
  `id_pesanan` varchar(30) NOT NULL,
  `status` varchar(20) NOT NULL,
  `changed_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `changed_by` varchar(50) DEFAULT 'pegawai1',
  `note` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id_riwayat`) /*T![clustered_index] CLUSTERED */,
  KEY `fk_riwayat_pesanan` (`id_pesanan`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=390001;

CREATE TABLE `riwayat_kondisi_stok` (
  `id_riwayat` int NOT NULL AUTO_INCREMENT,
  `id_alat` varchar(20) NOT NULL,
  `from_condition` varchar(20) NOT NULL,
  `to_condition` varchar(20) NOT NULL,
  `quantity` int NOT NULL,
  `note` varchar(255) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_riwayat`) /*T![clustered_index] CLUSTERED */,
  KEY `idx_riwayat_kondisi_alat` (`id_alat`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=90001;

CREATE TABLE `riwayat_ekstraksi_ai` (
  `id_ekstraksi` int NOT NULL AUTO_INCREMENT,
  `request_id` varchar(36) NOT NULL,
  `id_pegawai` int DEFAULT NULL,
  `id_pesanan` varchar(30) DEFAULT NULL,
  `chat_text` text NOT NULL,
  `status` enum('FAILED','SUCCESS') NOT NULL DEFAULT 'FAILED',
  `error_code` varchar(50) DEFAULT NULL,
  `error_message` text DEFAULT NULL,
  `extracted_draft` json DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_ekstraksi`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `uq_ekstraksi_request` (`request_id`),
  KEY `idx_ekstraksi_ai_created` (`created_at`),
  KEY `idx_ekstraksi_ai_pegawai` (`id_pegawai`),
  KEY `idx_ekstraksi_ai_pesanan` (`id_pesanan`),
  KEY `fk_ekstraksi_pesanan` (`id_pesanan`),
  CONSTRAINT `fk_ekstraksi_pegawai` FOREIGN KEY (`id_pegawai`) REFERENCES `pegawai` (`id_pegawai`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_ekstraksi_pesanan` FOREIGN KEY (`id_pesanan`) REFERENCES `pesanan` (`id_pesanan`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=180001;

CREATE TABLE `forecast_mingguan` (
  `id_forecast` int NOT NULL AUTO_INCREMENT,
  `versi_skema` smallint NOT NULL DEFAULT '1',
  `model` varchar(40) NOT NULL,
  `horizon` tinyint NOT NULL,
  `pekan_mulai` date NOT NULL,
  `pekan_selesai` date NOT NULL,
  `unit_ramalan` decimal(8,2) NOT NULL,
  `unit_bawah` decimal(8,2) NOT NULL,
  `unit_atas` decimal(8,2) NOT NULL,
  `pendapatan_ramalan` decimal(14,2) NOT NULL,
  `pendapatan_bawah` decimal(14,2) NOT NULL,
  `pendapatan_atas` decimal(14,2) NOT NULL,
  `dihitung_pada` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_forecast`) /*T![clustered_index] CLUSTERED */,
  UNIQUE KEY `uq_forecast_model_pekan` (`model`,`pekan_mulai`),
  KEY `idx_forecast_pekan` (`pekan_mulai`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin AUTO_INCREMENT=30001;
