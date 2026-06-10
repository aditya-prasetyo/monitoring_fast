-- Stat: Total Transaksi Hari Ini (H+0)
SELECT SUM(TOTAL) AS [Total TRX Hari Ini]
FROM dbo.T_TRN_LOG_DAILY
