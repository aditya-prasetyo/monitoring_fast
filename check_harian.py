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

sql = open("sql/02_trx_vs_unexpected_err_harian.sql").read()

cursor = conn.cursor()
cursor.execute(sql)
rows = cursor.fetchall()

print(f"{'WAKTU':<10} {'TOTAL_TRX':>12} {'UNEXPECTED_ERR':>15}")
print("-" * 39)
for r in rows:
    print(f"{r[0]:<10} {r[1]:>12,} {r[2]:>15,}")

total_trx = sum(r[1] for r in rows)
total_err = sum(r[2] for r in rows)
print("-" * 39)
print(f"{'TOTAL':<10} {total_trx:>12,} {total_err:>15,}")
print(f"\nTotal rows: {len(rows)}")

cursor.close()
conn.close()
