import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import oracledb

conn = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
cur = conn.cursor()

# Simulasi NLS Pentaho terburuk
cur.execute("ALTER SESSION SET NLS_DATE_FORMAT = 'DD-MON-RR'")
cur.execute("ALTER SESSION SET NLS_TIMESTAMP_FORMAT = 'DD-MON-RR HH.MI.SSXFF AM'")
cur.execute("ALTER SESSION SET NLS_TIMESTAMP_TZ_FORMAT = 'DD-MON-RR HH.MI.SSXFF AM TZR'")

wm = '2025-01-01 00:00:00'

# Semua kolom timestamp dikembalikan sebagai VARCHAR via TO_CHAR
cur.execute("""
    SELECT
        BANK_ID,
        TO_CHAR(LOG_TIMESTAMP, 'YYYY-MM-DD HH24:')
            || LPAD(FLOOR(EXTRACT(MINUTE FROM LOG_TIMESTAMP) / 5) * 5, 2, '0')
            || ':00'                            AS BUCKET_DT,
        STATUS_REASON_CODE,
        COUNT(*)                               AS TOTAL_TRX,
        SUM(D_AMOUNT)                          AS TOTAL_NOMINAL,
        TO_CHAR(MAX(LAST_MODIFIED), 'YYYY-MM-DD HH24:MI:SS.FF6') AS SRC_LAST_MODIFIED
    FROM IPF_TRANS_LOG
    WHERE LAST_MODIFIED > TO_TIMESTAMP(:wm, 'YYYY-MM-DD HH24:MI:SS')
      AND LAST_MODIFIED <= CAST(SYSTIMESTAMP AS TIMESTAMP(6)) - NUMTODSINTERVAL(1, 'MINUTE')
    GROUP BY
        BANK_ID,
        TO_CHAR(LOG_TIMESTAMP, 'YYYY-MM-DD HH24:')
            || LPAD(FLOOR(EXTRACT(MINUTE FROM LOG_TIMESTAMP) / 5) * 5, 2, '0')
            || ':00',
        STATUS_REASON_CODE
""", wm=wm)

rows = cur.fetchall()
print(f"Total groups: {len(rows)}")
print(f"Types: {[str(d[1]) for d in cur.description]}")
print()
print(f"{'BANK_ID':<12} {'BUCKET_DT':<22} {'CODE':<8} {'TRX':>5} {'NOMINAL':>15}  SRC_LM")
print('-' * 90)
for r in rows[:10]:
    print(f"{str(r[0]):<12} {str(r[1]):<22} {str(r[2]):<8} {r[3]:>5} {float(r[4]):>15,.2f}  {r[5]}")

conn.close()
