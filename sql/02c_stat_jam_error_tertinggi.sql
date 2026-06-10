-- Stat: Jam dengan % Error Tertinggi hari ini
SELECT TOP 1
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00' AS [Jam Error Tertinggi],
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))                                               AS [% Error]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY [% Error] DESC
