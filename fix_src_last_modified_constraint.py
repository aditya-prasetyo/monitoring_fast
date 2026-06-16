import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!',
                       database='grafana_db', tds_version='7.4')
cur = conn.cursor()

# Cari semua default constraint di T_TRX_5MIN_AGG
cur.execute("""
    SELECT dc.name AS constraint_name, c.name AS column_name
    FROM sys.default_constraints dc
    JOIN sys.columns c ON dc.parent_object_id = c.object_id
                      AND dc.parent_column_id = c.column_id
    WHERE OBJECT_NAME(dc.parent_object_id) = 'T_TRX_5MIN_AGG'
""")
constraints = cur.fetchall()

if not constraints:
    print("No default constraints found on T_TRX_5MIN_AGG.")
else:
    for constraint_name, column_name in constraints:
        print(f"Dropping constraint [{constraint_name}] on column [{column_name}]...")
        cur.execute(f"ALTER TABLE dbo.T_TRX_5MIN_AGG DROP CONSTRAINT [{constraint_name}]")
        conn.commit()
        print("  OK")

print("Done.")
conn.close()
