import sys, re
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

renames = [
    ("V_UC01_TRX_ERROR_PERJAM",     "V_UC02_TRX_ERROR_PERJAM"),
    ("V_UC02_BIC_ERROR",            "V_UC03_BIC_ERROR"),
    ("V_UC03_LIKUIDITAS",           "V_UC04_LIKUIDITAS"),
    ("V_UC04_KENAIKAN_NOMINAL",     "V_UC05_KENAIKAN_NOMINAL"),
    ("V_UC05_KENAIKAN_REJECT_U258", "V_UC06_KENAIKAN_REJECT_U258"),
]

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!', database='grafana_db', tds_version='7.4')
cur = conn.cursor()

for old, new in renames:
    # Get view definition
    cur.execute(f"SELECT definition FROM sys.sql_modules WHERE object_id = OBJECT_ID('dbo.{old}')")
    row = cur.fetchone()
    if not row:
        print(f"  NOT FOUND: {old}")
        continue
    definition = row[0]

    # Replace old name with new name in CREATE VIEW line
    new_def = re.sub(
        rf'CREATE\s+VIEW\s+(?:dbo\.)?{old}',
        f'CREATE VIEW dbo.{new}',
        definition,
        flags=re.IGNORECASE
    )

    # Drop old, create new
    cur.execute(f"DROP VIEW dbo.{old}")
    conn.commit()
    cur.execute(new_def)
    conn.commit()
    print(f"  {old}  ->  {new}  OK")

print("\nViews in grafana_db:")
cur.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.VIEWS WHERE TABLE_NAME LIKE 'V_UC%' ORDER BY TABLE_NAME")
for r in cur.fetchall():
    print(f"  {r[0]}")

conn.close()
