import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!',
                       database='grafana_db', tds_version='7.4')
cur = conn.cursor()

# ---------------------------------------------------------------
# 1. Buat tabel T_TRX_5MIN_AGG
# ---------------------------------------------------------------
print('Creating T_TRX_5MIN_AGG...')
cur.execute("""
IF OBJECT_ID('dbo.T_TRX_5MIN_AGG') IS NULL
CREATE TABLE dbo.T_TRX_5MIN_AGG (
    BANK_ID            NVARCHAR(20)   NOT NULL,
    BUCKET_DT          DATETIME2      NOT NULL,
    STATUS_REASON_CODE VARCHAR(20)    NOT NULL,
    TOTAL_TRX          INT            NOT NULL,
    TOTAL_NOMINAL      DECIMAL(20,2)  NOT NULL,
    SRC_LAST_MODIFIED   DATETIME2      NOT NULL,
    CONSTRAINT PK_TRX_5MIN PRIMARY KEY (BANK_ID, BUCKET_DT, STATUS_REASON_CODE)
)
""")
conn.commit()
print('  T_TRX_5MIN_AGG OK')

# ---------------------------------------------------------------
# 2. Buat SP_REFRESH_TRX_5MIN
#    MERGE dari IPF_TRANS_LOG_MONIT, filter LAST_MODIFIED hari ini
#    WHEN NOT MATCHED BY SOURCE -> DELETE (bersihkan data kemarin)
# ---------------------------------------------------------------
print('Creating SP_REFRESH_TRX_5MIN...')
cur.execute("""
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_TRX_5MIN
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @TODAY_START DATETIME = CAST(CAST(GETDATE() AS DATE) AS DATETIME);
    DECLARE @TODAY_END   DATETIME = DATEADD(DAY, 1, @TODAY_START);

    MERGE dbo.T_TRX_5MIN_AGG AS tgt
    USING (
        SELECT
            BANK_ID,
            DATEADD(MINUTE,
                (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
                DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP),
                DATEADD(MILLISECOND, -DATEPART(MILLISECOND, LOG_TIMESTAMP), LOG_TIMESTAMP))
            )                                AS BUCKET_DT,
            TRIM(STATUS_REASON_CODE)         AS STATUS_REASON_CODE,
            COUNT(*)                         AS TOTAL_TRX,
            SUM(D_AMOUNT)                    AS TOTAL_NOMINAL
        FROM dbo.IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @TODAY_START
          AND LAST_MODIFIED <  @TODAY_END
        GROUP BY
            BANK_ID,
            DATEADD(MINUTE,
                (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
                DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP),
                DATEADD(MILLISECOND, -DATEPART(MILLISECOND, LOG_TIMESTAMP), LOG_TIMESTAMP))
            ),
            TRIM(STATUS_REASON_CODE)
    ) AS src
    ON  tgt.BANK_ID            = src.BANK_ID
    AND tgt.BUCKET_DT          = src.BUCKET_DT
    AND tgt.STATUS_REASON_CODE = src.STATUS_REASON_CODE
    WHEN MATCHED THEN
        UPDATE SET
            tgt.TOTAL_TRX     = src.TOTAL_TRX,
            tgt.TOTAL_NOMINAL = src.TOTAL_NOMINAL,
            tgt.SRC_LAST_MODIFIED  = GETDATE()
    WHEN NOT MATCHED BY TARGET THEN
        INSERT (BANK_ID, BUCKET_DT, STATUS_REASON_CODE, TOTAL_TRX, TOTAL_NOMINAL, SRC_LAST_MODIFIED)
        VALUES (src.BANK_ID, src.BUCKET_DT, src.STATUS_REASON_CODE, src.TOTAL_TRX, src.TOTAL_NOMINAL, GETDATE())
    WHEN NOT MATCHED BY SOURCE THEN
        DELETE;
END
""")
conn.commit()
print('  SP_REFRESH_TRX_5MIN OK')

# ---------------------------------------------------------------
# 3. Test run SP dengan data yang ada (pakai tanggal dari data)
# ---------------------------------------------------------------
print('Test run SP (simulate with 2026-05-04 data)...')

# Karena data saat ini bukan hari ini, kita simulasi langsung query aggregate-nya
cur.execute("""
SELECT TOP 30
    BANK_ID,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP),
        DATEADD(MILLISECOND, -DATEPART(MILLISECOND, LOG_TIMESTAMP), LOG_TIMESTAMP))
    )                            AS BUCKET_DT,
    TRIM(STATUS_REASON_CODE)     AS STATUS_REASON_CODE,
    COUNT(*)                     AS TOTAL_TRX,
    CAST(SUM(D_AMOUNT) AS BIGINT) AS TOTAL_NOMINAL
FROM dbo.IPF_TRANS_LOG_MONIT
WHERE LAST_MODIFIED >= CAST('2026-05-04' AS DATETIME)
  AND LAST_MODIFIED <  CAST('2026-05-05' AS DATETIME)
GROUP BY
    BANK_ID,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP),
        DATEADD(MILLISECOND, -DATEPART(MILLISECOND, LOG_TIMESTAMP), LOG_TIMESTAMP))
    ),
    TRIM(STATUS_REASON_CODE)
ORDER BY BANK_ID, BUCKET_DT
""")
rows = cur.fetchall()
cols = [d[0] for d in cur.description]
print()
print('  ' + '  '.join(f'{c:<22}' for c in cols))
print('  ' + '-' * 112)
for r in rows:
    print('  ' + '  '.join(f'{str(v):<22}' for v in r))
print(f'  ({len(rows)} rows shown)')

conn.close()
print()
print('Done.')
