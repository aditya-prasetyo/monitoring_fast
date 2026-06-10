-- Dashboard:
-- Data Transaksi vs Unexpected Error (Harian)
--
-- Detail informasi:
-- Table Bar
-- Volume transaksi vs volume unexpected error H+0 per jam
-- Y axis = Volume trx
-- X axis = Waktu (HH:00)
-- Bar Biru  = Volume Transaksi
-- Bar Merah = Volume Transaksi Unexpected Error
--
-- Parameter:
-- Waktu update berkala dashboard (mm:ss)

SELECT
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00'  AS WAKTU,
    SUM(TOTAL)                                                        AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                                          AS UNEXPECTED_ERR
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY CAST(LOG_TIME AS INT)
