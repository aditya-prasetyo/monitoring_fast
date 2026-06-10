-- Table: BIC Kenaikan Reject U258 (Enhanced + Nama Bank)
-- Sumber: X_T_TRANS_LOG_TEMP untuk historical dan current (15 menit vs 15 menit)
DECLARE @THRESHOLD_PCT  DECIMAL(5,2) = 20.0
DECLARE @START_TIME     VARCHAR(5)   = '06:30'  -- adjustable: format HH:MM
DECLARE @END_TIME       VARCHAR(5)   = '06:44'  -- adjustable: format HH:MM
DECLARE @START_HOUR     INT          = CAST(LEFT(@START_TIME, 2) AS INT)
DECLARE @START_MIN      INT          = CAST(RIGHT(@START_TIME, 2) AS INT)
DECLARE @START_15MIN    INT          = (@START_MIN / 15) * 15

;WITH HISTORICAL_DAILY AS (
    SELECT
        CAST(LOG_TIMESTAMP AS DATE)                         AS LOG_DATE,
        DATEPART(HOUR,   LOG_TIMESTAMP)                     AS JAM,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15        AS MENIT_AWAL,
        OFI                                                 AS BIC,
        COUNT(*)                                            AS DAY_REJECT
    FROM dbo.X_T_TRANS_LOG_TEMP
    WHERE OFI IS NOT NULL
      AND TRIM(STATUS_REASON_CODE) = 'U258'
      AND CAST(LOG_TIMESTAMP AS DATE) >= DATEADD(day, -30, CAST(GETDATE() AS DATE))
      AND CAST(LOG_TIMESTAMP AS DATE) <  CAST(GETDATE() AS DATE)
    GROUP BY
        CAST(LOG_TIMESTAMP AS DATE),
        DATEPART(HOUR,   LOG_TIMESTAMP),
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15,
        OFI
),
HISTORICAL_AVG AS (
    SELECT
        JAM,
        MENIT_AWAL,
        BIC,
        AVG(DAY_REJECT)             AS AVG_REJECT_15MIN,
        COUNT(DISTINCT LOG_DATE)    AS HARI_DATA
    FROM HISTORICAL_DAILY
    GROUP BY JAM, MENIT_AWAL, BIC
),
CURRENT_PERIOD AS (
    SELECT
        OFI                         AS BIC,
        COUNT(*)                    AS CUR_REJECT
    FROM dbo.X_T_TRANS_LOG_TEMP
    WHERE DATEPART(HOUR,   LOG_TIMESTAMP) = @START_HOUR
      AND (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15 = @START_15MIN
      AND CAST(LOG_TIMESTAMP AS DATE) = CAST(GETDATE() AS DATE)
      AND TRIM(STATUS_REASON_CODE) = 'U258'
      AND OFI IS NOT NULL
    GROUP BY OFI
)
SELECT TOP 10
    ROW_NUMBER() OVER (ORDER BY
        (cp.CUR_REJECT - ha.AVG_REJECT_15MIN) * 100.0
        / NULLIF(ha.AVG_REJECT_15MIN, 0) DESC)              AS NO,
    cp.BIC,
    ISNULL(p.BANK_NAME, cp.BIC)                             AS BANK_NAME,
    @START_TIME + ' - ' + @END_TIME                         AS TIME_PERIOD,
    ha.AVG_REJECT_15MIN                                     AS AVG_REJECT_HISTORIS,
    cp.CUR_REJECT                                           AS CURRENT_REJECT,
    CAST(
        (cp.CUR_REJECT - ha.AVG_REJECT_15MIN) * 100.0
        / NULLIF(ha.AVG_REJECT_15MIN, 0)
    AS DECIMAL(10,2))                                       AS PCT_KENAIKAN
FROM CURRENT_PERIOD cp
INNER JOIN HISTORICAL_AVG ha ON cp.BIC       = ha.BIC
                            AND ha.JAM        = @START_HOUR
                            AND ha.MENIT_AWAL = @START_15MIN
LEFT  JOIN dbo.T_PESERTA_DETAIL p ON cp.BIC = p.BANK_ID
WHERE (cp.CUR_REJECT - ha.AVG_REJECT_15MIN) * 100.0
      / NULLIF(ha.AVG_REJECT_15MIN, 0) > @THRESHOLD_PCT
ORDER BY PCT_KENAIKAN DESC
