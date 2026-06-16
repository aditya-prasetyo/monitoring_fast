import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!',
                       database='grafana_db', tds_version='7.4')
cur = conn.cursor()

cur.execute("ALTER TABLE dbo.T_TRX_5MIN_AGG ALTER COLUMN SRC_LAST_MODIFIED DATETIME2 NOT NULL")
conn.commit()

cur.execute("""
    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_NAME = 'T_TRX_5MIN_AGG' AND COLUMN_NAME = 'SRC_LAST_MODIFIED'
""")
r = cur.fetchone()
print(f"Column: {r[0]}  Type: {r[1]}  Nullable: {r[2]}")
conn.close()
