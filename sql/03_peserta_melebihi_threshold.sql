-- Dashboard:
-- Data Peserta yang Unexpected Error Melebihi Threshold
--
-- Detail informasi:
-- Tabel peserta (BANK_RFI) yang error rate kumulatif harian
-- melampaui threshold persentase pada jam tertentu
-- Terdiri dari 5 baris, jika lebih dari 5 sistem akan
-- menampilkan tabel secara bergantian / rolling
--
-- Kolom output:
-- NO                   : Nomor urut (ranking % error tertinggi)
-- BIC_PARTICIPANT      : Kode BIC bank penerima (BANK_RFI)
-- TIME_EVENT           : Jam pertama saat threshold terlampaui
-- % UNEXPECTED ERROR   : Persentase error kumulatif saat time event
-- VOLUME_UNEXPECTED_ERR: Jumlah transaksi unexpected error kumulatif
--
-- Parameter:
-- @THRESHOLD_PCT : Threshold persentase unexpected error (default 5%)
-- @THRESHOLD_VOL : Minimum volume transaksi peserta (default 1000)
-- Waktu update berkala dashboard (mm:ss)

DECLARE @THRESHOLD_PCT DECIMAL(5,2) = 5.0
DECLARE @THRESHOLD_VOL INT          = 1000

;WITH HOURLY AS (
    SELECT
        CAST(LOG_TIME AS INT)                       AS JAM,
        BANK_RFI,
        SUM(TOTAL)                                  AS TRX_JAM,
        SUM(CASE WHEN TRIM(STATUS_REASON_CODE) IN (
            'U173','U170','U993','U258','U901','U900',
            'U902','U172','U904','U908','U912','U314','U171'
        ) THEN TOTAL ELSE 0 END)                    AS ERR_JAM
    FROM dbo.T_TRN_LOG_DAILY
    WHERE PAYMENT_TYPE IN (10, 110, 510)
      AND BANK_RFI IS NOT NULL
    GROUP BY CAST(LOG_TIME AS INT), BANK_RFI
),
CUMULATIVE AS (
    SELECT
        JAM,
        BANK_RFI,
        SUM(TRX_JAM) OVER (PARTITION BY BANK_RFI ORDER BY JAM
                           ROWS UNBOUNDED PRECEDING)    AS CUM_TRX,
        SUM(ERR_JAM) OVER (PARTITION BY BANK_RFI ORDER BY JAM
                           ROWS UNBOUNDED PRECEDING)    AS CUM_ERR
    FROM HOURLY
),
WITH_PCT AS (
    SELECT
        JAM,
        BANK_RFI,
        CUM_TRX,
        CUM_ERR,
        CAST(CUM_ERR * 100.0 / NULLIF(CUM_TRX, 0)
             AS DECIMAL(5,2))                           AS PCT_ERR
    FROM CUMULATIVE
),
TIME_EVENT AS (
    SELECT
        BANK_RFI,
        MIN(JAM)                                        AS JAM_EVENT
    FROM WITH_PCT
    WHERE PCT_ERR  > @THRESHOLD_PCT
      AND CUM_TRX >= @THRESHOLD_VOL
    GROUP BY BANK_RFI
)
SELECT
    ROW_NUMBER() OVER (ORDER BY wp.PCT_ERR DESC)        AS NO,
    wp.BANK_RFI                                         AS BIC_PARTICIPANT,
    RIGHT('0' + CAST(te.JAM_EVENT AS VARCHAR), 2)
        + ':00'                                         AS TIME_EVENT,
    wp.PCT_ERR                                          AS [% UNEXPECTED ERROR],
    wp.CUM_ERR                                          AS VOLUME_UNEXPECTED_ERR
FROM WITH_PCT   wp
INNER JOIN TIME_EVENT te
        ON wp.BANK_RFI = te.BANK_RFI
       AND wp.JAM      = te.JAM_EVENT
ORDER BY wp.PCT_ERR DESC
