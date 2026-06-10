-- Trend % Error Rate 30 Hari (untuk timeseries Grafana)
-- Kolom 'time' wajib bertype DATETIME agar dikenali Grafana
SELECT
    CAST(LOG_DATE AS DATETIME)    AS time,
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))              AS [% Error]
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day, -29, CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE
UNION ALL
SELECT
    CAST(CAST(GETDATE() AS DATE) AS DATETIME),
    CAST(
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) * 100.0
        / NULLIF(SUM(TOTAL), 0)
    AS DECIMAL(5,2))
FROM dbo.T_TRN_LOG_DAILY
ORDER BY time
