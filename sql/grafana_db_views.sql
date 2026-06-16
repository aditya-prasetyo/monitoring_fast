-- ============================================================
-- VIEWS: grafana_db
-- Generated: 2026-06-11
-- ============================================================
-- UC mapping:
--   UC01 - Transaksi vs Unexpected Error per Hari (30H)
--   UC02 - Transaksi vs Unexpected Error per Jam (H+0)
--   UC03 - BIC Melebihi Threshold Unexpected Error
--   UC04 - Status Likuiditas Peserta (Red / Amber / Green)
--   UC05 - Kenaikan Nominal Transaksi vs Avg 30H
--   UC06 - Kenaikan Reject U258 vs Avg 30H
-- ============================================================
-- Catatan parameter Grafana:
--   UC03 : WHERE VOL_UNEXPECTED_ERR > ${threshold_trx}
--   UC05 : WHERE START_TIME = '${start_time}' AND PCT_INCREASE > ${threshold_pct}
--   UC06 : WHERE START_TIME = '${start_time}' AND PCT_INCREASE > ${threshold_pct}
-- ============================================================


-- ------------------------------------------------------------
-- UC01: Transaksi vs Unexpected Error per Hari (30H)
-- Source: opda.dbo.T_TRN_DET_DAILY + T_TRN_LOG_DAILY
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC01_TRX_ERROR_HARIAN AS
SELECT TGL, STATUS_REASON_CODE, TOTAL_TRX
FROM (
    SELECT
        LOG_DATE                                    AS TGL,
        TRIM(STATUS_REASON_CODE)                    AS STATUS_REASON_CODE,
        SUM(CAST(TOTAL AS BIGINT))                  AS TOTAL_TRX
    FROM opda.dbo.T_TRN_DET_DAILY
    WHERE LOG_DATE >= CONVERT(VARCHAR, DATEADD(day, -29, CAST(GETDATE() AS DATE)), 23)
      AND LOG_DATE <  CONVERT(VARCHAR, CAST(GETDATE() AS DATE), 23)
    GROUP BY LOG_DATE, TRIM(STATUS_REASON_CODE)

    UNION ALL

    SELECT
        CONVERT(VARCHAR, CAST(GETDATE() AS DATE), 23) AS TGL,
        TRIM(STATUS_REASON_CODE)                       AS STATUS_REASON_CODE,
        SUM(CAST(TOTAL AS BIGINT))                     AS TOTAL_TRX
    FROM opda.dbo.T_TRN_LOG_DAILY
    GROUP BY TRIM(STATUS_REASON_CODE)
) X;


-- ------------------------------------------------------------
-- UC02: Transaksi vs Unexpected Error per Jam (H+0)
-- Source: opda.dbo.T_TRN_LOG_DAILY
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC02_TRX_ERROR_PERJAM AS
SELECT
    TRIM(LOG_TIME)              AS JAM,
    TRIM(STATUS_REASON_CODE)    AS STATUS_REASON_CODE,
    SUM(CAST(TOTAL AS BIGINT))  AS TOTAL_TRX
FROM opda.dbo.T_TRN_LOG_DAILY
GROUP BY TRIM(LOG_TIME), TRIM(STATUS_REASON_CODE);


-- ------------------------------------------------------------
-- UC03: BIC Unexpected Error Melebihi Threshold per 15 Menit
-- Source: IPF_TRANS_LOG_MONIT + T_MASTER_STATUS
-- Grafana query:
--   SELECT TOP 5
--       ROW_NUMBER() OVER (ORDER BY TIME_EVENT DESC) AS NO,
--       BIC, TIME_EVENT, PCT_UNEXPECTED_ERR, VOL_UNEXPECTED_ERR
--   FROM V_UC03_BIC_ERROR
--   WHERE VOL_UNEXPECTED_ERR > ${threshold_trx}
--     AND TIME_BUCKET = (SELECT MAX(TIME_BUCKET) FROM V_UC03_BIC_ERROR
--                        WHERE VOL_UNEXPECTED_ERR > ${threshold_trx})
--   ORDER BY VOL_UNEXPECTED_ERR DESC
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC03_BIC_ERROR AS
WITH TAGGED AS (
    SELECT
        t.BANK_ID,
        t.LOG_TIMESTAMP,
        CASE WHEN m.STATUS_CODE IS NOT NULL THEN 1 ELSE 0 END AS IS_UNEXPECTED
    FROM IPF_TRANS_LOG_MONIT t
    LEFT JOIN T_MASTER_STATUS m
           ON t.STATUS_REASON_CODE = m.STATUS_CODE
          AND m.STATUS_CATEGORY    = 'UNEXPECTED_ISSUE'
    WHERE CAST(t.LOG_TIMESTAMP AS DATE) = (SELECT MAX(CAST(LOG_TIMESTAMP AS DATE)) FROM IPF_TRANS_LOG_MONIT)
)
SELECT
    BANK_ID                                                     AS BIC,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP), LOG_TIMESTAMP)
    )                                                           AS TIME_BUCKET,
    FORMAT(MAX(CASE WHEN IS_UNEXPECTED = 1 THEN LOG_TIMESTAMP END), 'HH:mm')
                                                                AS TIME_EVENT,
    ROUND(SUM(IS_UNEXPECTED) * 100.0 / COUNT(*), 2)            AS PCT_UNEXPECTED_ERR,
    SUM(IS_UNEXPECTED)                                          AS VOL_UNEXPECTED_ERR
FROM TAGGED
GROUP BY
    BANK_ID,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP), LOG_TIMESTAMP)
    );


-- ------------------------------------------------------------
-- UC04: Status Likuiditas Peserta (Red / Amber / Green)
-- Source: LQM_PARTICIPANT_STATUS_MONIT
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC04_LIKUIDITAS AS
SELECT
    ROW_NUMBER() OVER (ORDER BY
        CASE POSITION_STATE WHEN 'R' THEN 1 WHEN 'A' THEN 2 WHEN 'G' THEN 3 END,
        BANK_ID)                                        AS NO,
    BANK_ID                                             AS BIC,
    CASE POSITION_STATE
        WHEN 'R' THEN 'RED'
        WHEN 'A' THEN 'AMBER'
        WHEN 'G' THEN 'GREEN'
    END                                                 AS STATUS,
    FORMAT(START_TIME_STATUS, 'yyyy-MM-dd HH:mm')      AS START_TIME_STATUS,
    MINIMUM_BALANCE_RP,
    CURRENT_BALANCE_RP                                  AS CURRENT_BALANCE_LIQUIDITY_RP
FROM LQM_PARTICIPANT_STATUS_MONIT
WHERE POSITION_STATE IN ('R', 'A', 'G');


-- ------------------------------------------------------------
-- UC05: Kenaikan Nominal Transaksi vs Avg 30H per 15 Menit
-- Source: T_UC05_TODAY_AGG (refresh 5 menit) + T_UC05_HIST_AGG (refresh harian)
-- Refresh: EXEC SP_REFRESH_NOMINAL_TODAY (tiap 5 menit)
--          EXEC SP_REFRESH_NOMINAL_HIST  (tiap hari 00:05)
-- Grafana query:
--   SELECT TOP 10
--       ROW_NUMBER() OVER (ORDER BY PCT_INCREASE DESC) AS NO,
--       BIC, START_TIME, END_TIME, AVG_NOMINAL_30D, CURRENT_NOMINAL, PCT_INCREASE
--   FROM V_UC05_KENAIKAN_NOMINAL
--   WHERE START_TIME = '${start_time}'
--     AND PCT_INCREASE > ${threshold_pct}
--   ORDER BY PCT_INCREASE DESC
--
-- Grafana variable start_time (type: Query):
--   SELECT DISTINCT START_TIME FROM V_UC05_KENAIKAN_NOMINAL ORDER BY START_TIME DESC
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC05_KENAIKAN_NOMINAL AS
SELECT
    t.BANK_ID                                                   AS BIC,
    t.BUCKET_HOUR,
    t.BUCKET_MINUTE,
    t.START_TIME,
    t.END_TIME,
    h.AVG_NOMINAL_30D,
    t.CURRENT_NOMINAL,
    ROUND((t.CURRENT_NOMINAL - h.AVG_NOMINAL_30D) * 100.0
          / NULLIF(h.AVG_NOMINAL_30D, 0), 2)                   AS PCT_INCREASE
FROM dbo.T_NOMINAL_TODAY_AGG t
JOIN dbo.T_NOMINAL_HIST_AGG  h ON t.BANK_ID       = h.BANK_ID
                               AND t.BUCKET_HOUR   = h.BUCKET_HOUR
                               AND t.BUCKET_MINUTE = h.BUCKET_MINUTE
                               AND t.STATUS_CODE   = h.STATUS_CODE
WHERE t.STATUS_CODE = 'ALL';


-- ------------------------------------------------------------
-- UC06: Kenaikan Reject U258 vs Avg 30H per 15 Menit
-- Source: T_UC06_TODAY_AGG (refresh 5 menit) + T_UC06_HIST_AGG (refresh harian)
-- Refresh: EXEC SP_REFRESH_NOMINAL_TODAY (tiap 5 menit)
--          EXEC SP_REFRESH_NOMINAL_HIST  (tiap hari 00:05)
-- Grafana query: sama seperti UC05, ganti V_UC05 -> V_UC06
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC06_KENAIKAN_REJECT_U258 AS
SELECT
    t.BANK_ID                                                   AS BIC,
    t.BUCKET_HOUR,
    t.BUCKET_MINUTE,
    t.START_TIME,
    t.END_TIME,
    h.AVG_NOMINAL_30D,
    t.CURRENT_NOMINAL,
    ROUND((t.CURRENT_NOMINAL - h.AVG_NOMINAL_30D) * 100.0
          / NULLIF(h.AVG_NOMINAL_30D, 0), 2)                   AS PCT_INCREASE
FROM dbo.T_NOMINAL_TODAY_AGG t
JOIN dbo.T_NOMINAL_HIST_AGG  h ON t.BANK_ID       = h.BANK_ID
                               AND t.BUCKET_HOUR   = h.BUCKET_HOUR
                               AND t.BUCKET_MINUTE = h.BUCKET_MINUTE
                               AND t.STATUS_CODE   = h.STATUS_CODE
WHERE t.STATUS_CODE = 'U258';
