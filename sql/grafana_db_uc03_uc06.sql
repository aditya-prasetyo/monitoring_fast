-- ============================================================
-- DATABASE : grafana_db
-- SCOPE     : UC03, UC04, UC05, UC06
-- SOURCE    : IPF_TRANS_LOG_MONIT, LQM_PARTICIPANT_STATUS_MONIT,
--             T_MASTER_STATUS (semua dalam grafana_db)
-- Created   : 2026-06-11
-- Updated   : 2026-06-16 - filter IPF_TRANS_LOG_MONIT pakai LAST_MODIFIED
--                          (ada index + partisi di kolom ini) bukan LOG_TIMESTAMP
-- ============================================================
-- Arsitektur UC05 & UC06:
--   IPF_TRANS_LOG_MONIT
--       |
--       +-- SP_REFRESH_NOMINAL_TODAY (tiap 5 menit)
--       |       MERGE -> T_NOMINAL_TODAY_AGG (STATUS_CODE = 'ALL', 'U258')
--       |
--       +-- SP_REFRESH_NOMINAL_HIST  (tiap hari 00:05)
--               TRUNCATE+INSERT -> T_NOMINAL_HIST_AGG (STATUS_CODE = 'ALL', 'U258')
--
--   V_UC05 -> WHERE STATUS_CODE = 'ALL'  (JOIN T_NOMINAL_TODAY + T_NOMINAL_HIST)
--   V_UC06 -> WHERE STATUS_CODE = 'U258' (JOIN T_NOMINAL_TODAY + T_NOMINAL_HIST)
--
-- Menambah UC baru (misal UC07 untuk status lain):
--   1. Tambah UNION ALL di SP_REFRESH_NOMINAL_TODAY dengan STATUS_CODE baru
--   2. Tambah INSERT di SP_REFRESH_NOMINAL_HIST untuk STATUS_CODE baru
--   3. Buat view baru dengan WHERE t.STATUS_CODE = '<kode_baru>'
--   (tidak perlu buat tabel baru)
-- ============================================================
-- Penjadwalan SQL Server Agent:
--   Job 1: EXEC dbo.SP_REFRESH_NOMINAL_TODAY  -- setiap 5 menit
--   Job 2: EXEC dbo.SP_REFRESH_NOMINAL_HIST   -- setiap hari pukul 00:05
-- ============================================================


-- ============================================================
-- SECTION 1: PRE-AGGREGATED TABLES (UC05 & UC06)
-- ============================================================

-- ------------------------------------------------------------
-- T_NOMINAL_TODAY_AGG
-- Menyimpan agregasi nominal transaksi hari ini per 15-menit bucket
-- PK: (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE)
-- STATUS_CODE:
--   'ALL'  = semua transaksi (dipakai UC05)
--   'U258' = hanya reject U258 (dipakai UC06)
-- ------------------------------------------------------------
IF OBJECT_ID('dbo.T_NOMINAL_TODAY_AGG') IS NULL
CREATE TABLE dbo.T_NOMINAL_TODAY_AGG (
    BANK_ID          NVARCHAR(20)    NOT NULL,
    BUCKET_HOUR      INT             NOT NULL,
    BUCKET_MINUTE    INT             NOT NULL,
    STATUS_CODE      VARCHAR(10)     NOT NULL,
    START_TIME       VARCHAR(5)      NOT NULL,  -- format HH:mm
    END_TIME         VARCHAR(5)      NOT NULL,  -- format HH:mm, bucket terakhir = '24:00'
    CURRENT_NOMINAL  DECIMAL(20,2)   NOT NULL,
    LAST_UPDATED     DATETIME        NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_NOMINAL_TODAY PRIMARY KEY (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE)
);

-- ------------------------------------------------------------
-- T_NOMINAL_HIST_AGG
-- Menyimpan rata-rata nominal 30 hari terakhir per 15-menit bucket
-- PK: (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE)
-- Digunakan sebagai baseline perbandingan untuk deteksi lonjakan
-- ------------------------------------------------------------
IF OBJECT_ID('dbo.T_NOMINAL_HIST_AGG') IS NULL
CREATE TABLE dbo.T_NOMINAL_HIST_AGG (
    BANK_ID          NVARCHAR(20)    NOT NULL,
    BUCKET_HOUR      INT             NOT NULL,
    BUCKET_MINUTE    INT             NOT NULL,
    STATUS_CODE      VARCHAR(10)     NOT NULL,
    AVG_NOMINAL_30D  DECIMAL(20,2)   NOT NULL,
    LAST_UPDATED     DATETIME        NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_NOMINAL_HIST PRIMARY KEY (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE)
);


-- ============================================================
-- SECTION 2: STORED PROCEDURES
-- ============================================================

-- ------------------------------------------------------------
-- SP_REFRESH_NOMINAL_TODAY
-- Tujuan  : Memperbarui T_NOMINAL_TODAY_AGG dengan data hari ini
-- Strategi: MERGE (upsert) agar tidak ada gap saat refresh
--           WHEN NOT MATCHED BY SOURCE -> DELETE membersihkan data
--           hari sebelumnya saat tanggal berganti
-- Jadwal  : Setiap 5 menit via SQL Server Agent
-- Cakupan : STATUS_CODE 'ALL' (UC05) dan 'U258' (UC06) dalam
--           satu MERGE tunggal menggunakan UNION ALL
-- Filter  : LAST_MODIFIED (bukan LOG_TIMESTAMP) agar partition
--           elimination dan index seek bekerja optimal
-- ------------------------------------------------------------
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_NOMINAL_TODAY
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @TODAY_START DATETIME = CAST(CAST(GETDATE() AS DATE) AS DATETIME);
    DECLARE @TODAY_END   DATETIME = DATEADD(DAY, 1, @TODAY_START);

    MERGE dbo.T_NOMINAL_TODAY_AGG AS tgt
    USING (
        -- STATUS_CODE = 'ALL': agregasi semua transaksi (untuk UC05)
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
        WHERE LAST_MODIFIED >= @TODAY_START
          AND LAST_MODIFIED <  @TODAY_END
        GROUP BY BANK_ID,
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15

        UNION ALL

        -- STATUS_CODE = 'U258': agregasi reject U258 saja (untuk UC06)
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
        WHERE LAST_MODIFIED >= @TODAY_START
          AND LAST_MODIFIED <  @TODAY_END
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
-- Tujuan  : Memperbarui T_NOMINAL_HIST_AGG dengan rata-rata 30 hari
-- Strategi: TRUNCATE + INSERT (full refresh) karena window 30 hari
--           bergeser setiap hari sehingga hampir semua baris berubah
-- Jadwal  : Sekali sehari pukul 00:05 via SQL Server Agent
-- Window  : H-30 s/d H-1 (hari ini tidak termasuk)
-- Filter  : LAST_MODIFIED (bukan LOG_TIMESTAMP) agar partition
--           elimination dan index seek bekerja optimal
-- ------------------------------------------------------------
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_NOMINAL_HIST
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @TODAY_START DATETIME = CAST(CAST(GETDATE() AS DATE) AS DATETIME);
    DECLARE @HIST_START  DATETIME = CAST(DATEADD(DAY, -30, CAST(GETDATE() AS DATE)) AS DATETIME);

    TRUNCATE TABLE dbo.T_NOMINAL_HIST_AGG;

    -- STATUS_CODE = 'ALL': rata-rata semua transaksi (untuk UC05)
    INSERT INTO dbo.T_NOMINAL_HIST_AGG (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, AVG_NOMINAL_30D, LAST_UPDATED)
    SELECT BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, 'ALL', AVG(DAILY_NOMINAL), GETDATE()
    FROM (
        SELECT BANK_ID,
               DATEPART(HOUR, LOG_TIMESTAMP)                    AS BUCKET_HOUR,
               (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15     AS BUCKET_MINUTE,
               CAST(LOG_TIMESTAMP AS DATE)                      AS LOG_DATE,
               SUM(D_AMOUNT)                                    AS DAILY_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @HIST_START
          AND LAST_MODIFIED <  @TODAY_START
        GROUP BY BANK_ID,
                 CAST(LOG_TIMESTAMP AS DATE),
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15
    ) X
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE;

    -- STATUS_CODE = 'U258': rata-rata reject U258 saja (untuk UC06)
    INSERT INTO dbo.T_NOMINAL_HIST_AGG (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, AVG_NOMINAL_30D, LAST_UPDATED)
    SELECT BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, 'U258', AVG(DAILY_NOMINAL), GETDATE()
    FROM (
        SELECT BANK_ID,
               DATEPART(HOUR, LOG_TIMESTAMP)                    AS BUCKET_HOUR,
               (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15     AS BUCKET_MINUTE,
               CAST(LOG_TIMESTAMP AS DATE)                      AS LOG_DATE,
               SUM(D_AMOUNT)                                    AS DAILY_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @HIST_START
          AND LAST_MODIFIED <  @TODAY_START
          AND STATUS_REASON_CODE = 'U258'
        GROUP BY BANK_ID,
                 CAST(LOG_TIMESTAMP AS DATE),
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 15) * 15
    ) X
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE;
END;
GO


-- ============================================================
-- SECTION 3: VIEWS
-- ============================================================

-- ------------------------------------------------------------
-- UC03: BIC Melebihi Threshold Unexpected Error per 15 Menit
-- Source  : IPF_TRANS_LOG_MONIT + T_MASTER_STATUS
-- Kolom   : BIC, TIME_BUCKET, TIME_EVENT, PCT_UNEXPECTED_ERR,
--           VOL_UNEXPECTED_ERR
-- Logic   : LEFT JOIN T_MASTER_STATUS (STATUS_CATEGORY='UNEXPECTED_ISSUE')
--           untuk flag IS_UNEXPECTED (0/1) sebelum agregasi,
--           menghindari subquery dalam aggregate function
--
-- Grafana panel  : Table, refresh otomatis
-- Grafana query  :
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
--                   (tampilkan BIC dengan volume unexpected error > N)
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
    WHERE t.LAST_MODIFIED >= CAST(CAST(GETDATE() AS DATE) AS DATETIME)
      AND t.LAST_MODIFIED <  DATEADD(DAY, 1, CAST(CAST(GETDATE() AS DATE) AS DATETIME))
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
-- Source  : LQM_PARTICIPANT_STATUS_MONIT
-- Kolom   : NO, BIC, STATUS, START_TIME_STATUS,
--           MINIMUM_BALANCE_RP, CURRENT_BALANCE_LIQUIDITY_RP
-- Urutan  : RED > AMBER > GREEN, lalu per BANK_ID
--
-- Grafana panel  : Table
-- Grafana query  :
--   SELECT NO, BIC, STATUS, START_TIME_STATUS,
--          MINIMUM_BALANCE_RP, CURRENT_BALANCE_LIQUIDITY_RP
--   FROM V_UC04_LIKUIDITAS
--   ORDER BY NO
--
-- Grafana variable: tidak ada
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
-- UC05: Kenaikan Nominal Transaksi vs Rata-rata 30 Hari
-- Source  : T_NOMINAL_TODAY_AGG JOIN T_NOMINAL_HIST_AGG
--           WHERE STATUS_CODE = 'ALL'
-- Kolom   : BIC, BUCKET_HOUR, BUCKET_MINUTE, START_TIME, END_TIME,
--           AVG_NOMINAL_30D, CURRENT_NOMINAL, PCT_INCREASE
-- Refresh : Mengikuti SP_REFRESH_NOMINAL_TODAY (tiap 5 menit)
--
-- Grafana panel  : Table, sorted by PCT_INCREASE DESC
-- Grafana query  :
--   SELECT TOP 10
--       ROW_NUMBER() OVER (ORDER BY PCT_INCREASE DESC) AS NO,
--       BIC, START_TIME, END_TIME, AVG_NOMINAL_30D, CURRENT_NOMINAL, PCT_INCREASE
--   FROM V_UC05_KENAIKAN_NOMINAL
--   WHERE START_TIME  = '${start_time}'
--     AND PCT_INCREASE > ${threshold_pct}
--   ORDER BY PCT_INCREASE DESC
--
-- Grafana variable:
--   start_time   : Query type
--                  SELECT DISTINCT START_TIME FROM V_UC05_KENAIKAN_NOMINAL
--                  ORDER BY START_TIME DESC
--   threshold_pct: Text box, default = 15
--                  (tampilkan BIC dengan kenaikan nominal > N%)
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
-- UC06: Kenaikan Reject U258 vs Rata-rata 30 Hari
-- Source  : T_NOMINAL_TODAY_AGG JOIN T_NOMINAL_HIST_AGG
--           WHERE STATUS_CODE = 'U258'
-- Kolom   : sama dengan UC05
-- Refresh : Mengikuti SP_REFRESH_NOMINAL_TODAY (tiap 5 menit)
--
-- Grafana panel  : Table, sorted by PCT_INCREASE DESC
-- Grafana query  :
--   SELECT TOP 10
--       ROW_NUMBER() OVER (ORDER BY PCT_INCREASE DESC) AS NO,
--       BIC, START_TIME, END_TIME, AVG_NOMINAL_30D, CURRENT_NOMINAL, PCT_INCREASE
--   FROM V_UC06_KENAIKAN_REJECT_U258
--   WHERE START_TIME  = '${start_time}'
--     AND PCT_INCREASE > ${threshold_pct}
--   ORDER BY PCT_INCREASE DESC
--
-- Grafana variable:
--   start_time   : Query type
--                  SELECT DISTINCT START_TIME FROM V_UC06_KENAIKAN_REJECT_U258
--                  ORDER BY START_TIME DESC
--   threshold_pct: Text box, default = 15
--                  (bisa di-share dengan panel UC05 jika 1 dashboard)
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
