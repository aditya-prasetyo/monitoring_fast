import os, random
from datetime import date, timedelta
import pymssql
from dotenv import load_dotenv

load_dotenv("config.env")
conn = pymssql.connect(
    server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD")
)
cur = conn.cursor()

# BIC yang akan punya data U258
BICS = ["JAGBIDJA", "BRINIDJA", "CENAIDJA", "BNINIDJA", "PDJGIDJ1",
        "BMRIIDJA", "BDINIDJA", "SYNIIDJA", "MUABIDJA", "MNDOIDJA"]

# Time periods yang tersedia (JAM = 0-23)
TIME_PERIODS = [0, 1, 2, 6, 9, 12, 15, 18, 21]

today = date.today()

# ── 1. T_TRN_DET_DAILY: historis D-30 dengan variasi time period ────────
print("Seeding T_TRN_DET_DAILY (historis D-30, variasi time period)...")
rows_det = []
for days_back in range(1, 31):
    log_date = today - timedelta(days=days_back)
    for jam in TIME_PERIODS:
        for bic in BICS:
            # Base reject: 10-30 per kombinasi (rendah agar hari ini bisa naik signifikan)
            base_reject = random.randint(10, 30)
            rows_det.append((
                log_date.strftime("%Y-%m-%d"),
                float(jam),
                bic,
                random.choice(BICS),  # BANK_RFI
                10.0,                  # PAYMENT_TYPE
                "U258",
                base_reject,
                0.0
            ))

cur.executemany(
    "INSERT INTO dbo.T_TRN_DET_DAILY "
    "(LOG_DATE,LOG_TIME,BANK_OFI,BANK_RFI,PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL,AMOUNT) "
    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
    rows_det
)
conn.commit()
print(f"  Inserted {len(rows_det)} rows ke T_TRN_DET_DAILY")

# ── 2. T_TRN_LOG_DAILY: hari ini dengan variasi time period ─────────────
print("\nSeeding T_TRN_LOG_DAILY (hari ini, variasi time period)...")
rows_log = []
for jam in TIME_PERIODS:
    for bic in BICS:
        # Current reject: 50-150 (lebih tinggi dari historis → kenaikan > 20%)
        cur_reject = random.randint(50, 150)
        rows_log.append((
            float(jam),
            bic,
            random.choice(BICS),  # BANK_RFI
            10.0,
            "U258",
            cur_reject,
            0.0
        ))

cur.executemany(
    "INSERT INTO dbo.T_TRN_LOG_DAILY "
    "(LOG_TIME,BANK_OFI,BANK_RFI,PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL,AMOUNT) "
    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
    rows_log
)
conn.commit()
print(f"  Inserted {len(rows_log)} rows ke T_TRN_LOG_DAILY")

# ── Verifikasi ───────────────────────────────────────────────────────────
print("\nVerifikasi hasil seeding:")
cur.execute("""
    SELECT CAST(LOG_TIME AS INT) AS JAM, COUNT(DISTINCT BANK_OFI) AS JUMLAH_BIC,
           SUM(TOTAL) AS TOTAL_REJECT
    FROM dbo.T_TRN_LOG_DAILY
    WHERE STATUS_REASON_CODE = 'U258' AND BANK_OFI IS NOT NULL
    GROUP BY CAST(LOG_TIME AS INT) ORDER BY JAM
""")
print("T_TRN_LOG_DAILY U258 per jam:")
for r in cur.fetchall():
    print(f"  JAM={r[0]:02d}:00  BIC={r[1]}  TOTAL_REJECT={r[2]}")

cur.execute("""
    SELECT COUNT(DISTINCT LOG_DATE) AS HARI, COUNT(DISTINCT BANK_OFI) AS BIC,
           COUNT(DISTINCT CAST(LOG_TIME AS INT)) AS JAM_UNIK
    FROM dbo.T_TRN_DET_DAILY
    WHERE STATUS_REASON_CODE = 'U258'
      AND LOG_DATE >= DATEADD(day,-30,CAST(GETDATE() AS DATE))
      AND LOG_DATE < CAST(GETDATE() AS DATE)
""")
r = cur.fetchone()
print(f"\nT_TRN_DET_DAILY U258 (30H): {r[0]} hari, {r[1]} BIC unik, {r[2]} jam unik")

cur.close()
conn.close()
print("\nSeeding selesai.")
