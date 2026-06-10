CREATE TABLE MST_PESERTA (
    NAMA_PESERTA        VARCHAR2(100),
    BIC_CODE            VARCHAR2(20),
    JENIS_KEPESERTAAN   VARCHAR2(5),
    BANK_SPONSOR        VARCHAR2(100),
    KONFIGURASI_INFRA   VARCHAR2(50),
    PIC_BIFAST          VARCHAR2(100),
    PEJABAT_BERWENANG   VARCHAR2(100)
);

INSERT INTO MST_PESERTA VALUES ('PT Bank Central Asia Tbk', 'CENAIDJA', 'PL', 'Bank Indonesia', 'OPOC', 'Budi Santoso', 'Jahja Setiaatmadja');
INSERT INTO MST_PESERTA VALUES ('PT Bank Rakyat Indonesia (Persero) Tbk', 'BRINIDJA', 'PL', 'Bank Indonesia', 'OPOC', 'Andi Prasetyo', 'Sunarso');
INSERT INTO MST_PESERTA VALUES ('PT Bank Negara Indonesia (Persero) Tbk', 'BNINIDJA', 'PL', 'Bank Indonesia', 'OPOC', 'Dewi Kusuma', 'Royke Tumilaar');
INSERT INTO MST_PESERTA VALUES ('PT Bank Mandiri (Persero) Tbk', 'BMRIIDJA', 'PL', 'Bank Indonesia', 'Managed Service', 'Hendra Wijaya', 'Darmawan Junaidi');
INSERT INTO MST_PESERTA VALUES ('PT Bank CIMB Niaga Tbk', 'BNIAIDJA', 'PL', 'Bank Indonesia', 'OPOC', 'Sari Melati', 'Lani Darmawan');
INSERT INTO MST_PESERTA VALUES ('PT Bank Danamon Indonesia Tbk', 'BDINIDJA', 'PL', 'Bank Indonesia', 'Managed Service', 'Riko Firmansyah', 'Heriyanto Agung');
INSERT INTO MST_PESERTA VALUES ('PT Bank Permata Tbk', 'BBBAIDJA', 'PL', 'Bank Indonesia', 'OPOC', 'Tania Putri', 'Meliza Rusli');
INSERT INTO MST_PESERTA VALUES ('PT Bank OCBC NISP Tbk', 'NISPIDJA', 'PL', 'Bank Indonesia', 'Managed Service', 'Agus Setiawan', 'Parwati Surjaudaja');
INSERT INTO MST_PESERTA VALUES ('PT Bank Tabungan Negara (Persero) Tbk', 'BTANIDJA', 'PL', 'Bank Indonesia', 'Multitenancy', 'Nurul Hidayah', 'Nixon LP Napitupulu');
INSERT INTO MST_PESERTA VALUES ('PT Bank HSBC Indonesia', 'HSBCIDJA', 'PL', 'Bank Indonesia', 'API Transaksional', 'Kevin Hartono', 'Timothy Utama');
INSERT INTO MST_PESERTA VALUES ('PT Citibank Indonesia', 'CITIIDJX', 'PL', 'Bank Indonesia', 'API Transaksional', 'Laras Wulandari', 'Batara Sianturi');
INSERT INTO MST_PESERTA VALUES ('PT Bank ANZ Indonesia', 'ANZBIDJX', 'PTL', 'PT Bank Mandiri (Persero) Tbk', 'Multitenancy', 'Firman Hidayat', 'Simon Ireland');
INSERT INTO MST_PESERTA VALUES ('PT Bank Sahabat Sampoerna', 'BBIJIDJA', 'PTL', 'PT Bank Central Asia Tbk', 'Managed Service', 'Retno Anggraini', 'Ali Rukmijah');
INSERT INTO MST_PESERTA VALUES ('PT Bank Digital BCA', 'BDINIDJA', 'PTL', 'PT Bank Central Asia Tbk', 'API Informasional', 'Yoga Pratama', 'Harmoni Wahyuni');
INSERT INTO MST_PESERTA VALUES ('PT Bank Jago Tbk', 'ARTO1IDJ', 'PTL', 'PT Bank Rakyat Indonesia (Persero) Tbk', 'Multitenancy', 'Citra Dewi', 'Kharim Siregar');
INSERT INTO MST_PESERTA VALUES ('PT Bank Seabank Indonesia', 'SYCAIDJ1', 'PTL', 'PT Bank Mandiri (Persero) Tbk', 'API Transaksional', 'Bima Ardiansyah', 'Georgi Notowidigdo');
INSERT INTO MST_PESERTA VALUES ('PT Bank Neo Commerce Tbk', 'SYBTIDJ1', 'PTL', 'PT Bank Negara Indonesia (Persero) Tbk', 'Multitenancy', 'Fauzi Rahman', 'Tjandra Gunawan');
INSERT INTO MST_PESERTA VALUES ('PT Bank Aladin Syariah', 'BSDRIDJA', 'PTL', 'PT Bank Central Asia Tbk', 'API Informasional', 'Indah Permata', 'Dyah Cahyaningtyas');
INSERT INTO MST_PESERTA VALUES ('PT Bank Ina Perdana Tbk', 'BSMDIDJA', 'PTL', 'PT Bank CIMB Niaga Tbk', 'Managed Service', 'Galih Satria', 'Goenardjo');
INSERT INTO MST_PESERTA VALUES ('PT Bank Amar Indonesia', 'KSEIIDJ1', 'PTL', 'PT Bank Rakyat Indonesia (Persero) Tbk', 'API Transaksional', 'Nanda Kusuma', 'Vishal Tulsiani');

COMMIT;
