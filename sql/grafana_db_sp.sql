-- ============================================================
-- STORED PROCEDURES: unified nominal aggregation refresh
-- Created: 2026-06-11
-- ============================================================
-- Scheduling (SQL Server Agent):
--   SP_REFRESH_NOMINAL_TODAY : every 5 minutes
--   SP_REFRESH_NOMINAL_HIST  : once daily at 00:05
-- ============================================================


-- ------------------------------------------------------------
-- SP_REFRESH_NOMINAL_TODAY
-- MERGE T_NOMINAL_TODAY_AGG untuk semua STATUS_CODE
-- Run every 5 minutes
-- ------------------------------------------------------------
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_NOMINAL_TODAY
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @MAX_DATE DATE = (SELECT MAX(CAST(LOG_TIMESTAMP AS DATE)) FROM IPF_TRANS_LOG_MONIT);

    MERGE dbo.T_NOMINAL_TODAY_AGG AS tgt
    USING (
        -- STATUS_CODE = 'ALL': semua transaksi (UC05)
        SELECT
            'ALL'                                                AS STATUS_CODE,
            BANK_ID,
            DATEPART(HOUR, LOG_TIMESTAMP)                        AS BUCKET_HOUR,
            (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15         AS BUCKET_MINUTE,
            RIGHT('0' + CAST(DATEPART(HOUR, LOG_TIMESTAMP) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST((DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 AS VARCHAR), 2)  AS START_TIME,
            RIGHT('0' + CAST(((DATEPART(HOUR, LOG_TIMESTAMP) * 60 + (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 + 15) / 60) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST(((DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 + 15) % 60 AS VARCHAR), 2)  AS END_TIME,
            SUM(D_AMOUNT)                                        AS CURRENT_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE CAST(LOG_TIMESTAMP AS DATE) = @MAX_DATE
        GROUP BY BANK_ID,
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15

        UNION ALL

        -- STATUS_CODE = 'U258': reject U258 saja (UC06)
        SELECT
            'U258'                                               AS STATUS_CODE,
            BANK_ID,
            DATEPART(HOUR, LOG_TIMESTAMP)                        AS BUCKET_HOUR,
            (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15         AS BUCKET_MINUTE,
            RIGHT('0' + CAST(DATEPART(HOUR, LOG_TIMESTAMP) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST((DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 AS VARCHAR), 2)  AS START_TIME,
            RIGHT('0' + CAST(((DATEPART(HOUR, LOG_TIMESTAMP) * 60 + (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 + 15) / 60) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST(((DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 + 15) % 60 AS VARCHAR), 2)  AS END_TIME,
            SUM(D_AMOUNT)                                        AS CURRENT_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE CAST(LOG_TIMESTAMP AS DATE) = @MAX_DATE
          AND STATUS_REASON_CODE = 'U258'
        GROUP BY BANK_ID,
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15
    ) AS src
    ON  tgt.BANK_ID       = src.BANK_ID
    AND tgt.BUCKET_HOUR   = src.BUCKET_HOUR
    AND tgt.BUCKET_MINUTE = src.BUCKET_MINUTE
    AND tgt.STATUS_CODE   = src.STATUS_CODE
    WHEN MATCHED THEN
        UPDATE SET
            tgt.CURRENT_NOMINAL = src.CURRENT_NOMINAL,
            tgt.START_TIME      = src.START_TIME,
            tgt.END_TIME        = src.END_TIME,
            tgt.LAST_UPDATED    = GETDATE()
    WHEN NOT MATCHED BY TARGET THEN
        INSERT (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, START_TIME, END_TIME, CURRENT_NOMINAL, LAST_UPDATED)
        VALUES (src.BANK_ID, src.BUCKET_HOUR, src.BUCKET_MINUTE, src.STATUS_CODE, src.START_TIME, src.END_TIME, src.CURRENT_NOMINAL, GETDATE())
    WHEN NOT MATCHED BY SOURCE THEN
        DELETE;

END;
GO


-- ------------------------------------------------------------
-- SP_REFRESH_NOMINAL_HIST
-- TRUNCATE + INSERT T_NOMINAL_HIST_AGG untuk semua STATUS_CODE
-- Run once daily at 00:05
-- ------------------------------------------------------------
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_NOMINAL_HIST
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @MAX_DATE DATE = (SELECT MAX(CAST(LOG_TIMESTAMP AS DATE)) FROM IPF_TRANS_LOG_MONIT);

    TRUNCATE TABLE dbo.T_NOMINAL_HIST_AGG;

    -- STATUS_CODE = 'ALL': semua transaksi (UC05)
    INSERT INTO dbo.T_NOMINAL_HIST_AGG (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, AVG_NOMINAL_30D, LAST_UPDATED)
    SELECT BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, 'ALL', AVG(DAILY_NOMINAL), GETDATE()
    FROM (
        SELECT BANK_ID,
               DATEPART(HOUR, LOG_TIMESTAMP)                    AS BUCKET_HOUR,
               (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15     AS BUCKET_MINUTE,
               CAST(LOG_TIMESTAMP AS DATE)                      AS LOG_DATE,
               SUM(D_AMOUNT)                                    AS DAILY_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE CAST(LOG_TIMESTAMP AS DATE) >= DATEADD(day, -30, @MAX_DATE)
          AND CAST(LOG_TIMESTAMP AS DATE) <  @MAX_DATE
        GROUP BY BANK_ID,
                 CAST(LOG_TIMESTAMP AS DATE),
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15
    ) X
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE;

    -- STATUS_CODE = 'U258': reject U258 saja (UC06)
    INSERT INTO dbo.T_NOMINAL_HIST_AGG (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, AVG_NOMINAL_30D, LAST_UPDATED)
    SELECT BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, 'U258', AVG(DAILY_NOMINAL), GETDATE()
    FROM (
        SELECT BANK_ID,
               DATEPART(HOUR, LOG_TIMESTAMP)                    AS BUCKET_HOUR,
               (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15     AS BUCKET_MINUTE,
               CAST(LOG_TIMESTAMP AS DATE)                      AS LOG_DATE,
               SUM(D_AMOUNT)                                    AS DAILY_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE CAST(LOG_TIMESTAMP AS DATE) >= DATEADD(day, -30, @MAX_DATE)
          AND CAST(LOG_TIMESTAMP AS DATE) <  @MAX_DATE
          AND STATUS_REASON_CODE = 'U258'
        GROUP BY BANK_ID,
                 CAST(LOG_TIMESTAMP AS DATE),
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15
    ) X
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE;

END;
GO
