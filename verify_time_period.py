import os, pymssql
from dotenv import load_dotenv
load_dotenv("config.env")
conn = pymssql.connect(server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD"))
cur = conn.cursor()

for label, path in [
    ("04 - Kenaikan Nominal", "sql/04_kenaikan_nominal_trx.sql"),
    ("05 - Kenaikan Reject U258", "sql/05_kenaikan_reject_u258.sql"),
]:
    cur.execute(open(path).read())
    rows = cur.fetchall()
    print(f"{label}:")
    if rows:
        for r in rows[:3]:
            print(f"  BIC={r[1]}  TIME_PERIOD={r[2]}")
    else:
        print("  (0 rows)")

conn.close()
