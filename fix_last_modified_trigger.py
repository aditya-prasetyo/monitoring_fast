"""
Cek dan drop trigger bermasalah di IPF_TRANS_LOG yang menyebabkan LAST_MODIFIED = NULL.
Trigger lama (dari era VARCHAR2) tidak kompatibel dengan TIMESTAMP(6).
"""
import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import oracledb

conn = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
cur  = conn.cursor()

cur.execute("""
    SELECT trigger_name, trigger_type, triggering_event, status
    FROM user_triggers
    WHERE table_name = 'IPF_TRANS_LOG'
    ORDER BY trigger_name
""")
triggers = cur.fetchall()

if not triggers:
    print("Tidak ada trigger pada IPF_TRANS_LOG.")
else:
    print(f"Ditemukan {len(triggers)} trigger pada IPF_TRANS_LOG:\n")
    for name, ttype, event, status in triggers:
        print(f"  [{status}] {name}  ({ttype} - {event})")

        cur2 = conn.cursor()
        cur2.execute("""
            SELECT trigger_body
            FROM user_triggers
            WHERE trigger_name = :n
        """, n=name)
        body = cur2.fetchone()
        if body:
            print(f"  Body:\n{body[0]}\n")

        drop = input(f"  Drop trigger [{name}]? (y/n): ").strip().lower()
        if drop == 'y':
            cur.execute(f"DROP TRIGGER {name}")
            print(f"  -> Trigger [{name}] dropped.\n")
        else:
            print(f"  -> Trigger [{name}] dibiarkan.\n")

print("Selesai.")
conn.close()
