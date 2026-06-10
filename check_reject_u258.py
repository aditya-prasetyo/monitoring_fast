import os
import pymssql
from dotenv import load_dotenv

load_dotenv("config.env")

conn = pymssql.connect(
    server=os.getenv("MSSQL_HOST"),
    port=os.getenv("MSSQL_PORT"),
    database="obda",
    user=os.getenv("MSSQL_USER"),
    password=os.getenv("MSSQL_PASSWORD"),
)

sql = open("sql/05_kenaikan_reject_u258.sql").read()

cursor = conn.cursor()
cursor.execute(sql)
rows = cursor.fetchall()

print(f"{'NO':<4} {'BIC':<12} {'TIME_PERIOD':<16} {'HARI':>6} {'AVG_REJECT':>12} {'CUR_REJECT':>12} {'PCT_NAIK':>10}")
print("-" * 78)
for r in rows:
    print(f"{r[0]:<4} {r[1]:<12} {r[2]:<16} {r[3]:>6} {float(r[4]):>12,.0f} {r[5]:>12,} {float(r[6]):>9.2f}%")

print(f"\nTotal: {len(rows)} BIC")
cursor.close()
conn.close()
