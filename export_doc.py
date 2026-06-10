from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = Workbook()
ws = wb.active
ws.title = "SQL Documentation"

# ── Styles ──────────────────────────────────────────────────────────────
header_fill  = PatternFill("solid", fgColor="1F4E79")
header_font  = Font(bold=True, color="FFFFFF", size=11)
section_fill = PatternFill("solid", fgColor="D6E4F0")
section_font = Font(bold=True, color="1F4E79", size=10)
wrap   = Alignment(wrap_text=True, vertical="top")
center = Alignment(wrap_text=True, vertical="center", horizontal="center")
thin   = Side(style="thin", color="AAAAAA")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

HEADERS = [
    "Dashboard",
    "Metrik",
    "Deskripsi",
    "Source Tabel",
    "Columns",
    "Group By",
    "Full Syntax",
    "Notes",
]

EC = ("'U173','U170','U993','U258','U901','U900',"
      "'U902','U172','U904','U908','U912','U314','U171'")

# ── Full SQL strings ─────────────────────────────────────────────────────
SQL_30H = """\
-- Bagian 1: H-29 s.d H-1 (data historis)
SELECT
    LOG_DATE                                        AS TGL,
    SUM(TOTAL)                                      AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                        AS UNEXPECTED_ERR,
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)*100.0
    / NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))         AS PCT_UNEXPECTED_ERR
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE
UNION ALL
-- Bagian 2: H+0 (hari ini, data live)
SELECT
    CAST(GETDATE() AS DATE),
    SUM(TOTAL),
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END),
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)*100.0
    / NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))
FROM dbo.T_TRN_LOG_DAILY
ORDER BY TGL"""

SQL_HARIAN = """\
SELECT
    RIGHT('0'+CAST(CAST(LOG_TIME AS INT) AS VARCHAR),2)+':00' AS WAKTU,
    SUM(TOTAL)                                                  AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                                    AS UNEXPECTED_ERR
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY CAST(LOG_TIME AS INT)"""

SQL_STAT_TOTAL_30D = f"""\
SELECT SUM(v) AS [Total TRX 30 Hari] FROM (
    SELECT SUM(TOTAL) AS v FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL
    SELECT SUM(TOTAL) FROM dbo.T_TRN_LOG_DAILY
) x"""

SQL_STAT_ERR_30D = f"""\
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
) x"""

SQL_STAT_PCT_30D = f"""\
SELECT CAST(AVG(pct) AS DECIMAL(5,2)) AS [% Error Rata-rata] FROM (
    SELECT CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
            THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2)) AS pct
    FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    GROUP BY LOG_DATE
    UNION ALL
    SELECT CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
            THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))
    FROM dbo.T_TRN_LOG_DAILY
) x"""

SQL_STAT_TODAY = """\
SELECT SUM(TOTAL) AS [Total TRX Hari Ini]
FROM dbo.T_TRN_LOG_DAILY"""

SQL_STAT_PCT_TODAY = f"""\
SELECT CAST(
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
AS DECIMAL(5,2)) AS [% Error Hari Ini]
FROM dbo.T_TRN_LOG_DAILY"""

SQL_MAIN_CHART = f"""\
SELECT CONVERT(VARCHAR(10),LOG_DATE,23) AS TGL,
    SUM(TOTAL)                          AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)          AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))                    AS [% Error]
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE
UNION ALL
SELECT CONVERT(VARCHAR(10),CAST(GETDATE() AS DATE),23),
    SUM(TOTAL),
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END),
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))
FROM dbo.T_TRN_LOG_DAILY
ORDER BY TGL"""

SQL_TOP5_ERR = f"""\
SELECT TOP 5
    TRIM(STATUS_REASON_CODE) AS [Kode Error],
    SUM(TOTAL)               AS [Total]
FROM (
    SELECT STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL
    SELECT STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) x
WHERE TRIM(STATUS_REASON_CODE) IN ({EC})
GROUP BY TRIM(STATUS_REASON_CODE)
ORDER BY [Total] DESC"""

SQL_PAYMENT = f"""\
SELECT
    CASE CAST(PAYMENT_TYPE AS INT)
        WHEN 10  THEN 'CT (10)'
        WHEN 110 THEN 'RTP (110)'
        WHEN 510 THEN 'AE (510)'
        ELSE CAST(CAST(PAYMENT_TYPE AS INT) AS VARCHAR)
    END                      AS [Payment Type],
    SUM(TOTAL)               AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END) AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))         AS [% Error]
FROM (
    SELECT PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL
    SELECT PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) x
GROUP BY CAST(PAYMENT_TYPE AS INT)
ORDER BY [Total TRX] DESC"""

SQL_TOP10_OFI = f"""\
SELECT TOP 10
    ISNULL(p.BANK_NAME,t.BANK_OFI)  AS [Bank Name],
    t.BANK_OFI                       AS BIC,
    SUM(TOTAL)                       AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)       AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))                 AS [% Error]
FROM (
    SELECT BANK_OFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL
    SELECT BANK_OFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) t
LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_OFI = p.BANK_ID
WHERE t.BANK_OFI IS NOT NULL
GROUP BY t.BANK_OFI, p.BANK_NAME
ORDER BY [Unexpected Error] DESC"""

SQL_TOP10_RFI = f"""\
SELECT TOP 10
    ISNULL(p.BANK_NAME,t.BANK_RFI)  AS [Bank Name],
    t.BANK_RFI                       AS BIC,
    SUM(TOTAL)                       AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)       AS [Unexpected Error],
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))                 AS [% Error]
FROM (
    SELECT BANK_RFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    UNION ALL
    SELECT BANK_RFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
) t
LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_RFI = p.BANK_ID
WHERE t.BANK_RFI IS NOT NULL
GROUP BY t.BANK_RFI, p.BANK_NAME
ORDER BY [Unexpected Error] DESC"""

SQL_TREND = f"""\
SELECT
    CAST(LOG_DATE AS DATETIME)   AS time,
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))             AS [% Error]
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE
UNION ALL
SELECT
    CAST(CAST(GETDATE() AS DATE) AS DATETIME),
    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})
        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)
    AS DECIMAL(5,2))
FROM dbo.T_TRN_LOG_DAILY
ORDER BY time"""

# ── Rows ─────────────────────────────────────────────────────────────────
DB_30H    = "01 - Transaksi vs Unexpected Error (30 Hari)"
DB_HARIAN = "02 - Transaksi vs Unexpected Error (Harian)"
DB_03     = "03 - Peserta yang Unexpected Error Melebihi Threshold"
DB_04     = "04 - Kenaikan Nominal Transaksi"
DB_05     = "05 - Kenaikan Transaksi Reject U258"
SRC_30H  = ("1. dbo.T_TRN_DET_DAILY\n   -> Data historis (H-29 s.d H-1)\n\n"
            "2. dbo.T_TRN_LOG_DAILY\n   -> Data live hari ini (H+0)")
SRC_TODAY = "dbo.T_TRN_LOG_DAILY\n   -> Data live hari berjalan (H+0)"

ROWS = [
    # ── DASHBOARD 01 — Stat Panels ─────────────────────────────────────
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Stat — Total TRX 30 Hari",
        "Deskripsi"   : "Menampilkan total volume seluruh transaksi dalam 30 hari terakhir (H-29 s.d H+0).",
        "Source Tabel": SRC_30H,
        "Columns"     : "Total TRX 30 Hari : SUM(TOTAL) dari kedua tabel via UNION ALL",
        "Group By"    : "Tidak ada — agregasi global seluruh periode",
        "Full Syntax" : SQL_STAT_TOTAL_30D,
        "Notes"       : "UNION ALL menggabungkan historis + hari ini menjadi satu nilai total.",
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Stat — Total Unexpected Error 30 Hari",
        "Deskripsi"   : "Menampilkan total transaksi yang mengalami unexpected error dalam 30 hari terakhir.",
        "Source Tabel": SRC_30H,
        "Columns"     : "Total Unexpected Error : SUM(TOTAL) hanya untuk kode error U173, U170, U993, U258, U901, U900, U902, U172, U904, U908, U912, U314, U171",
        "Group By"    : "Tidak ada — agregasi global seluruh periode",
        "Full Syntax" : SQL_STAT_ERR_30D,
        "Notes"       : "TRIM(STATUS_REASON_CODE) dipakai untuk bersihkan spasi sebelum pencocokan kode.",
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Stat — % Error Rata-rata 30 Hari",
        "Deskripsi"   : "Menampilkan rata-rata persentase unexpected error per hari selama 30 hari terakhir.",
        "Source Tabel": SRC_30H,
        "Columns"     : "% Error Rata-rata : AVG(PCT_ERR_per_hari)\nDimana PCT_ERR = SUM(err)*100 / NULLIF(SUM(TOTAL),0) per hari",
        "Group By"    : "GROUP BY LOG_DATE (sub-query) untuk hitung % per hari, lalu AVG di luar",
        "Full Syntax" : SQL_STAT_PCT_30D,
        "Notes"       : "NULLIF(SUM(TOTAL),0) mencegah division by zero jika tidak ada transaksi di hari tertentu.",
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Stat — Total TRX Hari Ini",
        "Deskripsi"   : "Menampilkan total volume transaksi hari berjalan (H+0) secara real-time.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "Total TRX Hari Ini : SUM(TOTAL)",
        "Group By"    : "Tidak ada — agregasi seluruh isi tabel (semua data hari ini)",
        "Full Syntax" : SQL_STAT_TODAY,
        "Notes"       : "T_TRN_LOG_DAILY hanya berisi data hari berjalan, di-reset setiap awal hari.",
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Stat — % Error Hari Ini",
        "Deskripsi"   : "Menampilkan persentase unexpected error hari ini dibandingkan total transaksi hari ini.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "% Error Hari Ini : SUM(err)*100 / NULLIF(SUM(TOTAL),0)",
        "Group By"    : "Tidak ada — agregasi seluruh isi tabel",
        "Full Syntax" : SQL_STAT_PCT_TODAY,
        "Notes"       : "Nilai ini berubah sepanjang hari seiring transaksi masuk secara real-time.",
    },
    # ── DASHBOARD 01 — Main Bar Chart ──────────────────────────────────
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Bar Chart — Volume TRX vs Unexpected Error per Hari",
        "Deskripsi"   : (
            "Menampilkan perbandingan volume transaksi harian dengan unexpected error (H-29 s.d H+0).\n\n"
            "Visualisasi: Bar Chart\n"
            "  - Bar Biru  : Total TRX\n"
            "  - Bar Merah : Unexpected Error\n"
            "  - Y Axis    : Volume Transaksi\n"
            "  - X Axis    : Tanggal"
        ),
        "Source Tabel": SRC_30H,
        "Columns"     : (
            "TGL            : Tanggal (CONVERT VARCHAR)\n"
            "Total TRX      : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN kode error THEN TOTAL ELSE 0 END)\n"
            "% Error        : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY LOG_DATE — agregasi per hari dari T_TRN_DET_DAILY\nT_TRN_LOG_DAILY tidak perlu GROUP BY (satu baris per hari)",
        "Full Syntax" : SQL_MAIN_CHART,
        "Notes"       : (
            "UNION ALL menggabungkan historis (H-29 s.d H-1) dan hari ini (H+0).\n"
            "ORDER BY TGL berlaku untuk seluruh hasil UNION ALL."
        ),
    },
    # ── DASHBOARD 01 — Supporting Tables ───────────────────────────────
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Table — Top 5 Kode Unexpected Error",
        "Deskripsi"   : "Menampilkan 5 kode unexpected error dengan volume terbanyak dalam 30 hari terakhir.",
        "Source Tabel": SRC_30H,
        "Columns"     : "Kode Error : TRIM(STATUS_REASON_CODE)\nTotal      : SUM(TOTAL)",
        "Group By"    : "GROUP BY TRIM(STATUS_REASON_CODE)\nFilter WHERE hanya kode unexpected error",
        "Full Syntax" : SQL_TOP5_ERR,
        "Notes"       : "TOP 5 diambil setelah GROUP BY dan diurutkan DESC. TRIM dipakai agar grouping tidak terpecah karena spasi.",
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Table — Breakdown per Payment Type",
        "Deskripsi"   : "Menampilkan distribusi transaksi dan error per jenis pembayaran (CT, AE, RTP, dll).",
        "Source Tabel": SRC_30H,
        "Columns"     : (
            "Payment Type    : CASE CAST(PAYMENT_TYPE AS INT) — label ramah\n"
            "Total TRX       : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN ... THEN TOTAL ELSE 0 END)\n"
            "% Error         : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY CAST(PAYMENT_TYPE AS INT) — cast float ke INT agar grouping benar",
        "Full Syntax" : SQL_PAYMENT,
        "Notes"       : (
            "PAYMENT_TYPE disimpan sebagai FLOAT (10.0, 510.0).\n"
            "Di-cast ke INT sebelum GROUP BY dan CASE agar tidak ada duplikasi akibat desimal."
        ),
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Table — Top 10 BANK_OFI Unexpected Error Terbanyak",
        "Deskripsi"   : "Menampilkan 10 bank pengirim (OFI) dengan volume unexpected error terbanyak dalam 30 hari.",
        "Source Tabel": SRC_30H + "\n\n3. dbo.T_PESERTA_DETAIL\n   -> Master data nama bank (LEFT JOIN)",
        "Columns"     : (
            "Bank Name       : ISNULL(p.BANK_NAME, t.BANK_OFI) — fallback ke BIC jika nama tidak ada\n"
            "BIC             : BANK_OFI\n"
            "Total TRX       : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN ... THEN TOTAL ELSE 0 END)\n"
            "% Error         : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY t.BANK_OFI, p.BANK_NAME\nLEFT JOIN T_PESERTA_DETAIL untuk nama bank",
        "Full Syntax" : SQL_TOP10_OFI,
        "Notes"       : (
            "LEFT JOIN agar bank yang tidak ada di T_PESERTA_DETAIL tetap muncul.\n"
            "ISNULL fallback ke kode BIC jika BANK_NAME NULL."
        ),
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Table — Top 10 BANK_RFI Unexpected Error Terbanyak",
        "Deskripsi"   : "Menampilkan 10 bank penerima (RFI) dengan volume unexpected error terbanyak dalam 30 hari.",
        "Source Tabel": SRC_30H + "\n\n3. dbo.T_PESERTA_DETAIL\n   -> Master data nama bank (LEFT JOIN)",
        "Columns"     : (
            "Bank Name       : ISNULL(p.BANK_NAME, t.BANK_RFI)\n"
            "BIC             : BANK_RFI\n"
            "Total TRX       : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN ... THEN TOTAL ELSE 0 END)\n"
            "% Error         : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY t.BANK_RFI, p.BANK_NAME",
        "Full Syntax" : SQL_TOP10_RFI,
        "Notes"       : "Sama dengan OFI tetapi melihat dari sisi bank penerima transaksi.",
    },
    {
        "Dashboard"   : DB_30H,
        "Metrik"      : "Time Series — Trend % Error Rate (30 Hari)",
        "Deskripsi"   : "Menampilkan tren persentase unexpected error per hari selama 30 hari untuk melihat pola naik/turun.",
        "Source Tabel": SRC_30H,
        "Columns"     : (
            "time    : CAST(LOG_DATE AS DATETIME) — wajib DATETIME agar dikenali Grafana timeseries\n"
            "% Error : SUM(err)*100/NULLIF(SUM(TOTAL),0) per hari"
        ),
        "Group By"    : "GROUP BY LOG_DATE",
        "Full Syntax" : SQL_TREND,
        "Notes"       : (
            "Kolom wajib diberi nama 'time' (lowercase) bertipe DATETIME agar Grafana\n"
            "timeseries panel mengenalinya sebagai sumbu waktu.\n"
            "UNION ALL menambahkan titik H+0 dari T_TRN_LOG_DAILY."
        ),
    },
    # ── DASHBOARD 02 — Harian: Stat Panels ────────────────────────────
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Stat — Total TRX Hari Ini",
        "Deskripsi"   : "Menampilkan total volume seluruh transaksi pada hari berjalan secara real-time.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "Total TRX Hari Ini : SUM(TOTAL)",
        "Group By"    : "Tidak ada — agregasi seluruh isi tabel",
        "Full Syntax" : "SELECT SUM(TOTAL) AS [Total TRX Hari Ini]\nFROM dbo.T_TRN_LOG_DAILY",
        "Notes"       : "T_TRN_LOG_DAILY hanya berisi data hari berjalan, di-reset setiap awal hari.",
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Stat — Total Unexpected Error Hari Ini",
        "Deskripsi"   : "Menampilkan total transaksi yang mengalami unexpected error pada hari berjalan.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : f"Total Unexpected Error Hari Ini : SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC}) THEN TOTAL ELSE 0 END)",
        "Group By"    : "Tidak ada — agregasi seluruh isi tabel",
        "Full Syntax" : f"SELECT SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})\n       THEN TOTAL ELSE 0 END) AS [Total Unexpected Error Hari Ini]\nFROM dbo.T_TRN_LOG_DAILY",
        "Notes"       : "Nilai berubah real-time. TRIM dipakai untuk membersihkan spasi pada kode status.",
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Stat — % Error Hari Ini",
        "Deskripsi"   : "Menampilkan persentase unexpected error dari total transaksi hari ini.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "% Error Hari Ini : SUM(err)*100/NULLIF(SUM(TOTAL),0)",
        "Group By"    : "Tidak ada — agregasi seluruh isi tabel",
        "Full Syntax" : f"SELECT CAST(\n    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})\n        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)\nAS DECIMAL(5,2)) AS [% Error Hari Ini]\nFROM dbo.T_TRN_LOG_DAILY",
        "Notes"       : "NULLIF mencegah division by zero. Nilai berubah sepanjang hari.",
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Stat — Jam Tersibuk",
        "Deskripsi"   : "Menampilkan jam (HH:00) dengan volume transaksi tertinggi pada hari berjalan.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "Jam Tersibuk : RIGHT('0'+CAST(CAST(LOG_TIME AS INT) AS VARCHAR),2)+':00'\nTotal TRX    : SUM(TOTAL)",
        "Group By"    : "GROUP BY CAST(LOG_TIME AS INT), diurutkan DESC, ambil TOP 1",
        "Full Syntax" : "SELECT TOP 1\n    RIGHT('0'+CAST(CAST(LOG_TIME AS INT) AS VARCHAR),2)+':00' AS [Jam Tersibuk],\n    SUM(TOTAL) AS [Total TRX]\nFROM dbo.T_TRN_LOG_DAILY\nGROUP BY CAST(LOG_TIME AS INT)\nORDER BY SUM(TOTAL) DESC",
        "Notes"       : "TOP 1 + ORDER BY DESC mengambil jam dengan volume tertinggi. Berguna untuk deteksi peak hour.",
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Stat — Jam Error Tertinggi",
        "Deskripsi"   : "Menampilkan jam (HH:00) dengan persentase unexpected error tertinggi pada hari berjalan.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "Jam Error Tertinggi : RIGHT('0'+CAST(CAST(LOG_TIME AS INT) AS VARCHAR),2)+':00'\n% Error             : SUM(err)*100/NULLIF(SUM(TOTAL),0)",
        "Group By"    : "GROUP BY CAST(LOG_TIME AS INT), diurutkan DESC by % Error, ambil TOP 1",
        "Full Syntax" : f"SELECT TOP 1\n    RIGHT('0'+CAST(CAST(LOG_TIME AS INT) AS VARCHAR),2)+':00' AS [Jam Error Tertinggi],\n    CAST(SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN ({EC})\n        THEN TOTAL ELSE 0 END)*100.0/NULLIF(SUM(TOTAL),0)\n    AS DECIMAL(5,2)) AS [% Error]\nFROM dbo.T_TRN_LOG_DAILY\nGROUP BY CAST(LOG_TIME AS INT)\nORDER BY [% Error] DESC",
        "Notes"       : "Berguna untuk mendeteksi jam bermasalah. Berbeda dari Jam Tersibuk — jam paling ramai belum tentu punya % error tertinggi.",
    },
    # ── DASHBOARD 02 — Harian: Main Chart ─────────────────────────────
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Bar Chart — Volume TRX vs Unexpected Error per Jam",
        "Deskripsi"   : (
            "Menampilkan perbandingan volume transaksi dan unexpected error per jam pada hari berjalan.\n\n"
            "Visualisasi: Bar Chart\n"
            "  - Bar Biru  : Total TRX\n"
            "  - Bar Merah : Unexpected Error\n"
            "  - Y Axis    : Volume Transaksi\n"
            "  - X Axis    : Waktu (HH:00)"
        ),
        "Source Tabel": SRC_TODAY,
        "Columns"     : (
            "WAKTU          : RIGHT('0'+CAST(CAST(LOG_TIME AS INT) AS VARCHAR),2)+':00'\n"
            "TOTAL_TRX      : SUM(TOTAL)\n"
            "UNEXPECTED_ERR : SUM(CASE WHEN kode error THEN TOTAL ELSE 0 END)"
        ),
        "Group By"    : (
            "GROUP BY CAST(LOG_TIME AS INT)\n"
            "LOG_TIME float (6.0) di-cast ke INT (6) sebelum GROUP BY.\n"
            "Alias WAKTU tidak bisa dipakai di GROUP BY."
        ),
        "Full Syntax" : SQL_HARIAN,
        "Notes"       : (
            "1. T_TRN_LOG_DAILY tidak punya LOG_DATE — hanya untuk data hari ini.\n"
            "2. LOG_TIME float di-cast ke INT agar zero-padding bisa diterapkan.\n"
            "3. RIGHT('0'+...,2): jam 6 -> '06', jam 12 -> '12'."
        ),
    },
    # ── DASHBOARD 02 — Harian: Supporting Tables ───────────────────────
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Table — Top 5 Kode Unexpected Error Hari Ini",
        "Deskripsi"   : "Menampilkan 5 kode unexpected error dengan volume terbanyak pada hari berjalan.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : "Kode Error : TRIM(STATUS_REASON_CODE)\nTotal      : SUM(TOTAL)",
        "Group By"    : "GROUP BY TRIM(STATUS_REASON_CODE)\nFilter WHERE hanya kode unexpected error\nTOP 5 ORDER BY Total DESC",
        "Full Syntax" : open("sql/02d_top5_kode_error_hari_ini.sql").read(),
        "Notes"       : "Langsung query T_TRN_LOG_DAILY tanpa UNION ALL — cukup data hari ini saja.",
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Table — Breakdown per Payment Type Hari Ini",
        "Deskripsi"   : "Menampilkan distribusi transaksi dan error per jenis pembayaran pada hari berjalan.",
        "Source Tabel": SRC_TODAY,
        "Columns"     : (
            "Payment Type    : CASE CAST(PAYMENT_TYPE AS INT)\n"
            "Total TRX       : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN ... THEN TOTAL ELSE 0 END)\n"
            "% Error         : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY CAST(PAYMENT_TYPE AS INT)",
        "Full Syntax" : open("sql/02e_breakdown_payment_type_hari_ini.sql").read(),
        "Notes"       : (
            "Tidak pakai subquery UNION ALL karena hanya butuh data hari ini.\n"
            "PAYMENT_TYPE tetap di-cast ke INT untuk konsistensi grouping."
        ),
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Table — Top 10 BANK_OFI Unexpected Error Terbanyak Hari Ini",
        "Deskripsi"   : "Menampilkan 10 bank pengirim (OFI) dengan volume unexpected error terbanyak hari ini.",
        "Source Tabel": SRC_TODAY + "\n\ndbo.T_PESERTA_DETAIL\n   -> Master data nama bank (LEFT JOIN)",
        "Columns"     : (
            "Bank Name       : ISNULL(p.BANK_NAME, t.BANK_OFI)\n"
            "BIC             : BANK_OFI\n"
            "Total TRX       : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN ... THEN TOTAL ELSE 0 END)\n"
            "% Error         : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY t.BANK_OFI, p.BANK_NAME\nWHERE t.BANK_OFI IS NOT NULL",
        "Full Syntax" : open("sql/02f_top10_bank_ofi_hari_ini.sql").read(),
        "Notes"       : (
            "Langsung JOIN T_TRN_LOG_DAILY dengan T_PESERTA_DETAIL tanpa subquery.\n"
            "Baris dengan BANK_OFI literal string 'NULL' dapat muncul jika ada\n"
            "data dengan nilai tersebut — ini indikasi data quality issue di sumber."
        ),
    },
    {
        "Dashboard"   : DB_HARIAN,
        "Metrik"      : "Table — Top 10 BANK_RFI Unexpected Error Terbanyak Hari Ini",
        "Deskripsi"   : "Menampilkan 10 bank penerima (RFI) dengan volume unexpected error terbanyak hari ini.",
        "Source Tabel": SRC_TODAY + "\n\ndbo.T_PESERTA_DETAIL\n   -> Master data nama bank (LEFT JOIN)",
        "Columns"     : (
            "Bank Name       : ISNULL(p.BANK_NAME, t.BANK_RFI)\n"
            "BIC             : BANK_RFI\n"
            "Total TRX       : SUM(TOTAL)\n"
            "Unexpected Error: SUM(CASE WHEN ... THEN TOTAL ELSE 0 END)\n"
            "% Error         : SUM(err)*100/NULLIF(SUM(TOTAL),0)"
        ),
        "Group By"    : "GROUP BY t.BANK_RFI, p.BANK_NAME\nWHERE t.BANK_RFI IS NOT NULL",
        "Full Syntax" : open("sql/02g_top10_bank_rfi_hari_ini.sql").read(),
        "Notes"       : "Sama dengan OFI tetapi melihat dari sisi bank penerima transaksi hari ini.",
    },
    # ── DASHBOARD 04 — Kenaikan Nominal Transaksi ──────────────────────
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Stat — Jumlah BIC Melebihi Threshold",
        "Deskripsi"   : "Menampilkan jumlah BIC (BANK_OFI) yang nominal transaksinya naik melebihi threshold dibanding rata-rata 30 hari pada jam yang sama.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY (historis 30 hari)\ndbo.T_TRN_LOG_DAILY  (jam berjalan)",
        "Columns"     : "Jumlah BIC Melebihi Threshold : COUNT(*)",
        "Group By"    : "Dari CTE: HISTORICAL_DAILY -> HISTORICAL_AVG -> CURRENT_PERIOD\nFILTER: PCT_KENAIKAN > @THRESHOLD_PCT",
        "Full Syntax" : open("sql/04a_stat_jumlah_bic_threshold.sql").read(),
        "Notes"       : (
            "3 CTE berjenjang:\n"
            "1. HISTORICAL_DAILY : nominal per hari/jam/BIC dari 30 hari lalu\n"
            "2. HISTORICAL_AVG   : rata-rata per jam/BIC\n"
            "3. CURRENT_PERIOD   : nominal jam berjalan dari T_TRN_LOG_DAILY\n"
            "@CURRENT_HOUR otomatis ambil jam terakhir yang ada di data live."
        ),
    },
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Stat — BIC Kenaikan Nominal Tertinggi",
        "Deskripsi"   : "Menampilkan nama bank dan persentase kenaikan nominal tertinggi pada jam berjalan.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY, dbo.T_TRN_LOG_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : "BIC Kenaikan Tertinggi : ISNULL(BANK_NAME, BIC)\n% Kenaikan            : (CUR - AVG)*100/AVG",
        "Group By"    : "TOP 1 ORDER BY PCT_KENAIKAN DESC",
        "Full Syntax" : open("sql/04b_stat_bic_kenaikan_tertinggi.sql").read(),
        "Notes"       : "LEFT JOIN T_PESERTA_DETAIL untuk nama bank. Berguna sebagai indikator utama di header dashboard.",
    },
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Stat — Total Selisih Nominal",
        "Deskripsi"   : "Menampilkan total selisih nominal (CUR_AMOUNT - AVG_30D) dari semua BIC yang melebihi threshold.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY, dbo.T_TRN_LOG_DAILY",
        "Columns"     : "Total Selisih Nominal : SUM(CUR_AMOUNT - AVG_AMOUNT_30D)",
        "Group By"    : "Agregasi global dari semua BIC bermasalah",
        "Full Syntax" : open("sql/04c_stat_total_selisih_nominal.sql").read(),
        "Notes"       : "Menunjukkan besarnya total anomali nominal dibandingkan baseline historis dalam rupiah.",
    },
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Stat — Threshold & Jam Monitoring",
        "Deskripsi"   : "Menampilkan parameter aktif: threshold % kenaikan dan jam yang sedang dimonitor.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY (untuk MAX LOG_TIME)",
        "Columns"     : "Threshold % Kenaikan : 1.0 (hardcoded)\nJam Monitoring       : MAX(CAST(LOG_TIME AS INT)) diformat HH:00",
        "Group By"    : "Tidak ada",
        "Full Syntax" : open("sql/04d_stat_threshold_jam_monitoring.sql").read(),
        "Notes"       : "@CURRENT_HOUR = MAX(LOG_TIME) bersifat dinamis — otomatis maju seiring waktu tanpa perlu diubah manual.",
    },
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Stat — Rata-rata Nominal & Jumlah BIC Aktif Jam Ini",
        "Deskripsi"   : "Menampilkan rata-rata nominal transaksi dan jumlah BIC yang aktif pada jam berjalan sebagai baseline perbandingan.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY",
        "Columns"     : "Rata-rata Nominal Jam Ini : AVG(CUR_AMOUNT) per BIC\nJumlah BIC Aktif          : COUNT(*) BIC yang punya transaksi",
        "Group By"    : "Subquery GROUP BY BANK_OFI, lalu AVG dan COUNT di luar",
        "Full Syntax" : open("sql/04e_stat_rata_nominal_jam_ini.sql").read(),
        "Notes"       : "Digunakan sebagai konteks — untuk mengetahui apakah kenaikan BIC tertentu signifikan dibanding rata-rata keseluruhan.",
    },
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Table — BIC Kenaikan Nominal (Enhanced + Nama Bank)",
        "Deskripsi"   : "Menampilkan daftar BIC yang kenaikan nominalnya melebihi threshold, dilengkapi nama bank, nominal rata-rata historis, nominal saat ini, dan % kenaikan.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY, dbo.T_TRN_LOG_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : (
            "NO                 : ROW_NUMBER() ORDER BY PCT_KENAIKAN DESC\n"
            "BIC                : BANK_OFI\n"
            "BANK_NAME          : ISNULL(p.BANK_NAME, BIC)\n"
            "TIME_PERIOD        : @START_TIME + ' - ' + @END_TIME (format HH:MM)\n"
            "AVERAGE_NOMINAL_30D: AVG(DAY_AMOUNT) historis H-30 s.d H-1\n"
            "CURRENT_NOMINAL    : SUM(AMOUNT) periode jam ini\n"
            "PCT_KENAIKAN       : (CUR - AVG)*100/AVG"
        ),
        "Group By"    : "Tidak ada GROUP BY di query utama — hasil join 3 CTE",
        "Full Syntax" : open("sql/04f_main_table_enhanced.sql").read(),
        "Notes"       : (
            "Enhancement dari query original:\n"
            "+ BANK_NAME via LEFT JOIN T_PESERTA_DETAIL\n"
            "Kolom dihapus dari output (tidak digunakan di dashboard):\n"
            "- SELISIH_NOMINAL\n"
            "- HARI_DATA_HISTORIS"
        ),
    },
    {
        "Dashboard"   : DB_04,
        "Metrik"      : "Table — Trend Historis 30 Hari TOP 5 BIC Bermasalah",
        "Deskripsi"   : "Menampilkan nominal harian per BIC pada jam yang sama selama 30 hari terakhir untuk 5 BIC dengan kenaikan tertinggi.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : "TGL              : Tanggal historis\nBIC              : Kode BIC\nBANK_NAME        : Nama bank\nNOMINAL_HISTORIS : SUM(AMOUNT) per hari pada jam yang sama",
        "Group By"    : "HISTORICAL_DAILY sudah GROUP BY LOG_DATE, JAM, BIC\nTOP5_BIC: TOP 5 dari flagged BIC ORDER BY PCT_KENAIKAN DESC\nFilter: hanya baris dengan JAM = @CURRENT_HOUR",
        "Full Syntax" : open("sql/04g_trend_historis_top5_bic.sql").read(),
        "Notes"       : (
            "Berguna untuk melihat apakah kenaikan hari ini adalah anomali\n"
            "atau tren yang memang naik secara bertahap.\n"
            "TOP5_BIC CTE menggunakan ORDER BY dengan ekspresi langsung\n"
            "karena alias PCT_KENAIKAN belum tersedia di level CTE."
        ),
    },
    # ── DASHBOARD 05 — Kenaikan Reject U258 ───────────────────────────
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Stat — Jumlah BIC Melebihi Threshold",
        "Deskripsi"   : "Menampilkan jumlah BIC (BANK_OFI) yang kenaikan reject U258-nya melebihi threshold dibanding rata-rata 30 hari pada jam yang sama.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY (historis 30 hari, filter U258)\ndbo.T_TRN_LOG_DAILY  (jam berjalan, filter U258)",
        "Columns"     : "Jumlah BIC Melebihi Threshold : COUNT(*)",
        "Group By"    : "Dari 3 CTE berjenjang, filter PCT_KENAIKAN > @THRESHOLD_PCT",
        "Full Syntax" : open("sql/05a_stat_jumlah_bic_threshold.sql").read(),
        "Notes"       : (
            "Perbedaan utama vs Use Case 04:\n"
            "- Metrik: COUNT(*) bukan SUM(AMOUNT) — volume reject bukan nominal\n"
            "- Filter: STATUS_REASON_CODE = 'U258' di semua CTE\n"
            "- Sumber: T_TRN_DET_DAILY + T_TRN_LOG_DAILY (per jam)\n"
            "  Note: Main table (05f) sudah direfactor ke X_T_TRANS_LOG_TEMP (15 menit)"
        ),
    },
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Stat — BIC Kenaikan Reject U258 Tertinggi",
        "Deskripsi"   : "Menampilkan nama bank dan persentase kenaikan reject U258 tertinggi pada jam monitoring.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY, dbo.T_TRN_LOG_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : "BIC Kenaikan Tertinggi : ISNULL(BANK_NAME, BIC)\n% Kenaikan            : (CUR_REJECT - AVG_REJECT)*100/AVG_REJECT",
        "Group By"    : "TOP 1 ORDER BY PCT_KENAIKAN DESC",
        "Full Syntax" : open("sql/05b_stat_bic_kenaikan_tertinggi.sql").read(),
        "Notes"       : "Sama dengan Use Case 04 tetapi menggunakan TOTAL (volume) dan filter U258.",
    },
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Stat — Total Selisih Reject U258",
        "Deskripsi"   : "Menampilkan total selisih volume reject U258 (CUR_REJECT - AVG_REJECT) dari semua BIC yang melebihi threshold.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY, dbo.T_TRN_LOG_DAILY",
        "Columns"     : "Total Selisih Reject U258 : SUM(CUR_REJECT - AVG_REJECT)",
        "Group By"    : "Agregasi global semua BIC bermasalah",
        "Full Syntax" : open("sql/05c_stat_total_selisih_reject.sql").read(),
        "Notes"       : "Menunjukkan total anomali volume reject U258 dibanding baseline historis.",
    },
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Stat — Threshold & Jam Monitoring",
        "Deskripsi"   : "Menampilkan parameter aktif: threshold % kenaikan dan jam monitoring spesifik U258.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY (filter U258 untuk MAX LOG_TIME)",
        "Columns"     : "Threshold % Kenaikan : 20.0\nJam Monitoring       : MAX jam yang ada data U258 di hari ini",
        "Group By"    : "Tidak ada",
        "Full Syntax" : open("sql/05d_stat_threshold_jam_monitoring.sql").read(),
        "Notes"       : (
            "@CURRENT_HOUR di-scope ke U258 saja agar tidak mengambil jam kosong.\n"
            "Ini perbedaan kritis vs Use Case 04 yang pakai max jam semua transaksi."
        ),
    },
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Stat — Rata-rata Reject U258 & Jumlah BIC Aktif",
        "Deskripsi"   : "Menampilkan rata-rata reject U258 dan jumlah BIC yang punya reject U258 pada jam monitoring.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY (filter U258)",
        "Columns"     : "Rata-rata Reject U258     : AVG(CUR_REJECT) per BIC\nJumlah BIC dengan Reject U258 : COUNT(*)",
        "Group By"    : "Subquery GROUP BY BANK_OFI, AVG dan COUNT di luar",
        "Full Syntax" : open("sql/05e_stat_rata_reject_jam_ini.sql").read(),
        "Notes"       : "Baseline untuk menilai apakah kenaikan BIC tertentu signifikan dibanding rata-rata.",
    },
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Table — BIC Kenaikan Reject U258 (Enhanced + Nama Bank)",
        "Deskripsi"   : (
            "Menampilkan TOP 10 BIC dengan kenaikan reject U258 melebihi threshold.\n"
            "Perbandingan 15 menit vs 15 menit — tidak ada konversi/approximasi.\n"
            "Granularitas: current 15 menit vs rata-rata historis slot 15 menit yang sama (30 hari)."
        ),
        "Source Tabel": (
            "dbo.X_T_TRANS_LOG_TEMP\n"
            "  -> HISTORICAL: H-30 s.d H-1, GROUP BY (tanggal, jam, slot 15 menit, OFI)\n"
            "  -> CURRENT   : hari ini, slot 15 menit aktif\n"
            "dbo.T_PESERTA_DETAIL (LEFT JOIN untuk nama bank)"
        ),
        "Columns"     : (
            "NO                   : ROW_NUMBER() ORDER BY PCT_KENAIKAN DESC\n"
            "BIC                  : OFI (dari X_T_TRANS_LOG_TEMP)\n"
            "BANK_NAME            : ISNULL(p.BANK_NAME, BIC)\n"
            "TIME_PERIOD          : @START_TIME + ' - ' + @END_TIME (format HH:MM)\n"
            "AVG_REJECT_HISTORIS  : AVG reject U258 per 15 menit historis (30 hari)\n"
            "CURRENT_REJECT       : COUNT(*) reject U258 dalam 15 menit ini\n"
            "PCT_KENAIKAN         : (CUR - AVG)*100/AVG"
        ),
        "Group By"    : (
            "HISTORICAL_DAILY : GROUP BY (tanggal, jam, menit_awal, OFI)\n"
            "HISTORICAL_AVG   : GROUP BY (jam, menit_awal, BIC) — AVG per slot 15 menit\n"
            "CURRENT_PERIOD   : GROUP BY OFI di window jam+menit yang sama\n"
            "JOIN key         : BIC = BIC AND JAM = @START_HOUR AND MENIT_AWAL = @START_15MIN"
        ),
        "Full Syntax" : open("sql/05f_main_table_enhanced.sql").read(),
        "Notes"       : (
            "Perubahan arsitektur dari versi sebelumnya:\n"
            "SEBELUM: T_TRN_DET_DAILY (per jam) /4 + T_TRN_LOG_DAILY → approximasi 15 menit\n"
            "SESUDAH: X_T_TRANS_LOG_TEMP untuk historical DAN current → exact 15 menit\n\n"
            "X_T_TRANS_LOG_TEMP menyimpan data per transaksi dengan LOG_TIMESTAMP\n"
            "(granularitas milidetik), di-GROUP BY 15 menit dengan:\n"
            "  (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 AS MENIT_AWAL\n\n"
            "Parameter baru:\n"
            "  @START_MIN  = CAST(RIGHT(@START_TIME,2) AS INT)\n"
            "  @START_15MIN = (@START_MIN / 15) * 15\n\n"
            "Kolom dihapus dari output: SELISIH_REJECT, HARI_DATA_HISTORIS"
        ),
    },
    {
        "Dashboard"   : DB_05,
        "Metrik"      : "Table — Trend Historis Reject U258 TOP 5 BIC",
        "Deskripsi"   : "Menampilkan riwayat reject U258 harian untuk 5 BIC dengan kenaikan tertinggi, pada jam yang sama selama 30 hari.",
        "Source Tabel": "dbo.T_TRN_DET_DAILY (filter U258)\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : "TGL              : Tanggal historis\nBIC              : Kode BIC\nBANK_NAME        : Nama bank\nREJECT_HISTORIS  : SUM(TOTAL) reject U258 per hari pada jam yang sama",
        "Group By"    : "HISTORICAL_DAILY sudah GROUP BY LOG_DATE, JAM, BIC\nFilter: hanya baris dengan JAM = @START_HOUR dan BIC masuk TOP5",
        "Full Syntax" : open("sql/05g_trend_historis_top5_bic.sql").read(),
        "Notes"       : (
            "Masih menggunakan T_TRN_DET_DAILY (per jam) untuk trend historis harian.\n"
            "Berguna untuk melihat apakah kenaikan U258 hari ini anomali\n"
            "atau memang sedang tren naik secara bertahap.\n"
            "TOP5_BIC CTE menggunakan ekspresi langsung di ORDER BY."
        ),
    },
    # ── DASHBOARD 03 — Peserta Melebihi Threshold ──────────────────────
    {
        "Dashboard"   : DB_03,
        "Metrik"      : "Stat — Jumlah Peserta Melebihi Threshold",
        "Deskripsi"   : "Menampilkan jumlah bank penerima (BANK_RFI) yang error rate kumulatifnya melampaui threshold pada hari berjalan.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY\n   -> Data live hari ini (H+0)\n   -> Filter: PAYMENT_TYPE IN (10, 110, 510)",
        "Columns"     : "Jumlah Peserta Melebihi Threshold : COUNT(*) dari TIME_EVENT CTE",
        "Group By"    : "Dihitung dari CTE TIME_EVENT yang mengidentifikasi peserta yang pertama kali melampaui threshold",
        "Full Syntax" : open("sql/03a_stat_jumlah_peserta_threshold.sql").read(),
        "Notes"       : (
            "Menggunakan 4 CTE berjenjang:\n"
            "1. HOURLY     : agregasi per jam per BANK_RFI\n"
            "2. CUMULATIVE : running total (window function SUM OVER)\n"
            "3. WITH_PCT   : hitung % error kumulatif\n"
            "4. TIME_EVENT : cari jam pertama saat threshold terlampaui"
        ),
    },
    {
        "Dashboard"   : DB_03,
        "Metrik"      : "Stat — Peserta % Error Tertinggi",
        "Deskripsi"   : "Menampilkan nama bank dan % error tertinggi di antara semua peserta yang melebihi threshold.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN untuk nama bank)",
        "Columns"     : "Peserta % Error Tertinggi : ISNULL(p.BANK_NAME, wp.BANK_RFI)\n% Error                  : wp.PCT_ERR",
        "Group By"    : "TOP 1 ORDER BY PCT_ERR DESC dari hasil JOIN WITH_PCT dan TIME_EVENT",
        "Full Syntax" : open("sql/03b_stat_peserta_error_tertinggi.sql").read(),
        "Notes"       : "LEFT JOIN T_PESERTA_DETAIL untuk nama bank. ISNULL fallback ke kode BIC jika nama tidak ditemukan.",
    },
    {
        "Dashboard"   : DB_03,
        "Metrik"      : "Stat — Total Volume Error Peserta Bermasalah",
        "Deskripsi"   : "Menampilkan total kumulatif unexpected error dari semua peserta yang melebihi threshold pada time event masing-masing.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY",
        "Columns"     : "Total Vol. Error Peserta Bermasalah : SUM(wp.CUM_ERR) pada jam time event",
        "Group By"    : "Agregasi global — SUM dari semua peserta yang masuk TIME_EVENT",
        "Full Syntax" : open("sql/03c_stat_total_vol_error_bermasalah.sql").read(),
        "Notes"       : "CUM_ERR diambil pada jam TIME_EVENT (bukan jam terakhir) — yaitu saat peserta pertama kali terdeteksi melampaui threshold.",
    },
    {
        "Dashboard"   : DB_03,
        "Metrik"      : "Stat — Threshold Aktif",
        "Deskripsi"   : "Menampilkan nilai parameter threshold yang sedang aktif digunakan.",
        "Source Tabel": "Tidak ada — nilai hardcoded sebagai parameter",
        "Columns"     : "Threshold % Error : 5.0\nMin Volume TRX   : 1000",
        "Group By"    : "Tidak ada",
        "Full Syntax" : open("sql/03d_stat_threshold_aktif.sql").read(),
        "Notes"       : (
            "Panel ini bersifat informatif untuk menampilkan parameter yang digunakan.\n"
            "Nilai dapat diubah sesuai kebutuhan:\n"
            "  @THRESHOLD_PCT : batas % error (default 5%)\n"
            "  @THRESHOLD_VOL : minimum volume transaksi peserta (default 1000)"
        ),
    },
    {
        "Dashboard"   : DB_03,
        "Metrik"      : "Table — Peserta Melebihi Threshold (dengan Nama Bank)",
        "Deskripsi"   : (
            "Menampilkan daftar peserta yang error rate kumulatifnya melebihi threshold,\n"
            "dilengkapi nama bank, time event, volume, dan % error.\n"
            "Terdiri dari 5 baris, jika lebih dari 5 ditampilkan rolling/bergantian."
        ),
        "Source Tabel": "dbo.T_TRN_LOG_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : (
            "NO                   : ROW_NUMBER() ORDER BY PCT_ERR DESC\n"
            "BIC                  : BANK_RFI\n"
            "BANK_NAME            : ISNULL(p.BANK_NAME, BANK_RFI)\n"
            "TIME_EVENT           : Jam pertama threshold terlampaui (HH:00)\n"
            "CUM_TRX              : Total transaksi kumulatif s.d time event\n"
            "VOLUME_UNEXPECTED_ERR: Total error kumulatif s.d time event\n"
            "% UNEXPECTED ERROR   : PCT_ERR s.d time event"
        ),
        "Group By"    : "Tidak ada GROUP BY di query utama — hasil dari join 4 CTE",
        "Full Syntax" : open("sql/03e_main_table_with_bank_name.sql").read(),
        "Notes"       : (
            "Enhancement dari query original:\n"
            "  + Tambah kolom BANK_NAME via LEFT JOIN T_PESERTA_DETAIL\n"
            "  + Tambah kolom CUM_TRX untuk konteks volume total\n"
            "INNER JOIN TIME_EVENT memastikan hanya peserta bermasalah yang muncul."
        ),
    },
    {
        "Dashboard"   : DB_03,
        "Metrik"      : "Table — Detail Kumulatif per Jam Peserta Bermasalah",
        "Deskripsi"   : "Menampilkan riwayat kumulatif per jam untuk setiap peserta bermasalah, menandai jam TIME EVENT secara eksplisit.",
        "Source Tabel": "dbo.T_TRN_LOG_DAILY\ndbo.T_PESERTA_DETAIL (LEFT JOIN)",
        "Columns"     : (
            "BANK_NAME  : ISNULL(p.BANK_NAME, BANK_RFI)\n"
            "BIC        : BANK_RFI\n"
            "JAM        : Jam dalam format HH:00\n"
            "CUM_TRX    : Transaksi kumulatif s.d jam tersebut\n"
            "CUM_ERR    : Error kumulatif s.d jam tersebut\n"
            "% ERROR    : PCT_ERR kumulatif\n"
            "KETERANGAN : 'TIME EVENT' pada jam threshold pertama kali terlampaui"
        ),
        "Group By"    : "Tidak ada GROUP BY — satu baris per BANK_RFI per JAM",
        "Full Syntax" : open("sql/03f_detail_per_jam_peserta_bermasalah.sql").read(),
        "Notes"       : (
            "INNER JOIN TIME_EVENT memfilter hanya peserta bermasalah.\n"
            "CASE WHEN wp.JAM = te.JAM_EVENT menandai baris time event.\n"
            "Berguna untuk analisis kapan dan seberapa cepat error meningkat."
        ),
    },
]

# ── Write header row ─────────────────────────────────────────────────────
for col_idx, header in enumerate(HEADERS, start=1):
    cell = ws.cell(row=1, column=col_idx, value=header)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = center
    cell.border = border
ws.row_dimensions[1].height = 30

# ── Write data rows ───────────────────────────────────────────────────────
prev_dashboard = None
for row_idx, row_data in enumerate(ROWS, start=2):
    # Shade alternating dashboards
    alt_fill = PatternFill("solid", fgColor="F0F7FF") if row_data["Dashboard"] != prev_dashboard and row_idx % 2 == 0 else None
    prev_dashboard = row_data["Dashboard"]

    for col_idx, header in enumerate(HEADERS, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=row_data.get(header, ""))
        cell.alignment = wrap
        cell.border = border
        cell.font = Font(size=10)

# ── Column widths ─────────────────────────────────────────────────────────
col_widths = [38, 35, 40, 40, 50, 45, 65, 55]
for i, width in enumerate(col_widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = width

# ── Row heights ───────────────────────────────────────────────────────────
for row_idx in range(2, len(ROWS) + 2):
    ws.row_dimensions[row_idx].height = 180

# ── Freeze header ─────────────────────────────────────────────────────────
ws.freeze_panes = "A2"

wb.save("monitoring_documentation.xlsx")

print(f"File saved: monitoring_documentation.xlsx ({len(ROWS)} rows)")
