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

sql = open("sql/04_kenaikan_nominal_trx.sql").read()

cursor = conn.cursor()
cursor.execute(sql)
rows = cursor.fetchall()

print(f"{'NO':<4} {'BIC':<12} {'TIME_PERIOD':<16} {'AVG_30D':>22} {'CUR_NOMINAL':>22} {'PCT_NAIK':>12}")
print("-" * 92)
for r in rows:
    print(f"{r[0]:<4} {r[1]:<12} {r[2]:<16} {float(r[3]):>22,.0f} {float(r[4]):>22,.0f} {float(r[5]):>11.2f}%")

print(f"\nTotal BIC melebihi threshold 20%: {len(rows)}")
cursor.close()
conn.close()
