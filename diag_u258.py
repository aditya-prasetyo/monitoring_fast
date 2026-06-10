import os, pymssql
from dotenv import load_dotenv
load_dotenv("config.env")
conn = pymssql.connect(server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD"))
cur = conn.cursor()

print("=== CURRENT_PERIOD: U258 di T_TRN_LOG_DAILY ===")
cur.execute("""
    SELECT CAST(LOG_TIME AS INT) AS JAM, BANK_OFI, SUM(TOTAL) AS CUR_REJECT
    FROM dbo.T_TRN_LOG_DAILY
    WHERE STATUS_REASON_CODE = 'U258' AND BANK_OFI IS NOT NULL
    GROUP BY CAST(LOG_TIME AS INT), BANK_OFI
""")
cur_rows = cur.fetchall()
for r in cur_rows: print(f"  JAM={r[0]}, BIC={r[1]}, CUR_REJECT={r[2]}")

print("\n=== HISTORICAL_AVG: U258 di T_TRN_DET_DAILY per JAM & BIC ===")
cur.execute("""
    SELECT CAST(LOG_TIME AS INT) AS JAM, BANK_OFI,
           AVG(SUM_REJECT) AS AVG_REJECT, COUNT(DISTINCT LOG_DATE) AS HARI
    FROM (
        SELECT LOG_DATE, CAST(LOG_TIME AS INT) AS LOG_TIME, BANK_OFI, SUM(TOTAL) AS SUM_REJECT
        FROM dbo.T_TRN_DET_DAILY
        WHERE STATUS_REASON_CODE = 'U258' AND BANK_OFI IS NOT NULL
          AND LOG_DATE >= DATEADD(day,-30,CAST(GETDATE() AS DATE))
          AND LOG_DATE < CAST(GETDATE() AS DATE)
        GROUP BY LOG_DATE, CAST(LOG_TIME AS INT), BANK_OFI
    ) x
    GROUP BY LOG_TIME, BANK_OFI
    ORDER BY JAM, BANK_OFI
""")
hist_rows = cur.fetchall()
for r in hist_rows: print(f"  JAM={r[0]}, BIC={r[1]}, AVG={r[2]:.1f}, HARI={r[3]}")

print("\n=== OVERLAP JAM & BIC ===")
cur_set = {(r[0], r[1]) for r in cur_rows}
hist_set = {(r[0], r[1]) for r in hist_rows}
overlap = cur_set & hist_set
print(f"  Current BICs: {cur_set}")
print(f"  Hist BICs   : {hist_set}")
print(f"  Overlap     : {overlap}")
conn.close()
