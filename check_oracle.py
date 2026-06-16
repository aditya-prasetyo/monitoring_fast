import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import oracledb

conn = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
cur = conn.cursor()

print("=== Counts ===")
cur.execute("SELECT COUNT(*) FROM IPF_TRANS_LOG")
print(f"  Total rows : {cur.fetchone()[0]:,}")

# Row dengan format baru (YYYY-MM-DD) yang bisa di-parse
cur.execute("""
    SELECT COUNT(*) FROM IPF_TRANS_LOG
    WHERE REGEXP_LIKE(LAST_MODIFIED, '^[0-9]{4}-[0-9]{2}-[0-9]{2}')
""")
print(f"  YYYY-MM-DD format : {cur.fetchone()[0]:,}")

# Row dengan format lama (NLS default DD-MON-YY)
cur.execute("""
    SELECT COUNT(*) FROM IPF_TRANS_LOG
    WHERE NOT REGEXP_LIKE(LAST_MODIFIED, '^[0-9]{4}-[0-9]{2}-[0-9]{2}')
      AND LAST_MODIFIED IS NOT NULL
""")
print(f"  Other format      : {cur.fetchone()[0]:,}")

# Simulasi query Pentaho yang benar
print()
print("=== Pentaho query simulation (correct) ===")
wm = '2000-01-01 00:00:00'
try:
    cur.execute("""
        SELECT COUNT(*) FROM IPF_TRANS_LOG
        WHERE REGEXP_LIKE(LAST_MODIFIED, '^[0-9]{4}-[0-9]{2}-[0-9]{2}')
          AND TO_TIMESTAMP(LAST_MODIFIED, 'YYYY-MM-DD HH24:MI:SS.FF6')
                > TO_TIMESTAMP(:wm, 'YYYY-MM-DD HH24:MI:SS')
          AND TO_TIMESTAMP(LAST_MODIFIED, 'YYYY-MM-DD HH24:MI:SS.FF6')
                <= SYSTIMESTAMP - INTERVAL '1' MINUTE
    """, wm=wm)
    print(f"  Result : {cur.fetchone()[0]:,} rows")
except Exception as e:
    print(f"  ERROR  : {e}")

# Sample nilai LAST_MODIFIED
print()
print("=== Sample LAST_MODIFIED values ===")
cur.execute("SELECT LAST_MODIFIED FROM IPF_TRANS_LOG WHERE ROWNUM <= 3")
for r in cur.fetchall():
    print(f"  '{r[0]}'")

conn.close()
