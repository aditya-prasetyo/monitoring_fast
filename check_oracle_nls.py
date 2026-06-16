import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import oracledb

conn = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
cur = conn.cursor()

print("=== NLS Session Parameters ===")
cur.execute("""
    SELECT PARAMETER, VALUE
    FROM NLS_SESSION_PARAMETERS
    WHERE PARAMETER IN (
        'NLS_DATE_FORMAT', 'NLS_TIMESTAMP_FORMAT',
        'NLS_TIMESTAMP_TZ_FORMAT', 'NLS_DATE_LANGUAGE'
    )
    ORDER BY PARAMETER
""")
for r in cur.fetchall():
    print(f"  {r[0]:<30} = {r[1]}")

print()
print("=== Test: simulate Pentaho NLS (DD-MON-RR) ===")
# Pentaho JDBC biasanya menggunakan NLS default Oracle: DD-MON-RR
cur.execute("ALTER SESSION SET NLS_TIMESTAMP_FORMAT = 'DD-MON-RR HH.MI.SSXFF AM'")
cur.execute("ALTER SESSION SET NLS_DATE_FORMAT = 'DD-MON-RR'")

try:
    cur.execute("""
        SELECT COUNT(*) FROM IPF_TRANS_LOG
        WHERE LAST_MODIFIED > TO_TIMESTAMP('2000-01-01 00:00:00', 'YYYY-MM-DD HH24:MI:SS')
          AND LAST_MODIFIED <= SYSTIMESTAMP - NUMTODSINTERVAL(1, 'MINUTE')
    """)
    print(f"  SYSTIMESTAMP with DD-MON-RR NLS -> OK: {cur.fetchone()[0]:,} rows")
except Exception as e:
    print(f"  SYSTIMESTAMP with DD-MON-RR NLS -> ERROR: {e}")

try:
    cur.execute("""
        SELECT COUNT(*) FROM IPF_TRANS_LOG
        WHERE LAST_MODIFIED > TO_TIMESTAMP('2000-01-01 00:00:00', 'YYYY-MM-DD HH24:MI:SS')
          AND LAST_MODIFIED <= LOCALTIMESTAMP - NUMTODSINTERVAL(1, 'MINUTE')
    """)
    print(f"  LOCALTIMESTAMP with DD-MON-RR NLS -> OK: {cur.fetchone()[0]:,} rows")
except Exception as e:
    print(f"  LOCALTIMESTAMP with DD-MON-RR NLS -> ERROR: {e}")

conn.close()
