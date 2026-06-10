import os, pymssql
from dotenv import load_dotenv
load_dotenv("config.env")
conn = pymssql.connect(server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD"))
cur = conn.cursor()

# 1. Struktur & range
cur.execute("SELECT TOP 0 * FROM dbo.X_T_TRANS_LOG_TEMP")
print("Kolom:", [d[0] for d in cur.description])

cur.execute("SELECT MIN(LOG_TIMESTAMP), MAX(LOG_TIMESTAMP), COUNT(*) FROM dbo.X_T_TRANS_LOG_TEMP")
mn, mx, cnt = cur.fetchone()
print(f"Range : {mn} s.d {mx}")
print(f"Rows  : {cnt:,}")

# 2. Distinct STATE
cur.execute("SELECT DISTINCT STATE FROM dbo.X_T_TRANS_LOG_TEMP ORDER BY STATE")
print("STATE :", [r[0].strip() for r in cur.fetchall()])

# 3. Top STATUS_REASON_CODE
cur.execute("SELECT TOP 10 STATUS_REASON_CODE, COUNT(*) AS CNT FROM dbo.X_T_TRANS_LOG_TEMP GROUP BY STATUS_REASON_CODE ORDER BY CNT DESC")
print("\nTop STATUS_REASON_CODE:")
for r in cur.fetchall():
    print(f"  {r[0].strip()}: {r[1]:,}")

# 4. Sample U258
cur.execute("SELECT TOP 3 * FROM dbo.X_T_TRANS_LOG_TEMP WHERE TRIM(STATUS_REASON_CODE) = 'U258'")
rows = cur.fetchall()
print(f"\nSample U258: {len(rows)} baris")
for r in rows:
    print(f"  {r}")

# 5. Grouping per 15 menit
cur.execute("""
SELECT
    CAST(LOG_TIMESTAMP AS DATE)                         AS TGL,
    DATEPART(HOUR,   LOG_TIMESTAMP)                     AS JAM,
    (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15        AS MENIT_AWAL,
    OFI,
    COUNT(*) AS TOTAL
FROM dbo.X_T_TRANS_LOG_TEMP
GROUP BY
    CAST(LOG_TIMESTAMP AS DATE),
    DATEPART(HOUR,   LOG_TIMESTAMP),
    (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15,
    OFI
ORDER BY TGL, JAM, MENIT_AWAL
""")
rows = cur.fetchall()
print(f"\nGrouping 15 menit: {len(rows)} kombinasi")
print(f"{'TGL':<12} {'JAM':>4} {'MENIT':>6} {'OFI':<12} {'TOTAL':>8}")
print("-" * 48)
for r in rows[:10]:
    print(f"{str(r[0]):<12} {r[1]:>4} {r[2]:>6} {r[3]:<12} {r[4]:>8}")

conn.close()
