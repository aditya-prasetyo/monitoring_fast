-- Stat: Jam Tersibuk (jam dengan volume transaksi tertinggi hari ini)
SELECT TOP 1
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00' AS [Jam Tersibuk],
    SUM(TOTAL)                                                       AS [Total TRX]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY SUM(TOTAL) DESC
