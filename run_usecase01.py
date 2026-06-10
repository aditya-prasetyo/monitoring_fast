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
    print(f"\n{'='*60}")
    print(f" {label}")
    print(f"{'='*60}")
    col_w = max(len(c) for c in cols) + 2
    header = "  ".join(f"{c:<{col_w}}" for c in cols)
    print(header)
    print("-" * len(header))
    for r in rows:
        print("  ".join(f"{str(v):<{col_w}}" for v in r))
    print(f"  >> {len(rows)} baris")

# ── 1. Stat: Total TRX 30 Hari ───────────────────────────────────────────
run("STAT — Total TRX 30 Hari", f"""
SELECT SUM(v) AS [Total TRX 30 Hari] FROM (
    SELECT SUM(TOTAL) AS v FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL SELECT SUM(TOTAL) FROM dbo.T_TRN_LOG_DAILY
) x""")

# ── 2. Stat: Total Unexpected Error ──────────────────────────────────────
run("STAT — Total Unexpected Error 30 Hari", f"""
SELECT SUM(v) AS [Total Unexpected Error] FROM (
    SELECT SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
           THEN TOTAL ELSE 0 END) AS v
    FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL
    SELECT SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
           THEN TOTAL ELSE 0 END)
    FROM dbo.T_TRN_LOG_DAILY
) x""")

# ── 3. Stat: % Error Rata-rata ────────────────────────────────────────────
run("STAT — % Error Rata-rata 30 Hari", f"""
SELECT CAST(AVG(pct) AS DECIMAL(5,2)) AS [% Error Rata-rata] FROM (
    SELECT CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
           THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS pct
    FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    GROUP BY LOG_DATE
    UNION ALL
    SELECT CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
           THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))
    FROM dbo.T_TRN_LOG_DAILY
) x""")

# ── 4. Stat: Total TRX Hari Ini ──────────────────────────────────────────
run("STAT — Total TRX Hari Ini (H+0)", """
SELECT SUM(TOTAL) AS [Total TRX Hari Ini] FROM dbo.T_TRN_LOG_DAILY""")

# ── 5. Stat: % Error Hari Ini ────────────────────────────────────────────
run("STAT — % Error Hari Ini (H+0)", f"""
SELECT CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
       THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))
       AS [% Error Hari Ini]
FROM dbo.T_TRN_LOG_DAILY""")

# ── 6. Main chart: TRX vs Error per hari ─────────────────────────────────
run("MAIN CHART — Volume TRX vs Unexpected Error per Hari", f"""
SELECT CONVERT(VARCHAR(10),LOG_DATE,23) AS TGL,
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END)
         *100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE
UNION ALL
SELECT CONVERT(VARCHAR(10),CAST(GETDATE() AS DATE),23),
    SUM(TOTAL),
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END),
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END)
         *100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))
FROM dbo.T_TRN_LOG_DAILY
ORDER BY TGL""")

# ── 7. Top 5 Kode Error ───────────────────────────────────────────────────
run("TABLE — Top 5 Kode Unexpected Error", f"""
SELECT TOP 5 TRIM(STATUS_REASON_CODE) AS [Kode Error], SUM(TOTAL) AS [Total]
FROM (
    SELECT STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL SELECT STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) x WHERE TRIM(STATUS_REASON_CODE) IN ({EC})
GROUP BY TRIM(STATUS_REASON_CODE) ORDER BY [Total] DESC""")

# ── 8. Breakdown Payment Type ─────────────────────────────────────────────
run("TABLE — Breakdown per Payment Type", f"""
SELECT
    CASE CAST(PAYMENT_TYPE AS INT)
        WHEN 10 THEN 'CT (10)' WHEN 110 THEN 'RTP (110)'
        WHEN 510 THEN 'AE (510)'
        ELSE CAST(CAST(PAYMENT_TYPE AS INT) AS VARCHAR) END AS [Payment Type],
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END)
         *100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
FROM (
    SELECT PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL SELECT PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) x GROUP BY CAST(PAYMENT_TYPE AS INT) ORDER BY [Total TRX] DESC""")

# ── 9. Top 10 BANK_OFI ────────────────────────────────────────────────────
run("TABLE — Top 10 BANK_OFI Unexpected Error Terbanyak", f"""
SELECT TOP 10 ISNULL(p.BANK_NAME,t.BANK_OFI) AS [Bank Name], t.BANK_OFI AS BIC,
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END)
         *100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
FROM (
    SELECT BANK_OFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL SELECT BANK_OFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) t LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_OFI=p.BANK_ID
WHERE t.BANK_OFI IS NOT NULL
GROUP BY t.BANK_OFI,p.BANK_NAME ORDER BY [Unexpected Error] DESC""")

# ── 10. Top 10 BANK_RFI ───────────────────────────────────────────────────
run("TABLE — Top 10 BANK_RFI Unexpected Error Terbanyak", f"""
SELECT TOP 10 ISNULL(p.BANK_NAME,t.BANK_RFI) AS [Bank Name], t.BANK_RFI AS BIC,
    SUM(TOTAL) AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END)
         *100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
FROM (
    SELECT BANK_RFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL SELECT BANK_RFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) t LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_RFI=p.BANK_ID
WHERE t.BANK_RFI IS NOT NULL
GROUP BY t.BANK_RFI,p.BANK_NAME ORDER BY [Unexpected Error] DESC""")

cur.close()
conn.close()
