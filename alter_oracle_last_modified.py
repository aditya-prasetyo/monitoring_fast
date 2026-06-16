"""
Mengubah tipe LAST_MODIFIED di Oracle IPF_TRANS_LOG
dari VARCHAR2(500) menjadi TIMESTAMP(6).

Langkah:
  1. Tambah kolom LAST_MODIFIED_TS TIMESTAMP(6)
  2. Migrate data (konversi varchar -> timestamp, handle 2 format berbeda)
  3. Drop kolom VARCHAR2 lama
  4. Rename kolom baru ke LAST_MODIFIED
"""
import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import oracledb

conn = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
cur = conn.cursor()

# 1. Cek apakah kolom sementara sudah ada (re-run safe)
cur.execute("""
    SELECT COUNT(*) FROM USER_TAB_COLUMNS
    WHERE TABLE_NAME = 'IPF_TRANS_LOG' AND COLUMN_NAME = 'LAST_MODIFIED_TS'
""")
if cur.fetchone()[0] == 0:
    print("Adding LAST_MODIFIED_TS TIMESTAMP(6)...")
    cur.execute("ALTER TABLE IPF_TRANS_LOG ADD (LAST_MODIFIED_TS TIMESTAMP(6))")
    conn.commit()
    print("  OK")
else:
    print("LAST_MODIFIED_TS already exists, skipping ADD")

# 2. Migrate data - handle 2 format:
#    Format A: '2026-06-16 14:32:38.756220'  (YYYY-MM-DD HH24:MI:SS.FF6) - dari dummy generator
#    Format B: 'TIMESTAMP''2026-05-04 ...'   (Oracle literal, dari data lama)
print("Migrating VARCHAR2 -> TIMESTAMP...")
cur.execute("""
    UPDATE IPF_TRANS_LOG
    SET LAST_MODIFIED_TS = CASE
        WHEN REGEXP_LIKE(LAST_MODIFIED, '^[0-9]{4}-[0-9]{2}-[0-9]{2}')
            THEN TO_TIMESTAMP(LAST_MODIFIED, 'YYYY-MM-DD HH24:MI:SS.FF6')
        WHEN LAST_MODIFIED LIKE 'TIMESTAMP''%'
            THEN TO_TIMESTAMP(
                    REGEXP_SUBSTR(LAST_MODIFIED, '[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:.]+'),
                    'YYYY-MM-DD HH24:MI:SS.FF3'
                 )
        ELSE NULL
    END
    WHERE LAST_MODIFIED_TS IS NULL
""")
migrated = cur.rowcount
conn.commit()
print(f"  Migrated {migrated:,} rows")

# Cek apakah ada yang NULL (tidak ter-migrate)
cur.execute("SELECT COUNT(*) FROM IPF_TRANS_LOG WHERE LAST_MODIFIED IS NOT NULL AND LAST_MODIFIED_TS IS NULL")
unmigrated = cur.fetchone()[0]
if unmigrated > 0:
    print(f"  WARNING: {unmigrated} rows could not be migrated (unknown format)")
    cur.execute("SELECT DISTINCT SUBSTR(LAST_MODIFIED, 1, 30) FROM IPF_TRANS_LOG WHERE LAST_MODIFIED IS NOT NULL AND LAST_MODIFIED_TS IS NULL AND ROWNUM <= 5")
    for r in cur.fetchall():
        print(f"    Sample: '{r[0]}'")
    print("  Rows with NULL LAST_MODIFIED_TS will be left as-is (NULL).")

# 3. Drop kolom VARCHAR2 lama
print("Dropping old VARCHAR2 LAST_MODIFIED column...")
cur.execute("ALTER TABLE IPF_TRANS_LOG DROP COLUMN LAST_MODIFIED")
conn.commit()
print("  OK")

# 4. Rename kolom baru
print("Renaming LAST_MODIFIED_TS -> LAST_MODIFIED...")
cur.execute("ALTER TABLE IPF_TRANS_LOG RENAME COLUMN LAST_MODIFIED_TS TO LAST_MODIFIED")
conn.commit()
print("  OK")

# 5. Verifikasi
print()
print("=== Verification ===")
cur.execute("""
    SELECT COLUMN_NAME, DATA_TYPE, DATA_SCALE
    FROM USER_TAB_COLUMNS
    WHERE TABLE_NAME = 'IPF_TRANS_LOG' AND COLUMN_NAME = 'LAST_MODIFIED'
""")
r = cur.fetchone()
print(f"  Column : {r[0]}  Type : {r[1]}({r[2]})")

cur.execute("SELECT COUNT(*), MAX(LAST_MODIFIED), MIN(LAST_MODIFIED) FROM IPF_TRANS_LOG")
r = cur.fetchone()
print(f"  Rows   : {r[0]:,}")
print(f"  MAX LM : {r[1]}")
print(f"  MIN LM : {r[2]}")

conn.close()
print()
print("Done. LAST_MODIFIED is now TIMESTAMP(6).")
