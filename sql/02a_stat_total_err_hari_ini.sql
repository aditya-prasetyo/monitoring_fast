-- Stat: Total Unexpected Error Hari Ini (H+0)
SELECT
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END) AS [Total Unexpected Error Hari Ini]
FROM dbo.T_TRN_LOG_DAILY
