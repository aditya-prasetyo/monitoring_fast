-- ============================================================
-- DATABASE : opda
-- SCOPE     : UC02
-- SOURCE    : dbo.T_TRN_LOG_DAILY (hari ini)
--             JOIN grafana_db.dbo.T_MASTER_STATUS (same server)
-- Created   : 2026-06-11
-- ============================================================
-- Catatan: view dibuat di opda karena source table ada di opda.
-- T_MASTER_STATUS ada di grafana_db (server sama), cross-db
-- reference diperbolehkan karena 1 instance SQL Server.
-- Grafana datasource harus konek sebagai user yang punya akses
-- ke kedua database (gunakan SA atau user dengan izin cross-db).
-- ============================================================


-- ------------------------------------------------------------
-- UC02: Total Transaksi vs Unexpected Error per Jam (H+0)
-- Source  : dbo.T_TRN_LOG_DAILY
--           JOIN grafana_db.dbo.T_MASTER_STATUS
-- Kolom   : JAM, TOTAL_TRX, TOTAL_ERR
--   TOTAL_TRX : total semua transaksi per jam
--   TOTAL_ERR : total transaksi dengan status UNEXPECTED_ISSUE
--
-- Grafana panel  : Bar chart, X-axis = JAM
-- Grafana query  :
--   SELECT JAM, TOTAL_TRX, TOTAL_ERR
--   FROM V_UC02_TRX_ERROR_PERJAM
--   ORDER BY JAM
--
-- Grafana variable : tidak ada (filter sudah di dalam view)
-- ------------------------------------------------------------
CREATE OR ALTER VIEW dbo.V_UC02_TRX_ERROR_PERJAM AS
SELECT
    v.JAM,
    SUM(v.TOTAL_TRX)                                                     AS TOTAL_TRX,
    SUM(CASE WHEN m.STATUS_CODE IS NOT NULL THEN v.TOTAL_TRX ELSE 0 END) AS TOTAL_ERR
FROM (
    SELECT
        TRIM(LOG_TIME)              AS JAM,
        TRIM(STATUS_REASON_CODE)    AS STATUS_REASON_CODE,
        SUM(CAST(TOTAL AS BIGINT))  AS TOTAL_TRX
    FROM dbo.T_TRN_LOG_DAILY
    GROUP BY TRIM(LOG_TIME), TRIM(STATUS_REASON_CODE)
) v
LEFT JOIN grafana_db.dbo.T_MASTER_STATUS m
       ON v.STATUS_REASON_CODE = m.STATUS_CODE
      AND m.STATUS_CATEGORY    = 'UNEXPECTED_ISSUE'
GROUP BY v.JAM;
