import os, pymssql
from dotenv import load_dotenv
load_dotenv("config.env")
conn = pymssql.connect(server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD"))
cur = conn.cursor()

# ── 1. Peta kolom semua tabel utama ─────────────────────────────────────
tables = {
    "X_T_TRANS_LOG_TEMP" : None,
    "T_TRN_LOG_DAILY"    : None,
    "T_TRN_DET_DAILY"    : None,
    "T_TRN_SUM_DAILY"    : None,
    "T_TRANS_DET_LOG"    : None,
    "T_TRANS_SUMMARY"    : None,
    "X_T_TRANS_LOG"      : None,
}
for t in tables:
    cur.execute(f"SELECT TOP 0 * FROM dbo.{t}")
    tables[t] = set(d[0] for d in cur.description)

print("=== PETA KOLOM ===")
for t, cols in tables.items():
    print(f"{t:30s}: {sorted(cols)}")

# ── 2. Kolom yang overlap ────────────────────────────────────────────────
print("\n=== OVERLAP KOLOM DENGAN X_T_TRANS_LOG_TEMP ===")
base = tables["X_T_TRANS_LOG_TEMP"]
for t, cols in tables.items():
    if t == "X_T_TRANS_LOG_TEMP":
        continue
    overlap = base & cols
    if overlap:
        print(f"  {t:30s}: {sorted(overlap)}")

# ── 3. Apakah STATUS_REASON_CODE di X_T_TRANS_LOG_TEMP ada di T_TRN_LOG_DAILY?
print("\n=== STATUS_REASON_CODE overlap ===")
cur.execute("SELECT DISTINCT TRIM(STATUS_REASON_CODE) FROM dbo.X_T_TRANS_LOG_TEMP")
src_codes = {r[0] for r in cur.fetchall()}
cur.execute("SELECT DISTINCT TRIM(STATUS_REASON_CODE) FROM dbo.T_TRN_LOG_DAILY")
trn_codes = {r[0] for r in cur.fetchall()}
print(f"  X_T_TRANS_LOG_TEMP codes : {sorted(src_codes)}")
print(f"  T_TRN_LOG_DAILY codes    : {sorted(trn_codes)[:10]}...")
print(f"  Overlap                  : {sorted(src_codes & trn_codes)}")

# ── 4. Apakah OFI di X_T_TRANS_LOG_TEMP match dengan BANK_OFI di T_TRN_LOG_DAILY?
cur.execute("SELECT DISTINCT OFI FROM dbo.X_T_TRANS_LOG_TEMP WHERE OFI IS NOT NULL")
ofi_src = {r[0] for r in cur.fetchall()}
cur.execute("SELECT DISTINCT BANK_OFI FROM dbo.T_TRN_LOG_DAILY WHERE BANK_OFI IS NOT NULL")
ofi_trn = {r[0] for r in cur.fetchall()}
print(f"\n=== OFI/BANK_OFI overlap ===")
print(f"  X_T_TRANS_LOG_TEMP OFI   : {sorted(ofi_src)[:8]}")
print(f"  T_TRN_LOG_DAILY BANK_OFI : {sorted(ofi_trn)[:8]}")
print(f"  Overlap                  : {len(ofi_src & ofi_trn)} BIC sama")

# ── 5. Cek apakah T_TRN_LOG_DAILY bisa direkonstruksi dari X_T_TRANS_LOG_TEMP
print("\n=== Simulasi rekonstruksi T_TRN_LOG_DAILY dari X_T_TRANS_LOG_TEMP ===")
cur.execute("""
    SELECT
        DATEPART(HOUR, LOG_TIMESTAMP)            AS JAM,
        OFI                                      AS BANK_OFI,
        RFI                                      AS BANK_RFI,
        PAYMENT_TYPE,
        TRIM(STATUS_REASON_CODE)                 AS STATUS_REASON_CODE,
        COUNT(*)                                 AS TOTAL
    FROM dbo.X_T_TRANS_LOG_TEMP
    GROUP BY
        DATEPART(HOUR, LOG_TIMESTAMP),
        OFI, RFI, PAYMENT_TYPE,
        TRIM(STATUS_REASON_CODE)
    ORDER BY JAM, BANK_OFI
""")
rows = cur.fetchall()
print(f"  Hasil grouping (per jam) : {len(rows)} baris")
print(f"  Sample:")
for r in rows[:5]:
    print(f"    JAM={r[0]} OFI={r[1]} RFI={r[2]} TYPE={r[3]} CODE={r[4]} TOTAL={r[5]}")

# ── 6. Rekonstruksi per 15 menit
cur.execute("""
    SELECT
        DATEPART(HOUR, LOG_TIMESTAMP)                       AS JAM,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15        AS MENIT_AWAL,
        OFI                                                 AS BANK_OFI,
        TRIM(STATUS_REASON_CODE)                            AS STATUS_REASON_CODE,
        COUNT(*)                                            AS TOTAL
    FROM dbo.X_T_TRANS_LOG_TEMP
    GROUP BY
        DATEPART(HOUR, LOG_TIMESTAMP),
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15,
        OFI,
        TRIM(STATUS_REASON_CODE)
    ORDER BY JAM, MENIT_AWAL, BANK_OFI
""")
rows15 = cur.fetchall()
print(f"\n  Hasil grouping (per 15 menit) : {len(rows15)} baris")
for r in rows15[:5]:
    print(f"    {r[1]:02d}:{r[2]:02d} OFI={r[3]} CODE={r[4]} TOTAL={r[5]}")

conn.close()
