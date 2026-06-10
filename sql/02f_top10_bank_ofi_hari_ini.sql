-- Table: Top 10 BANK_OFI Unexpected Error Terbanyak Hari Ini
SELECT TOP 10
    ISNULL(p.BANK_NAME, t.BANK_OFI)  AS [Bank Name],
    t.BANK_OFI                        AS BIC,
    SUM(TOTAL)                        AS [Total TRX],
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)          AS [Unexpected Error],
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))                  AS [% Error]
FROM dbo.T_TRN_LOG_DAILY t
LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_OFI = p.BANK_ID
WHERE t.BANK_OFI IS NOT NULL
GROUP BY t.BANK_OFI, p.BANK_NAME
ORDER BY [Unexpected Error] DESC
