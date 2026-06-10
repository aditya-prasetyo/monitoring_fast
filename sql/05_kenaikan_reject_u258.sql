-- Dashboard:
-- Berdasarkan Kenaikan Transaksi Reject U258
--
-- Detail informasi:
-- Tabel BIC yang mengalami kenaikan transaksi rejected U258
-- lebih dari % threshold dari rata-rata reject U258 historis 30 hari
-- pada 15 menit periode waktu yang sama (apel vs apel)
--
-- Sumber data:
-- HISTORICAL_DAILY: X_T_TRANS_LOG_TEMP (H-30 s.d H-1, per 15 menit)
-- CURRENT_PERIOD  : X_T_TRANS_LOG_TEMP (hari ini, per 15 menit)
-- Tidak ada konversi/approximasi — granularitas sama
--
-- Kolom output:
-- NO                  : Nomor urut (ranking % kenaikan tertinggi)
-- BIC                 : Kode BIC bank pengirim (OFI)
-- TIME_PERIOD         : Periode 15 menit (HH:MM - HH:MM)
-- AVG_REJECT_HISTORIS : Rata-rata reject U258 per 15 menit (30 hari)
-- CURRENT_REJECT      : Jumlah reject U258 dalam 15 menit ini
-- PCT_KENAIKAN        : % kenaikan vs baseline historis
--
-- Parameter (adjustable di Grafana):
-- @THRESHOLD_PCT : Threshold % kenaikan (default 20%)
-- @START_TIME    : Waktu mulai periode 15 menit (format HH:MM)
-- @END_TIME      : Waktu akhir periode 15 menit (format HH:MM)

DECLARE @THRESHOLD_PCT  DECIMAL(5,2) = 20.0
DECLARE @START_TIME     VARCHAR(5)   = '06:30'  -- adjustable: format HH:MM
DECLARE @END_TIME       VARCHAR(5)   = '06:44'  -- adjustable: format HH:MM
DECLARE @START_HOUR     INT          = CAST(LEFT(@START_TIME, 2) AS INT)
DECLARE @START_MIN      INT          = CAST(RIGHT(@START_TIME, 2) AS INT)
DECLARE @START_15MIN    INT          = (@START_MIN / 15) * 15

;WITH HISTORICAL_DAILY AS (
    -- H-30 s.d H-1: COUNT reject U258 per 15 menit per BIC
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
    -- Rata-rata reject U258 per slot 15 menit (jam + menit awal) per BIC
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
    -- Hari ini: COUNT reject U258 dalam window 15 menit yang sama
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
),
RESULT AS (
    SELECT
        cp.BIC,
        @START_TIME + ' - ' + @END_TIME                    AS TIME_PERIOD,
        ha.AVG_REJECT_15MIN                                 AS AVG_REJECT,
        cp.CUR_REJECT                                       AS CUR_REJECT,
        CAST(
            (cp.CUR_REJECT - ha.AVG_REJECT_15MIN) * 100.0
            / NULLIF(ha.AVG_REJECT_15MIN, 0)
        AS DECIMAL(10,2))                                   AS PCT_KENAIKAN
    FROM CURRENT_PERIOD cp
    INNER JOIN HISTORICAL_AVG ha ON cp.BIC       = ha.BIC
                                AND ha.JAM        = @START_HOUR
                                AND ha.MENIT_AWAL = @START_15MIN
    WHERE (cp.CUR_REJECT - ha.AVG_REJECT_15MIN) * 100.0
          / NULLIF(ha.AVG_REJECT_15MIN, 0) > @THRESHOLD_PCT
)
SELECT TOP 10
    ROW_NUMBER() OVER (ORDER BY PCT_KENAIKAN DESC)  AS NO,
    BIC,
    TIME_PERIOD,
    AVG_REJECT                                      AS AVG_REJECT_HISTORIS,
    CUR_REJECT                                      AS CURRENT_REJECT,
    PCT_KENAIKAN
FROM RESULT
ORDER BY PCT_KENAIKAN DESC
