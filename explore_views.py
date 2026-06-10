import os, pymssql
from dotenv import load_dotenv
load_dotenv("config.env")
conn = pymssql.connect(server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD"))
cur = conn.cursor()

views = [
    "V_TRN_DET_DAILY",
    "V_TRN_DET_DAILY_OFI_TOTAL",
    "V_TRN_DET_DAILY_RFI_TOTAL",
    "V_TRN_DET_DAILY_REJECT_TOTAL",
    "V_TRN_DET_DAILY_TOTAL",
    "V_TRN_LOG_DAILY",
    "V_TRN_LOG_DAILY_DETAIL",
    "V_TRN_LOG_DAILY_BATCH",
    "V_TRN_LOG_DAILY_BATCH_2",
    "V_TRN_LOG_DAILY_OFI_TOTAL",
    "V_TRN_LOG_DAILY_RFI_TOTAL",
    "V_TRN_LOG_DAILY_OFI_REJECT_TOTAL",
    "V_TRN_LOG_DAILY_RFI_REJECT_TOTAL",
    "V_TRN_LOG_DAILY_REJECT_TOTAL",
    "V_TRN_LOG_DAILY_PAYMENT",
    "V_TRN_LOG_DAILY_TOTAL",
    "V_TRN_SUM_DAILY",
    "V_TRN_SUM_DAILY_TOTAL",
]

for v in views:
    cur.execute(f"SELECT TOP 0 * FROM dbo.{v}")
    cols = [d[0] for d in cur.description]
    cur.execute(f"SELECT COUNT(*) FROM dbo.{v}")
    count = cur.fetchone()[0]

    # Flag jika punya kolom waktu yang mungkin granular
    time_cols = [c for c in cols if any(k in c.upper() for k in
                 ["TIME","TIMESTAMP","MINUTE","MIN","MENIT","PERIOD"])]

    print(f"{v} ({count:,} rows)")
    print(f"  Kolom     : {cols}")
    if time_cols:
        print(f"  *** Time  : {time_cols}")
    print()

conn.close()
