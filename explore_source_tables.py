import os, oracledb
from dotenv import load_dotenv

load_dotenv("config.env")
ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

print("\n" + "="*80)
print(" STRUKTUR TABEL SOURCE DB (ORACLE)")
print("="*80)

# ── IPF_MESSAGE ──────────────────────────────────────────────────────────
print("\n[1] TABEL: IPF_MESSAGE")
print("-" * 80)
oc.execute("""
    SELECT COLUMN_NAME, DATA_TYPE, NULLABLE
    FROM USER_TAB_COLUMNS
    WHERE TABLE_NAME = 'IPF_MESSAGE'
    ORDER BY COLUMN_ID
""")
print(f"{'KOLOM':<40} {'TIPE':<20} {'NULL':<10}")
print("-" * 80)
for col, dtype, nullable in oc.fetchall():
    print(f"{col:<40} {dtype:<20} {nullable:<10}")

# ── IPF_TRANS_LOG ────────────────────────────────────────────────────────
print("\n[2] TABEL: IPF_TRANS_LOG")
print("-" * 80)
oc.execute("""
    SELECT COLUMN_NAME, DATA_TYPE, NULLABLE
    FROM USER_TAB_COLUMNS
    WHERE TABLE_NAME = 'IPF_TRANS_LOG'
    ORDER BY COLUMN_ID
""")
print(f"{'KOLOM':<40} {'TIPE':<20} {'NULL':<10}")
print("-" * 80)
for col, dtype, nullable in oc.fetchall():
    print(f"{col:<40} {dtype:<20} {nullable:<10}")

# ── Sample data dari IPF_MESSAGE ─────────────────────────────────────────
print("\n[3] SAMPLE DATA: IPF_MESSAGE (5 baris pertama)")
print("-" * 80)
oc.execute("""
    SELECT
        TENANT_ID,
        BANK_ID,
        MESSAGE_ID,
        MESSAGE_TYPE,
        LOG_TIMESTAMP,
        TRUNC(LOG_TIMESTAMP) AS LOG_DATE,
        EXTRACT(HOUR FROM LOG_TIMESTAMP) AS LOG_HOUR,
        CASE WHEN MESSAGE_TYPE NOT IN ('AdmnResp', 'pacs.008', 'camt.029')
             THEN 'ERROR' ELSE 'OK' END AS STATUS
    FROM IPF_MESSAGE
    WHERE ROWNUM <= 5
    ORDER BY LOG_TIMESTAMP DESC
""")
cols = [d[0] for d in oc.description]
print(f"{'TENANT_ID':<15} {'BANK_ID':<15} {'MESSAGE_TYPE':<20} {'LOG_TIMESTAMP':<25} {'STATUS':<10}")
print("-" * 80)
for r in oc.fetchall():
    print(f"{str(r[0]):<15} {str(r[1]):<15} {str(r[3]):<20} {str(r[4]):<25} {str(r[7]):<10}")

# ── Sample data dari IPF_TRANS_LOG ───────────────────────────────────────
print("\n[4] SAMPLE DATA: IPF_TRANS_LOG (5 baris pertama)")
print("-" * 80)
oc.execute("""
    SELECT
        TENANT_ID,
        BANK_ID,
        TRN,
        STATE,
        STATUS_REASON_CODE,
        LOG_TIMESTAMP,
        TRUNC(LOG_TIMESTAMP) AS LOG_DATE
    FROM IPF_TRANS_LOG
    WHERE ROWNUM <= 5
    ORDER BY LOG_TIMESTAMP DESC
""")
print(f"{'TENANT_ID':<15} {'BANK_ID':<15} {'STATE':<15} {'STATUS_CODE':<15} {'LOG_TIMESTAMP':<25}")
print("-" * 80)
for r in oc.fetchall():
    print(f"{str(r[0]):<15} {str(r[1]):<15} {str(r[3]):<15} {str(r[4]):<15} {str(r[5]):<25}")

# ── Kolom yang digunakan untuk ETL ───────────────────────────────────────
print("\n[5] KOLOM YANG DIGUNAKAN UNTUK ETL")
print("-" * 80)
print("\nTabel: IPF_MESSAGE")
print("  Kolom yang digunakan:")
print("    - LOG_TIMESTAMP        : Extract date, hour, minute untuk grouping")
print("    - MESSAGE_ID           : Unique identifier untuk tracking")
print("    - MESSAGE_TYPE         : Untuk filter unexpected error")
print("    - BANK_ID              : Dimensi untuk analisis per bank")
print("    - TENANT_ID            : Dimensi untuk multi-tenant")

print("\nTabel: IPF_TRANS_LOG")
print("  Kolom yang digunakan:")
print("    - LOG_TIMESTAMP        : Extract date, hour, minute untuk grouping")
print("    - TRN                  : Transaction identifier")
print("    - STATE                : Untuk filter unexpected error (NOT IN SETTLED, ACCEPTED)")
print("    - STATUS_REASON_CODE   : Informasi reason code")
print("    - BANK_OFI/BANK_ID     : Dimensi untuk analisis per bank")

oc.close()
ora.close()
