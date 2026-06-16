-- ============================================================
-- AGG TABLES: unified pre-aggregated tables untuk UC05 & UC06
-- Created: 2026-06-11
-- ============================================================
-- STATUS_CODE dimension:
--   'ALL'  -> UC05 (semua transaksi)
--   'U258' -> UC06 (reject U258)
--   tambah UC baru: cukup tambah view, tidak perlu tabel baru
-- ============================================================

-- Today aggregation (refresh every 5 min via SP_REFRESH_NOMINAL_TODAY)
CREATE TABLE dbo.T_NOMINAL_TODAY_AGG (
    BANK_ID          NVARCHAR(20)    NOT NULL,
    BUCKET_HOUR      INT             NOT NULL,
    BUCKET_MINUTE    INT             NOT NULL,
    STATUS_CODE      VARCHAR(10)     NOT NULL,
    START_TIME       VARCHAR(5)      NOT NULL,
    END_TIME         VARCHAR(5)      NOT NULL,
    CURRENT_NOMINAL  DECIMAL(20,2)   NOT NULL,
    LAST_UPDATED     DATETIME        NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_NOMINAL_TODAY PRIMARY KEY (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE)
);

-- 30-day historical avg (refresh once daily via SP_REFRESH_NOMINAL_HIST)
CREATE TABLE dbo.T_NOMINAL_HIST_AGG (
    BANK_ID          NVARCHAR(20)    NOT NULL,
    BUCKET_HOUR      INT             NOT NULL,
    BUCKET_MINUTE    INT             NOT NULL,
    STATUS_CODE      VARCHAR(10)     NOT NULL,
    AVG_NOMINAL_30D  DECIMAL(20,2)   NOT NULL,
    LAST_UPDATED     DATETIME        NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_NOMINAL_HIST PRIMARY KEY (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE)
);
