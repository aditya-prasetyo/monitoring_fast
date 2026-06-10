-- Dashboard: 
-- Data transaksi vs Unexpected Error (30 Hari terakhir)
-- 
-- Detail informasi:
-- Table Bar
-- Volume transaksi vs volume unexpected error H-29 s.d H+0
-- Y axis = Volume trx
-- X axis = Tanggal
-- Bar Biru = Volume Transaksi
-- Bar Merah =  Volume Transaksi Unexpected error
-- 
-- Parameter:
-- Waktu update berkala dashboard (mm:ss)
SELECT
    LOG_DATE                                    AS TGL,
    SUM(TOTAL)                                  AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                    AS UNEXPECTED_ERR
FROM dbo.T_TRN_DET_DAILY
WHERE LOG_DATE >= DATEADD(day, -29, CAST(GETDATE() AS DATE))
  AND LOG_DATE <  CAST(GETDATE() AS DATE)
GROUP BY LOG_DATE
UNION ALL
-- H+0: dari T_TRN_LOG_DAILY (hari ini)
SELECT
    CAST(GETDATE() AS DATE)                     AS TGL,
    SUM(TOTAL)                                  AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                    AS UNEXPECTED_ERR
FROM dbo.T_TRN_LOG_DAILY
ORDER BY TGL

-- Dashboard: 
-- Data transaksi vs Unexpected Error (harian)  
-- 
-- Detail informasi:
-- Table Bar
-- Volume transaksi vs volume unexpected error H+0
-- Y axis = Volume trx
-- X axis = Waktu (hh:mm)
-- Bar Biru = Volume Transaksi
-- Bar Merah =  Volume Transaksi Unexpected error

-- 
-- Parameter:
-- Waktu update berkala dashboard (mm:ss)
SELECT
    RIGHT('0' + CAST(CAST(LOG_TIME AS INT) AS VARCHAR), 2) + ':00'  AS WAKTU,
    SUM(TOTAL)                                                        AS TOTAL_TRX,
    SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
        'U173','U170','U993','U258','U901','U900',
        'U902','U172','U904','U908','U912','U314','U171'
    ) THEN TOTAL ELSE 0 END)                                          AS UNEXPECTED_ERR
FROM dbo.T_TRN_LOG_DAILY
GROUP BY CAST(LOG_TIME AS INT)
ORDER BY CAST(LOG_TIME AS INT)


-- Dashboard: 
-- Data peserta yang unexpected error melebih threshold
-- 
-- Detail informasi:
-- Table peserta dalam rentang tertentu dan jumlah transaksi tertentu
-- Incoming message AE dan CT yang unexpected error melebih threshold

-- Time Event : Waktu terjadinya kenaikan rejected unexpected error saat pemantauan
-- Volume Unexpected error : Jumlah transaksi yang rejected unexpected error selama hari itu s.d waktu kejadian (waktu event)

-- Terdiri dari 5 baris, jika lebih dari 5 sistem akan menampilkan table secara bergantian / rolling
-- 
-- Parameter:
-- - Waktu update berkala dashboard (mm:ss)
-- - Threshold transaksi incoming unexpected error (xxx.xxx.xxx transaction)
DECLARE @THRESHOLD_PCT DECIMAL(5,2) = 5.0    -- % threshold unexpected error
DECLARE @THRESHOLD_VOL INT          = 1000   -- minimum volume transaksi peserta

;WITH HOURLY AS (
    SELECT
        CAST(LOG_TIME AS INT)   AS JAM,
        BANK_RFI,
        SUM(TOTAL)              AS TRX_JAM,
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END) AS ERR_JAM
    FROM dbo.T_TRN_LOG_DAILY
    WHERE PAYMENT_TYPE IN (10, 110, 510)
      AND BANK_RFI IS NOT NULL
    GROUP BY CAST(LOG_TIME AS INT), BANK_RFI
),
CUMULATIVE AS (
    SELECT
        JAM, BANK_RFI,
        SUM(TRX_JAM) OVER (PARTITION BY BANK_RFI ORDER BY JAM ROWS UNBOUNDED PRECEDING) AS CUM_TRX,
        SUM(ERR_JAM) OVER (PARTITION BY BANK_RFI ORDER BY JAM ROWS UNBOUNDED PRECEDING) AS CUM_ERR
    FROM HOURLY
),
WITH_PCT AS (
    SELECT JAM, BANK_RFI, CUM_TRX, CUM_ERR,
        CAST(CUM_ERR * 100.0 / NULLIF(CUM_TRX, 0) AS DECIMAL(5,2)) AS PCT_ERR
    FROM CUMULATIVE
),
TIME_EVENT AS (
    SELECT BANK_RFI, MIN(JAM) AS JAM_EVENT
    FROM WITH_PCT
    WHERE PCT_ERR > @THRESHOLD_PCT
      AND CUM_TRX >= @THRESHOLD_VOL
    GROUP BY BANK_RFI
)
SELECT
    ROW_NUMBER() OVER (ORDER BY wp.PCT_ERR DESC) AS NO,
    wp.BANK_RFI                                  AS BIC_PARTICIPANT,
    RIGHT('0' + CAST(te.JAM_EVENT AS VARCHAR),2) + ':00' AS TIME_EVENT,
    wp.PCT_ERR                                   AS [% UNEXPECTED ERROR],
    wp.CUM_ERR                                   AS VOLUME_UNEXPECTED_ERR
FROM WITH_PCT wp
INNER JOIN TIME_EVENT te ON wp.BANK_RFI = te.BANK_RFI AND wp.JAM = te.JAM_EVENT
ORDER BY wp.PCT_ERR DESC
