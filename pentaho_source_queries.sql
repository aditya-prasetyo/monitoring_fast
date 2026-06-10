-- ============================================================================
-- PENTAHO ETL - SOURCE QUERIES (MINIMAL COLUMNS ONLY)
-- ============================================================================

-- ─── UC01: Transaksi vs Unexpected Error per 30 Menit ────────────────────
-- Source: IPF_MESSAGE | Kolom: LOG_TIMESTAMP, MESSAGE_TYPE
SELECT
    LOG_TIMESTAMP,
    MESSAGE_TYPE
FROM IPF_MESSAGE
WHERE LOG_TIMESTAMP >= TRUNC(SYSDATE) - 30
ORDER BY LOG_TIMESTAMP DESC;


-- ─── UC02: Peserta Unexpected Error Melebihi Threshold ───────────────────
-- Source: IPF_TRANS_LOG | Kolom: BANK_ID, LOG_TIMESTAMP, STATUS_REASON_CODE
-- Error condition: STATUS_REASON_CODE IN (U-codes list)
-- Output: NO, BIC_PARTICIPANT, TIME_EVENT, PCT_UNEXPECTED_ERROR, VOLUME_UNEXPECTED_ERROR
-- Rule: unique per BIC (last error), tampil 5 baris (rolling jika lebih)
WITH SUMMARY_PER_BIC AS (
    SELECT
        BANK_ID,
        MAX(CASE WHEN STATUS_REASON_CODE IN (
                        'U173','U170','U993','U258','U901',
                        'U900','U902','U172','U904','U908',
                        'U912','U314','U171'
                     ) THEN LOG_TIMESTAMP END)                                    AS TIME_EVENT,
        COUNT(*)                                                                  AS TOTAL_TRX,
        COUNT(CASE WHEN STATUS_REASON_CODE IN (
                        'U173','U170','U993','U258','U901',
                        'U900','U902','U172','U904','U908',
                        'U912','U314','U171'
                     ) THEN 1 END)                                                AS VOLUME_UNEXPECTED_ERROR
    FROM IPF_TRANS_LOG
    WHERE TRUNC(LOG_TIMESTAMP) = TRUNC(SYSDATE)
    GROUP BY BANK_ID
),
FILTERED AS (
    SELECT
        BANK_ID                                                                   AS BIC_PARTICIPANT,
        TO_CHAR(TIME_EVENT, 'HH24:MI:SS')                                        AS TIME_EVENT,
        ROUND(VOLUME_UNEXPECTED_ERROR * 100.0 / TOTAL_TRX, 2)                   AS PCT_UNEXPECTED_ERROR,
        VOLUME_UNEXPECTED_ERROR
    FROM SUMMARY_PER_BIC
    WHERE VOLUME_UNEXPECTED_ERROR > :threshold_trx
    ORDER BY TIME_EVENT DESC
    FETCH FIRST 5 ROWS ONLY
)
SELECT
    ROWNUM              AS NO,
    BIC_PARTICIPANT,
    TIME_EVENT,
    PCT_UNEXPECTED_ERROR,
    VOLUME_UNEXPECTED_ERROR
FROM FILTERED;
