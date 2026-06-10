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

sql = open("sql/01_trx_vs_unexpected_err_30hari.sql").read()

cursor = conn.cursor()
cursor.execute(sql)
rows = cursor.fetchall()

print(f"{'TGL':<15} {'TOTAL_TRX':>12} {'UNEXPECTED_ERR':>15} {'PCT_ERR':>9}")
print("-" * 55)
for r in rows:
    print(f"{str(r[0]):<15} {r[1]:>12,} {r[2]:>15,} {float(r[3]):>8.2f}%")

total_trx = sum(r[1] for r in rows)
total_err = sum(r[2] for r in rows)
pct = total_err * 100 / total_trx if total_trx else 0
print("-" * 55)
print(f"{'TOTAL':<15} {total_trx:>12,} {total_err:>15,} {pct:>8.2f}%")
print(f"\nTotal rows: {len(rows)}")

cursor.close()
conn.close()
