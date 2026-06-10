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

sql = open("sql/03_peserta_melebihi_threshold.sql").read()

cursor = conn.cursor()
cursor.execute(sql)
rows = cursor.fetchall()

print(f"{'NO':<4} {'BIC':<12} {'TIME_EVENT':<12} {'%_ERR':>8} {'VOL_ERR':>12}")
print("-" * 52)
for r in rows:
    print(f"{r[0]:<4} {r[1]:<12} {r[2]:<12} {float(r[3]):>7.2f}% {r[4]:>12,}")

print(f"\nTotal peserta melebihi threshold: {len(rows)}")
cursor.close()
conn.close()
