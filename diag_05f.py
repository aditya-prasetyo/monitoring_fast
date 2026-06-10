import os, pymssql
from dotenv import load_dotenv
load_dotenv("config.env")
conn = pymssql.connect(server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD"))
cur = conn.cursor()

print("=== U258 di T_TRN_LOG_DAILY (CURRENT) ===")
cur.execute("""
    SELECT BANK_OFI, CAST(LOG_TIME AS INT) AS JAM, SUM(TOTAL) AS REJECT
    FROM dbo.T_TRN_LOG_DAILY
    WHERE STATUS_REASON_CODE = 'U258' AND BANK_OFI IS NOT NULL
    GROUP BY BANK_OFI, CAST(LOG_TIME AS INT)
    ORDER BY JAM, BANK_OFI
""")
cur_rows = cur.fetchall()
for r in cur_rows: print(f"  BIC={r[0]}  JAM={r[1]}  REJECT={r[2]}")

print("\n=== U258 di T_TRN_DET_DAILY (HISTORICAL, JAM=0, 30H) ===")
cur.execute("""
    SELECT BANK_OFI, COUNT(DISTINCT LOG_DATE) AS HARI, AVG(SUM_R) AS AVG_REJECT
    FROM (
        SELECT LOG_DATE, BANK_OFI, SUM(TOTAL) AS SUM_R
        FROM dbo.T_TRN_DET_DAILY
        WHERE STATUS_REASON_CODE = 'U258'
          AND CAST(LOG_TIME AS INT) = 0
          AND LOG_DATE >= DATEADD(day,-30,CAST(GETDATE() AS DATE))
          AND LOG_DATE < CAST(GETDATE() AS DATE)
        GROUP BY LOG_DATE, BANK_OFI
    ) x GROUP BY BANK_OFI ORDER BY BANK_OFI
""")
hist_rows = cur.fetchall()
for r in hist_rows: print(f"  BIC={r[0]}  HARI={r[1]}  AVG={r[2]:.1f}")

cur_set  = {r[0] for r in cur_rows}
hist_set = {r[0] for r in hist_rows}
print(f"\nOverlap (INNER JOIN match) : {cur_set & hist_set}")
print(f"Current only (no histori)  : {cur_set - hist_set}")
print(f"Histori only (no current)  : {hist_set - cur_set}")
conn.close()
