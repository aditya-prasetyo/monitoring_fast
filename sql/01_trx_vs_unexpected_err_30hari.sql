-- Dashboard:
-- Data Transaksi vs Unexpected Error (30 Hari Terakhir)
--
-- Detail informasi:
-- Table Bar
-- Volume transaksi vs volume unexpected error H-29 s.d H+0
-- Y axis = Volume trx
-- X axis = Tanggal
-- Bar Biru  = Volume Transaksi
-- Bar Merah = Volume Transaksi Unexpected Error
--
-- Parameter:
-- Waktu update berkala dashboard (mm:ss)

-- Bagian 1: H-29 s.d H-1 (data historis)
SELECT
    LOG_DATE                                        AS TGL,
    SUM(TOTAL)                                      AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                        AS UNEXPECTED_ERR,
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))                                AS PCT_UNEXPECTED_ERR
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day, -29, CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE

UNION ALL

-- Bagian 2: H+0 (hari ini, data live)
SELECT
    CAST(GETDATE() AS DATE)                         AS TGL,
    SUM(TOTAL)                                      AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                        AS UNEXPECTED_ERR,
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))                                AS PCT_UNEXPECTED_ERR
FROM dbo.T_TRN_LOG_DAILY

ORDER BY TGL
