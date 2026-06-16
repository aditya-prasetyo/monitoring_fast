-- ============================================================
-- VIEWS v2: grafana_db
-- Updated : 2026-06-16
-- Source  : T_TRX_5MIN_AGG (UC03, UC05, UC06)
--           LQM_PARTICIPANT_STATUS_MONIT (UC04)
-- Changes : UC03/05/06 tidak lagi pakai IPF_TRANS_LOG_MONIT.
--           UC05/UC06 tidak perlu SP_REFRESH_* dan T_NOMINAL_*_AGG.
-- ============================================================
-- UC mapping:
--   UC01 - Transaksi vs Unexpected Error per Hari (30H)   -> tidak berubah
--   UC02 - Transaksi vs Unexpected Error per Jam (H+0)    -> tidak berubah
--   UC03 - BIC Melebihi Threshold Unexpected Error        -> T_TRX_5MIN_AGG
--   UC04 - Status Likuiditas Peserta (Red/Amber/Green)    -> tidak berubah
--   UC05 - Kenaikan Nominal Transaksi vs Avg 30H          -> T_TRX_5MIN_AGG
--   UC06 - Kenaikan Reject U258 vs Avg 30H                -> T_TRX_5MIN_AGG
-- ============================================================


-- ------------------------------------------------------------
-- UC03: BIC Melebihi Threshold Unexpected Error per 15 Menit
-- Source  : T_TRX_5MIN_AGG + T_MASTER_STATUS
-- Logic   : Aggregate 5-menit bucket -> 15-menit bucket.
--           TOTAL_TRX dari baris yang STATUS_REASON_CODE masuk
--           kategori UNEXPECTED_ISSUE dihitung sebagai unexpected.
-- Kolom   : BIC, TIME_BUCKET, TIME_EVENT, PCT_UNEXPECTED_ERR,
--           VOL_UNEXPECTED_ERR
--
-- Grafana panel : Table, refresh otomatis
-- Grafana query :
--   SELECT TOP 5
--       ROW_NUMBER() OVER (ORDER BY TIME_EVENT DESC) AS NO,
--       BIC, TIME_EVENT, PCT_UNEXPECTED_ERR, VOL_UNEXPECTED_ERR
--   FROM V_UC03_BIC_ERROR
--   WHERE VOL_UNEXPECTED_ERR > ${threshold_trx}
--     AND TIME_BUCKET = (SELECT MAX(TIME_BUCKET) FROM V_UC03_BIC_ERROR
--                        WHERE VOL_UNEXPECTED_ERR > ${threshold_trx})
--   ORDER BY VOL_UNEXPECTED_ERR DESC
--
-- Grafana variable:
--   threshold_trx : Text box, default = 10
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC03_BIC_ERROR AS
WITH BUCKETS_15 AS (
    SELECT
        a.BANK_ID,
        DATEADD(MINUTE,
            (DATEPART(MINUTE, a.BUCKET_DT) / 15) * 15 - DATEPART(MINUTE, a.BUCKET_DT),
            DATEADD(SECOND, -DATEPART(SECOND, CAST(a.BUCKET_DT AS DATETIME2(0))),
                    CAST(a.BUCKET_DT AS DATETIME2(0)))
        )                                                               AS TIME_BUCKET,
        a.TOTAL_TRX,
        CASE WHEN m.STATUS_CODE IS NOT NULL THEN a.TOTAL_TRX ELSE 0
        END                                                             AS UNEXPECTED_TRX,
        CASE WHEN m.STATUS_CODE IS NOT NULL THEN a.SRC_LAST_MODIFIED
        END                                                             AS UNEXPECTED_TS
    FROM dbo.T_TRX_5MIN_AGG a
    LEFT JOIN dbo.T_MASTER_STATUS m
           ON a.STATUS_REASON_CODE = m.STATUS_CODE
          AND m.STATUS_CATEGORY    = 'UNEXPECTED_ISSUE'
    WHERE a.BUCKET_DT >= CAST(CAST(GETDATE() AS DATE) AS DATETIME2)
      AND a.BUCKET_DT <  DATEADD(DAY, 1, CAST(CAST(GETDATE() AS DATE) AS DATETIME2))
)
SELECT
    BANK_ID                                                              AS BIC,
    TIME_BUCKET,
    FORMAT(MAX(UNEXPECTED_TS), 'HH:mm')                                 AS TIME_EVENT,
    ROUND(SUM(UNEXPECTED_TRX) * 100.0 / NULLIF(SUM(TOTAL_TRX), 0), 2) AS PCT_UNEXPECTED_ERR,
    SUM(UNEXPECTED_TRX)                                                  AS VOL_UNEXPECTED_ERR
FROM BUCKETS_15
GROUP BY BANK_ID, TIME_BUCKET;
GO


-- ------------------------------------------------------------
-- UC04: Status Likuiditas Peserta (Red / Amber / Green)
-- Source  : LQM_PARTICIPANT_STATUS_MONIT  (tidak berubah)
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
GO


-- ------------------------------------------------------------
-- UC05: Kenaikan Nominal Transaksi vs Rata-rata 30 Hari
-- Source  : T_TRX_5MIN_AGG (semua STATUS_REASON_CODE)
-- Granularitas: 5 menit (BUCKET_DT langsung)
-- Logic   : Setiap 5-menit bucket dibandingkan vs rata-rata hari yang
--           sama (BUCKET_HOUR + BUCKET_MINUTE) selama 30 hari terakhir.
--           Filter window dilakukan di Grafana panel SQL.
-- Kolom   : BIC, BUCKET_DT, CURRENT_NOMINAL, AVG_NOMINAL_30D, PCT_INCREASE
--
-- Grafana variable:
--   interval_min : Custom, values = 30,60,120,240,480
--                  Label = "Window (menit)"
--
-- Grafana panel SQL:
--   SELECT BIC, BUCKET_DT AS time, CURRENT_NOMINAL, AVG_NOMINAL_30D, PCT_INCREASE
--   FROM V_UC05_KENAIKAN_NOMINAL
--   WHERE BUCKET_DT >= DATEADD(MINUTE, -${interval_min},
--                         DATEADD(MINUTE, (5 - DATEPART(MINUTE,GETDATE())%5)%5,
--                                 DATEADD(SECOND, -DATEPART(SECOND,GETDATE()), GETDATE())))
--     AND BUCKET_DT <   DATEADD(MINUTE, (5 - DATEPART(MINUTE,GETDATE())%5)%5,
--                                 DATEADD(SECOND, -DATEPART(SECOND,GETDATE()), GETDATE()))
--     AND PCT_INCREASE > ${threshold_pct}
--   ORDER BY BUCKET_DT, BIC
--
-- Grafana variable threshold_pct: Text box, default = 15
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC05_KENAIKAN_NOMINAL AS
WITH HIST_DAILY AS (
    SELECT
        BANK_ID,
        DATEPART(HOUR,   BUCKET_DT)               AS BUCKET_HOUR,
        DATEPART(MINUTE, BUCKET_DT)               AS BUCKET_MINUTE,
        CAST(BUCKET_DT AS DATE)                   AS LOG_DATE,
        SUM(TOTAL_NOMINAL)                        AS DAILY_NOMINAL
    FROM dbo.T_TRX_5MIN_AGG
    WHERE BUCKET_DT >= CAST(DATEADD(DAY, -30, CAST(GETDATE() AS DATE)) AS DATETIME2)
      AND BUCKET_DT <  CAST(CAST(GETDATE() AS DATE) AS DATETIME2)
    GROUP BY
        BANK_ID,
        DATEPART(HOUR,   BUCKET_DT),
        DATEPART(MINUTE, BUCKET_DT),
        CAST(BUCKET_DT AS DATE)
),
HIST_AGG AS (
    SELECT
        BANK_ID,
        BUCKET_HOUR,
        BUCKET_MINUTE,
        AVG(DAILY_NOMINAL) AS AVG_NOMINAL_30D
    FROM HIST_DAILY
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE
)
SELECT
    a.BANK_ID                                                           AS BIC,
    a.BUCKET_DT,
    a.TOTAL_NOMINAL                                                     AS CURRENT_NOMINAL,
    h.AVG_NOMINAL_30D,
    ROUND((a.TOTAL_NOMINAL - h.AVG_NOMINAL_30D) * 100.0
          / NULLIF(h.AVG_NOMINAL_30D, 0), 2)                          AS PCT_INCREASE
FROM dbo.T_TRX_5MIN_AGG a
LEFT JOIN HIST_AGG h ON a.BANK_ID                    = h.BANK_ID
                    AND DATEPART(HOUR,   a.BUCKET_DT) = h.BUCKET_HOUR
                    AND DATEPART(MINUTE, a.BUCKET_DT) = h.BUCKET_MINUTE
WHERE a.BUCKET_DT >= CAST(CAST(GETDATE() AS DATE) AS DATETIME2);
GO


-- ------------------------------------------------------------
-- UC06: Kenaikan Reject U258 vs Rata-rata 30 Hari
-- Source  : T_TRX_5MIN_AGG WHERE STATUS_REASON_CODE = 'U258'
-- Granularitas: 5 menit (sama dengan UC05)
-- Logic   : Sama dengan UC05, hanya untuk reject U258
-- Grafana panel SQL: sama, ganti V_UC05 -> V_UC06
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC06_KENAIKAN_REJECT_U258 AS
WITH HIST_DAILY AS (
    SELECT
        BANK_ID,
        DATEPART(HOUR,   BUCKET_DT)               AS BUCKET_HOUR,
        DATEPART(MINUTE, BUCKET_DT)               AS BUCKET_MINUTE,
        CAST(BUCKET_DT AS DATE)                   AS LOG_DATE,
        SUM(TOTAL_NOMINAL)                        AS DAILY_NOMINAL
    FROM dbo.T_TRX_5MIN_AGG
    WHERE BUCKET_DT >= CAST(DATEADD(DAY, -30, CAST(GETDATE() AS DATE)) AS DATETIME2)
      AND BUCKET_DT <  CAST(CAST(GETDATE() AS DATE) AS DATETIME2)
      AND STATUS_REASON_CODE = 'U258'
    GROUP BY
        BANK_ID,
        DATEPART(HOUR,   BUCKET_DT),
        DATEPART(MINUTE, BUCKET_DT),
        CAST(BUCKET_DT AS DATE)
),
HIST_AGG AS (
    SELECT
        BANK_ID,
        BUCKET_HOUR,
        BUCKET_MINUTE,
        AVG(DAILY_NOMINAL) AS AVG_NOMINAL_30D
    FROM HIST_DAILY
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE
)
SELECT
    a.BANK_ID                                                           AS BIC,
    a.BUCKET_DT,
    a.TOTAL_NOMINAL                                                     AS CURRENT_NOMINAL,
    h.AVG_NOMINAL_30D,
    ROUND((a.TOTAL_NOMINAL - h.AVG_NOMINAL_30D) * 100.0
          / NULLIF(h.AVG_NOMINAL_30D, 0), 2)                          AS PCT_INCREASE
FROM dbo.T_TRX_5MIN_AGG a
LEFT JOIN HIST_AGG h ON a.BANK_ID                    = h.BANK_ID
                    AND DATEPART(HOUR,   a.BUCKET_DT) = h.BUCKET_HOUR
                    AND DATEPART(MINUTE, a.BUCKET_DT) = h.BUCKET_MINUTE
WHERE a.BUCKET_DT >= CAST(CAST(GETDATE() AS DATE) AS DATETIME2)
  AND a.STATUS_REASON_CODE = 'U258';
GO
