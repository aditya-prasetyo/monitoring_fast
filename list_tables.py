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

cursor = conn.cursor()
cursor.execute("""
    SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
    FROM INFORMATION_SCHEMA.TABLES
    ORDER BY TABLE_SCHEMA, TABLE_NAME
""")

rows = cursor.fetchall()
print(f"{'Schema':<20} {'Table Name':<50} {'Type':<10}")
print("-" * 80)
for schema, name, ttype in rows:
    print(f"{schema:<20} {name:<50} {ttype:<10}")

print(f"\nTotal: {len(rows)} table(s)")

cursor.close()
conn.close()
