-- Dashboard:
-- Berdasarkan Kenaikan Nominal Transaksi
--
-- Detail informasi:
-- Tabel BIC yang mengalami kenaikan nominal transaksi lebih dari
-- % threshold dari nominal transaksi rata-rata 30 hari sebelumnya
-- pada 15 menit periode waktu yang sama
--
-- Kolom output:
-- NO                  : Nomor urut (ranking % kenaikan tertinggi)
-- BIC                 : Kode BIC bank pengirim (BANK_OFI)
-- TIME_PERIOD         : Periode waktu (START_TIME - END_TIME)
-- AVERAGE_NOMINAL_30D : Rata-rata nominal transaksi 30 hari pada jam yg sama
-- CURRENT_NOMINAL     : Nominal transaksi periode ini
-- PCT_KENAIKAN        : Persentase kenaikan vs rata-rata 30 hari
--
-- Parameter (adjustable di Grafana):
-- @THRESHOLD_PCT : Threshold % kenaikan nominal transaksi (default 1%)
-- @START_TIME    : Waktu mulai periode monitoring (format HH:MM, default jam berjalan)
-- @END_TIME      : Waktu akhir periode monitoring  (format HH:MM, default jam berjalan)
-- Waktu update berkala dashboard (mm:ss)

DECLARE @THRESHOLD_PCT DECIMAL(5,2) = 1.0
DECLARE @START_TIME    VARCHAR(5)   = '02:00'  -- adjustable: format HH:MM
DECLARE @END_TIME      VARCHAR(5)   = '02:15'  -- adjustable: format HH:MM
DECLARE @START_HOUR    INT          = CAST(LEFT(@START_TIME, 2) AS INT)

;WITH HISTORICAL_DAILY AS (
    SELECT
        LOG_DATE,
        CAST(LOG_TIME AS INT)  AS JAM,
        BANK_OFI               AS BIC,
        SUM(AMOUNT)            AS DAY_AMOUNT
    FROM dbo.T_TRN_DET_DAILY
    WHERE BANK_OFI IS NOT NULL
      AND LOG_DATE >= DATEADD(day, -30, CAST(GETDATE() AS DATE))
      AND LOG_DATE <  CAST(GETDATE() AS DATE)
    GROUP BY LOG_DATE, CAST(LOG_TIME AS INT), BANK_OFI
),
HISTORICAL_AVG AS (
    SELECT
        JAM,
        BIC,
        AVG(DAY_AMOUNT)          AS AVG_AMOUNT_30D,
        COUNT(DISTINCT LOG_DATE) AS HARI_DATA
    FROM HISTORICAL_DAILY
    GROUP BY JAM, BIC
),
CURRENT_PERIOD AS (
    SELECT
        CAST(LOG_TIME AS INT)  AS JAM,
        BANK_OFI               AS BIC,
        SUM(AMOUNT)            AS CUR_AMOUNT
    FROM dbo.T_TRN_LOG_DAILY
    WHERE CAST(LOG_TIME AS INT) = @START_HOUR
      AND BANK_OFI IS NOT NULL
    GROUP BY CAST(LOG_TIME AS INT), BANK_OFI
)
SELECT
    ROW_NUMBER() OVER (ORDER BY
        (cp.CUR_AMOUNT - ha.AVG_AMOUNT_30D) * 100.0
        / NULLIF(ha.AVG_AMOUNT_30D, 0) DESC)                         AS NO,
    cp.BIC,
    @START_TIME + ' - ' + @END_TIME                                  AS TIME_PERIOD,
    ha.AVG_AMOUNT_30D                                                AS AVERAGE_NOMINAL_30D,
    cp.CUR_AMOUNT                                                    AS CURRENT_NOMINAL,
    CAST(
        (cp.CUR_AMOUNT - ha.AVG_AMOUNT_30D) * 100.0
        / NULLIF(ha.AVG_AMOUNT_30D, 0)
    AS DECIMAL(10,2))                                                AS PCT_KENAIKAN
FROM CURRENT_PERIOD cp
INNER JOIN HISTORICAL_AVG ha ON cp.BIC = ha.BIC AND cp.JAM = ha.JAM
WHERE (cp.CUR_AMOUNT - ha.AVG_AMOUNT_30D) * 100.0
      / NULLIF(ha.AVG_AMOUNT_30D, 0) > @THRESHOLD_PCT
ORDER BY PCT_KENAIKAN DESC

