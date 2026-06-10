-- Table: Breakdown per Payment Type Hari Ini
SELECT
    CASE CAST(PAYMENT_TYPE AS INT)
        WHEN 10  THEN 'CT (10)'
        WHEN 110 THEN 'RTP (110)'
        WHEN 510 THEN 'AE (510)'
        ELSE CAST(CAST(PAYMENT_TYPE AS INT) AS VARCHAR)
    END                       AS [Payment Type],
    SUM(TOTAL)                AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)  AS [Unexpected Error],
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))          AS [% Error]
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(PAYMENT_TYPE AS INT)
ORDER BY [Total TRX] DESC
