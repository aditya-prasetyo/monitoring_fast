-- ============================================================
-- DDL: grafana_db - All Tables
-- DDL: opda      - Source Tables (UC01)
-- Generated: 2026-06-11
-- ============================================================
-- Use Case mapping:
--   UC01 - Transaksi vs Unexpected Error per 30 Menit (Harian)
--   UC02 - Peserta BIC yang Unexpected Error Melebihi Threshold
--   UC03 - Status Likuiditas Peserta (Amber / Red)
--   UC04 - Kenaikan Nominal Transaksi vs Rata-rata 30 Hari
--   UC05 - Kenaikan Reject U258 vs Rata-rata 30 Hari
-- ============================================================

--  UC07 (lookup nama peserta)
-- Source: Oracle IPF_NRT / input manual
CREATE TABLE dbo.[DATA_PESERTA] (
    [nama_peserta]      varchar(200)  NOT NULL,
    [bic_cod]           varchar(20)   NOT NULL,
    [jenis_kepesertaan] varchar(100)  NULL,
    [konf_infra]        varchar(100)  NULL,
    [pic_bifast]        varchar(200)  NULL,
    [pejabat_berwenang] varchar(200)  NULL
);

--  UC04, UC05
-- ETL target dari Oracle IPF_TRANS_LOG (incremental per 15 menit)
-- UC04 : kenaikan nominal transaksi (SUM D_AMOUNT) vs avg 30 hari
-- UC05 : kenaikan reject U258 (SUM D_AMOUNT) vs avg 30 hari
CREATE TABLE dbo.[IPF_TRANS_LOG_MONIT] (
    [BANK_ID]            varchar(500)  NULL,
    [LOG_TIMESTAMP]      datetime2     NULL,
    [STATUS_REASON_CODE] varchar(500)  NULL,
    [D_AMOUNT]           numeric(18,2) NULL
);

-- UC03 (threshold amber/red per position)
-- ETL target dari Oracle LQM_PARAMETERS (incremental per 15 menit)
CREATE TABLE dbo.[LQM_PARAMETERS_MONIT] (
    [POSITION_ID]       varchar(100)  NULL,
    [D_THRESHOLD_AMBER] decimal(24,2) NULL,
    [D_THRESHOLD_RED]   decimal(24,2) NULL,
    [LAST_MODIFIED]     datetime2     NULL
);

-- UC03 (output agregasi status likuiditas per peserta)
-- Di-upsert oleh Pentaho dari join LQM_POSITION_DATA + STATE + BALANCE + PARAMETERS
CREATE TABLE dbo.[LQM_PARTICIPANT_STATUS_MONIT] (
    [BANK_ID]            varchar(50)   NOT NULL,
    [POSITION_STATE]     varchar(50)   NOT NULL,
    [START_TIME_STATUS]  datetime2     NULL,
    [MINIMUM_BALANCE_RP] decimal(18,2) NULL,
    [CURRENT_BALANCE_RP] decimal(18,2) NULL
);

-- UC03 (staging balance sebelum ETL ke MONIT)
-- ETL target dari Oracle LQM_POSITION_BALANCE
CREATE TABLE dbo.[LQM_POSITION_BALANCE] (
    [POSITION_ID]           varchar(100) NULL,
    [D_AVAILABLE_LIQUIDITY] float        NULL,
    [LAST_MODIFIED]         datetime2    NULL
);

-- UC03 (ETL target balance likuiditas per position, incremental)
CREATE TABLE dbo.[LQM_POSITION_BALANCE_MONIT] (
    [POSITION_ID]           varchar(100) NULL,
    [D_AVAILABLE_LIQUIDITY] float        NULL,
    [LAST_MODIFIED]         datetime2    NULL
);

-- UC03 (mapping position_id ke bank_id dan settle_bank_id)
-- ETL target dari Oracle LQM_POSITION_DATA (incremental per 15 menit)
CREATE TABLE dbo.[LQM_POSITION_DATA_MONIT] (
    [POSITION_ID]    varchar(100) NULL,
    [BANK_ID]        varchar(50)  NULL,
    [LAST_MODIFIED]  datetime2    NULL,
    [SETTLE_BANK_ID] varchar(50)  NULL
);

-- UC03 (state posisi likuiditas: NORMAL / AMBER / RED)
-- ETL target dari Oracle LQM_POSITION_STATE (incremental per 15 menit)
CREATE TABLE dbo.[LQM_POSITION_STATE_MONIT] (
    [POSITION_ID]    varchar(100) NULL,
    [POSITION_STATE] varchar(50)  NULL,
    [LAST_MODIFIED]  datetime2    NULL
);

-- UC04, UC05 (referensi kode status)
-- Digunakan sebagai filter dinamis pengganti hardcoded U-codes
-- STATUS_CATEGORY = 'UNEXPECTED_ISSUE' → kode unexpected error
-- STATUS_TYPE     = 'REASON_CODE'      → semua reason code transaksi
-- STATUS_TYPE     = 'REJECT_CODE'      → kode reject payment
CREATE TABLE dbo.[T_MASTER_STATUS] (
    [STATUS_CODE]     nvarchar(MAX) NULL,
    [STATUS_DESC]     nvarchar(MAX) NULL,
    [STATUS_OTHER]    nvarchar(MAX) NULL,
    [STATUS_TYPE]     nvarchar(MAX) NULL,
    [STATUS_CATEGORY] nvarchar(MAX) NULL
);


-- ============================================================
-- Source Tables: opda (MSSQL)
-- ============================================================

-- UC01 (data historis H-29 s.d H-1, agregasi per hari per status code)
-- Semua kolom bertipe nvarchar(MAX) — cast saat query
CREATE TABLE opda.dbo.[T_TRN_DET_DAILY] (
    [LOG_DATE]           nvarchar(MAX) NULL,  -- format: YYYY-MM-DD
    [LOG_TIME]           nvarchar(MAX) NULL,  -- format: HH (jam)
    [BANK_OFI]           nvarchar(MAX) NULL,
    [BANK_RFI]           nvarchar(MAX) NULL,
    [PAYMENT_TYPE]       nvarchar(MAX) NULL,
    [STATUS_REASON_CODE] nvarchar(MAX) NULL,
    [TOTAL]              nvarchar(MAX) NULL,  -- jumlah transaksi, cast ke BIGINT
    [AMOUNT]             nvarchar(MAX) NULL   -- nominal transaksi
);

-- UC01 (data live H+0, agregasi per jam per status code)
-- Tidak ada kolom LOG_DATE — selalu current day
CREATE TABLE opda.dbo.[T_TRN_LOG_DAILY] (
    [LOG_TIME]           nvarchar(MAX) NULL,  -- format: HH (jam)
    [BANK_OFI]           nvarchar(MAX) NULL,
    [BANK_RFI]           nvarchar(MAX) NULL,
    [PAYMENT_TYPE]       nvarchar(MAX) NULL,
    [STATUS_REASON_CODE] nvarchar(MAX) NULL,
    [TOTAL]              nvarchar(MAX) NULL,  -- jumlah transaksi, cast ke BIGINT
    [AMOUNT]             nvarchar(MAX) NULL   -- nominal transaksi
);
