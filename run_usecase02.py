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
cur = conn.cursor()

EC = ("'U173','U170','U993','U258','U901','U900',"
      "'U902','U172','U904','U908','U912','U314','U171'")

def run(label, sql):
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    print(f"\n{'='*65}")
    print(f" {label}")
    print(f"{'='*65}")
    col_w = max(len(c) for c in cols) + 2
    header = "  ".join(f"{c:<{col_w}}" for c in cols)
    print(header)
    print("-" * len(header))
    for r in rows:
        print("  ".join(f"{str(v):<{col_w}}" for v in r))
    print(f"  >> {len(rows)} baris")

# ── 1. Stat: Total TRX Hari Ini ─────────────────────────────────────────
run("STAT -- Total TRX Hari Ini",
    "SELECT SUM(TOTAL) AS [Total TRX Hari Ini] FROM dbo.T_TRN_LOG_DAILY")

# ── 2. Stat: Total Unexpected Error Hari Ini ─────────────────────────────
run("STAT -- Total Unexpected Error Hari Ini", f"""
SELECT SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
       THEN TOTAL ELSE 0 END) AS [Total Unexpected Error Hari Ini]
FROM dbo.T_TRN_LOG_DAILY""")

# ── 3. Stat: % Error Hari Ini ────────────────────────────────────────────
run("STAT -- % Error Hari Ini", f"""
SELECT CAST(
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) * 100.0 / NULLIF(SUM(TOTAL), 0)
AS DECIMAL(5,2)) AS [% Error Hari Ini]
FROM dbo.T_TRN_LOG_DAILY""")

# ── 4. Stat: Jam Tersibuk ────────────────────────────────────────────────
run("STAT -- Jam Tersibuk", f"""
SELECT TOP 1
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00' AS [Jam Tersibuk],
    SUM(TOTAL) AS [Total TRX]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY SUM(TOTAL) DESC""")

# ── 5. Stat: Jam Error Tertinggi ─────────────────────────────────────────
run("STAT -- Jam Error Tertinggi", f"""
SELECT TOP 1
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00' AS [Jam Error Tertinggi],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) * 100.0 / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2)) AS [% Error]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY [% Error] DESC""")

# ── 6. Main Chart: Volume per jam ────────────────────────────────────────
run("MAIN CHART -- Volume TRX vs Unexpected Error per Jam", f"""
SELECT
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00' AS WAKTU,
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) * 100.0 / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2)) AS [% Error]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY CAST(LOG_TIME AS INT)""")

# ── 7. Top 5 Kode Error ──────────────────────────────────────────────────
run("TABLE -- Top 5 Kode Unexpected Error Hari Ini", f"""
SELECT TOP 5
    TRIM(STATUS_REASON_CODE) AS [Kode Error],
    SUM(TOTAL)               AS [Total]
FROM dbo.T_TRN_LOG_DAILY
WHERE TRIM(STATUS_REASON_CODE) IN ({EC})
GROUP BY TRIM(STATUS_REASON_CODE)
ORDER BY [Total] DESC""")

# ── 8. Breakdown Payment Type ────────────────────────────────────────────
run("TABLE -- Breakdown per Payment Type Hari Ini", f"""
SELECT
    CASE CAST(PAYMENT_TYPE AS INT)
        WHEN 10  THEN 'CT (10)'
        WHEN 110 THEN 'RTP (110)'
        WHEN 510 THEN 'AE (510)'
        ELSE CAST(CAST(PAYMENT_TYPE AS INT) AS VARCHAR)
    END AS [Payment Type],
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) * 100.0 / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2)) AS [% Error]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(PAYMENT_TYPE AS INT)
ORDER BY [Total TRX] DESC""")

# ── 9. Top 10 BANK_OFI ───────────────────────────────────────────────────
run("TABLE -- Top 10 BANK_OFI Unexpected Error Terbanyak Hari Ini", f"""
SELECT TOP 10
    ISNULL(p.BANK_NAME, t.BANK_OFI) AS [Bank Name],
    t.BANK_OFI AS BIC,
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) * 100.0 / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2)) AS [% Error]
FROM dbo.T_TRN_LOG_DAILY t
LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_OFI = p.BANK_ID
WHERE t.BANK_OFI IS NOT NULL
GROUP BY t.BANK_OFI, p.BANK_NAME
ORDER BY [Unexpected Error] DESC""")

# ── 10. Top 10 BANK_RFI ──────────────────────────────────────────────────
run("TABLE -- Top 10 BANK_RFI Unexpected Error Terbanyak Hari Ini", f"""
SELECT TOP 10
    ISNULL(p.BANK_NAME, t.BANK_RFI) AS [Bank Name],
    t.BANK_RFI AS BIC,
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) * 100.0 / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2)) AS [% Error]
FROM dbo.T_TRN_LOG_DAILY t
LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_RFI = p.BANK_ID
WHERE t.BANK_RFI IS NOT NULL
GROUP BY t.BANK_RFI, p.BANK_NAME
ORDER BY [Unexpected Error] DESC""")

cur.close()
conn.close()
