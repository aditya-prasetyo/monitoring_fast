import csv, os

data = [
    # nama_peserta, bic_code, jenis, bank_sponsor, konfigurasi_infra, pic_bifast, pejabat_berwenang
    ("PT Bank Central Asia Tbk",             "CENAIDJA", "PL",  "Bank Indonesia",       "OPOC",                 "Budi Santoso",      "Jahja Setiaatmadja"),
    ("PT Bank Rakyat Indonesia (Persero) Tbk","BRINIDJA", "PL",  "Bank Indonesia",       "OPOC",                 "Andi Prasetyo",     "Sunarso"),
    ("PT Bank Negara Indonesia (Persero) Tbk","BNINIDJA", "PL",  "Bank Indonesia",       "OPOC",                 "Dewi Kusuma",       "Royke Tumilaar"),
    ("PT Bank Mandiri (Persero) Tbk",         "BMRIIDJA", "PL",  "Bank Indonesia",       "Managed Service",      "Hendra Wijaya",     "Darmawan Junaidi"),
    ("PT Bank CIMB Niaga Tbk",                "BNIAIDJA", "PL",  "Bank Indonesia",       "OPOC",                 "Sari Melati",       "Lani Darmawan"),
    ("PT Bank Danamon Indonesia Tbk",         "BDINIDJA", "PL",  "Bank Indonesia",       "Managed Service",      "Riko Firmansyah",   "Heriyanto Agung"),
    ("PT Bank Permata Tbk",                   "BBBAIDJA", "PL",  "Bank Indonesia",       "OPOC",                 "Tania Putri",       "Meliza Rusli"),
    ("PT Bank OCBC NISP Tbk",                 "NISPIDJA", "PL",  "Bank Indonesia",       "Managed Service",      "Agus Setiawan",     "Parwati Surjaudaja"),
    ("PT Bank Tabungan Negara (Persero) Tbk", "BTANIDJA", "PL",  "Bank Indonesia",       "Multitenancy",         "Nurul Hidayah",     "Nixon LP Napitupulu"),
    ("PT Bank HSBC Indonesia",                "HSBCIDJA", "PL",  "Bank Indonesia",       "API Transaksional",    "Kevin Hartono",     "Timothy Utama"),
    ("PT Citibank Indonesia",                 "CITIIDJX", "PL",  "Bank Indonesia",       "API Transaksional",    "Laras Wulandari",   "Batara Sianturi"),
    ("PT Bank ANZ Indonesia",                 "ANZBIDJX", "PTL", "PT Bank Mandiri (Persero) Tbk", "Multitenancy", "Firman Hidayat",    "Simon Ireland"),
    ("PT Bank Sahabat Sampoerna",             "BBIJIDJA", "PTL", "PT Bank Central Asia Tbk",      "Managed Service","Retno Anggraini", "Ali Rukmijah"),
    ("PT Bank Digital BCA",                   "BDINIDJA", "PTL", "PT Bank Central Asia Tbk",      "API Informasional","Yoga Pratama",  "Harmoni Wahyuni"),
    ("PT Bank Jago Tbk",                      "ARTO1IDJ", "PTL", "PT Bank Rakyat Indonesia (Persero) Tbk", "Multitenancy", "Citra Dewi", "Kharim Siregar"),
    ("PT Bank Seabank Indonesia",             "SYCAIDJ1", "PTL", "PT Bank Mandiri (Persero) Tbk", "API Transaksional","Bima Ardiansyah","Georgi Notowidigdo"),
    ("PT Bank Neo Commerce Tbk",              "SYBTIDJ1", "PTL", "PT Bank Negara Indonesia (Persero) Tbk","Multitenancy","Fauzi Rahman","Tjandra Gunawan"),
    ("PT Bank Aladin Syariah",                "BSDRIDJA", "PTL", "PT Bank Central Asia Tbk",      "API Informasional","Indah Permata", "Dyah Cahyaningtyas"),
    ("PT Bank Ina Perdana Tbk",               "BSMDIDJA", "PTL", "PT Bank CIMB Niaga Tbk",        "Managed Service","Galih Satria",   "Goenardjo"),
    ("PT Bank Amar Indonesia",                "KSEIIDJ1", "PTL", "PT Bank Rakyat Indonesia (Persero) Tbk","API Transaksional","Nanda Kusuma","Vishal Tulsiani"),
]

headers = [
    "NAMA_PESERTA",
    "BIC_CODE",
    "JENIS_KEPESERTAAN",
    "BANK_SPONSOR",
    "KONFIGURASI_INFRA",
    "PIC_BIFAST",
    "PEJABAT_BERWENANG",
]

# Export CSV
csv_file = "dummy_peserta.csv"
with open(csv_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    writer.writerows(data)

# Export SQL INSERT
sql_file = "dummy_peserta.sql"
with open(sql_file, "w", encoding="utf-8") as f:
    f.write("CREATE TABLE MST_PESERTA (\n")
    f.write("    NAMA_PESERTA        VARCHAR2(100),\n")
    f.write("    BIC_CODE            VARCHAR2(20),\n")
    f.write("    JENIS_KEPESERTAAN   VARCHAR2(5),\n")
    f.write("    BANK_SPONSOR        VARCHAR2(100),\n")
    f.write("    KONFIGURASI_INFRA   VARCHAR2(50),\n")
    f.write("    PIC_BIFAST          VARCHAR2(100),\n")
    f.write("    PEJABAT_BERWENANG   VARCHAR2(100)\n")
    f.write(");\n\n")
    for r in data:
        vals = "', '".join(r)
        f.write(f"INSERT INTO MST_PESERTA VALUES ('{vals}');\n")
    f.write("\nCOMMIT;\n")

# Print preview
print(f"{'NO':<4} {'BIC':<12} {'JENIS':<6} {'KONFIGURASI':<22} {'NAMA PESERTA'}")
print('-' * 90)
for i, r in enumerate(data, 1):
    print(f"{i:<4} {r[1]:<12} {r[2]:<6} {r[4]:<22} {r[0]}")

print(f'\nFile: {csv_file}')
print(f'File: {sql_file}')
