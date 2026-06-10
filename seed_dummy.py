import os
import random
from datetime import date, timedelta
import pymssql
from dotenv import load_dotenv

load_dotenv("config.env")

BANK_CODES = [
    "BBBAIDJA", "PDJGIDJ1", "CENAIDJA", "BNINIDJA",
    "BRINIDJA", "MUABIDJA", "BNIIIDJA", "MNDOIDJA",
    "PERVIDJA", "SYNIIDJA",
]
PAYMENT_TYPES = [10.0, 20.0, 510.0, 520.0]
UNEXPECTED_CODES = ["U173", "U170", "U993", "U258", "U901", "U900", "U902", "U172"]
STATUS_CODES = ["U000"] * 8 + UNEXPECTED_CODES  # ~50% success, ~50% error mix

today = date.today()
rows = []

for days_back in range(1, 30):  # H-1 s.d H-29
    log_date = today - timedelta(days=days_back)
    for hour in [6.0, 9.0, 12.0, 15.0, 18.0, 21.0]:
        for _ in range(random.randint(8, 15)):
            rows.append((
                log_date.strftime("%Y-%m-%d"),
                hour,
                random.choice(BANK_CODES),
                random.choice(BANK_CODES),
                random.choice(PAYMENT_TYPES),
                random.choice(STATUS_CODES),
                random.randint(100, 1000),
                round(random.uniform(50_000_000, 2_000_000_000), 2),
            ))

conn = pymssql.connect(
    server=os.getenv("MSSQL_HOST"),
    port=os.getenv("MSSQL_PORT"),
    database="obda",
    user=os.getenv("MSSQL_USER"),
    password=os.getenv("MSSQL_PASSWORD"),
)
cur = conn.cursor()
cur.executemany(
    "INSERT INTO dbo.T_TRN_DET_DAILY "
    "(LOG_DATE, LOG_TIME, BANK_OFI, BANK_RFI, PAYMENT_TYPE, STATUS_REASON_CODE, TOTAL, AMOUNT) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
    rows,
)
conn.commit()
print(f"Inserted {len(rows)} dummy rows for H-1 to H-29")
cur.close()
conn.close()
