import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!',
                       database='grafana_db', tds_version='7.4')
cur = conn.cursor()

# ---------------------------------------------------------------
# 1. SP_REFRESH_NOMINAL_TODAY  (15 menit -> 5 menit)
# ---------------------------------------------------------------
print('Updating SP_REFRESH_NOMINAL_TODAY (5-min bucket)...')
cur.execute("""
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_NOMINAL_TODAY
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @TODAY_START DATETIME = CAST(CAST(GETDATE() AS DATE) AS DATETIME);
    DECLARE @TODAY_END   DATETIME = DATEADD(DAY, 1, @TODAY_START);

    MERGE dbo.T_NOMINAL_TODAY_AGG AS tgt
    USING (
        SELECT
            'ALL'                                                 AS STATUS_CODE,
            BANK_ID,
            DATEPART(HOUR, LOG_TIMESTAMP)                         AS BUCKET_HOUR,
            (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5            AS BUCKET_MINUTE,
            RIGHT('0' + CAST(DATEPART(HOUR, LOG_TIMESTAMP) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST((DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 AS VARCHAR), 2)   AS START_TIME,
            RIGHT('0' + CAST(((DATEPART(HOUR, LOG_TIMESTAMP) * 60 + (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 + 5) / 60) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST(((DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 + 5) % 60 AS VARCHAR), 2)   AS END_TIME,
            SUM(D_AMOUNT)                                         AS CURRENT_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @TODAY_START
          AND LAST_MODIFIED <  @TODAY_END
        GROUP BY BANK_ID,
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5

        UNION ALL

        SELECT
            'U258'                                                AS STATUS_CODE,
            BANK_ID,
            DATEPART(HOUR, LOG_TIMESTAMP)                         AS BUCKET_HOUR,
            (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5            AS BUCKET_MINUTE,
            RIGHT('0' + CAST(DATEPART(HOUR, LOG_TIMESTAMP) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST((DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 AS VARCHAR), 2)   AS START_TIME,
            RIGHT('0' + CAST(((DATEPART(HOUR, LOG_TIMESTAMP) * 60 + (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 + 5) / 60) AS VARCHAR), 2) + ':'
            + RIGHT('0' + CAST(((DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 + 5) % 60 AS VARCHAR), 2)   AS END_TIME,
            SUM(D_AMOUNT)                                         AS CURRENT_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @TODAY_START
          AND LAST_MODIFIED <  @TODAY_END
          AND STATUS_REASON_CODE = 'U258'
        GROUP BY BANK_ID,
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5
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
END
""")
conn.commit()
print('  OK')

# ---------------------------------------------------------------
# 2. SP_REFRESH_NOMINAL_HIST  (15 menit -> 5 menit)
# ---------------------------------------------------------------
print('Updating SP_REFRESH_NOMINAL_HIST (5-min bucket)...')
cur.execute("""
CREATE OR ALTER PROCEDURE dbo.SP_REFRESH_NOMINAL_HIST
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @TODAY_START DATETIME = CAST(CAST(GETDATE() AS DATE) AS DATETIME);
    DECLARE @HIST_START  DATETIME = CAST(DATEADD(DAY, -30, CAST(GETDATE() AS DATE)) AS DATETIME);

    TRUNCATE TABLE dbo.T_NOMINAL_HIST_AGG;

    INSERT INTO dbo.T_NOMINAL_HIST_AGG (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, AVG_NOMINAL_30D, LAST_UPDATED)
    SELECT BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, 'ALL', AVG(DAILY_NOMINAL), GETDATE()
    FROM (
        SELECT BANK_ID,
               DATEPART(HOUR, LOG_TIMESTAMP)                   AS BUCKET_HOUR,
               (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5      AS BUCKET_MINUTE,
               CAST(LOG_TIMESTAMP AS DATE)                     AS LOG_DATE,
               SUM(D_AMOUNT)                                   AS DAILY_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @HIST_START
          AND LAST_MODIFIED <  @TODAY_START
        GROUP BY BANK_ID,
                 CAST(LOG_TIMESTAMP AS DATE),
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5
    ) X
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE;

    INSERT INTO dbo.T_NOMINAL_HIST_AGG (BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, STATUS_CODE, AVG_NOMINAL_30D, LAST_UPDATED)
    SELECT BANK_ID, BUCKET_HOUR, BUCKET_MINUTE, 'U258', AVG(DAILY_NOMINAL), GETDATE()
    FROM (
        SELECT BANK_ID,
               DATEPART(HOUR, LOG_TIMESTAMP)                   AS BUCKET_HOUR,
               (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5      AS BUCKET_MINUTE,
               CAST(LOG_TIMESTAMP AS DATE)                     AS LOG_DATE,
               SUM(D_AMOUNT)                                   AS DAILY_NOMINAL
        FROM IPF_TRANS_LOG_MONIT
        WHERE LAST_MODIFIED >= @HIST_START
          AND LAST_MODIFIED <  @TODAY_START
          AND STATUS_REASON_CODE = 'U258'
        GROUP BY BANK_ID,
                 CAST(LOG_TIMESTAMP AS DATE),
                 DATEPART(HOUR, LOG_TIMESTAMP),
                 (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5
    ) X
    GROUP BY BANK_ID, BUCKET_HOUR, BUCKET_MINUTE;
END
""")
conn.commit()
print('  OK')

# ---------------------------------------------------------------
# 3. V_UC03_BIC_ERROR  (15 menit -> 5 menit, format dd-MM-yy HH:mm)
# ---------------------------------------------------------------
print('Updating V_UC03_BIC_ERROR (5-min bucket)...')
cur.execute("""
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
    BANK_ID                                                      AS BIC,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP), LOG_TIMESTAMP)
    )                                                            AS TIME_BUCKET,
    FORMAT(
        DATEADD(MINUTE,
            (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
            DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP), LOG_TIMESTAMP)
        ),
        'dd-MM-yy HH:mm'
    )                                                            AS TIME_BUCKET_LABEL,
    FORMAT(MAX(CASE WHEN IS_UNEXPECTED = 1 THEN LOG_TIMESTAMP END), 'HH:mm')
                                                                 AS TIME_EVENT,
    ROUND(SUM(IS_UNEXPECTED) * 100.0 / COUNT(*), 2)             AS PCT_UNEXPECTED_ERR,
    SUM(IS_UNEXPECTED)                                           AS VOL_UNEXPECTED_ERR
FROM TAGGED
GROUP BY
    BANK_ID,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP), LOG_TIMESTAMP)
    )
""")
conn.commit()
print('  OK')

# ---------------------------------------------------------------
# 4. Repopulate AGG tables dengan bucket 5 menit
# ---------------------------------------------------------------
print('Repopulating T_NOMINAL_HIST_AGG (5-min)...')
cur.execute('EXEC dbo.SP_REFRESH_NOMINAL_HIST')
conn.commit()
cur.execute('SELECT STATUS_CODE, COUNT(*) FROM T_NOMINAL_HIST_AGG GROUP BY STATUS_CODE')
for r in cur.fetchall():
    print(f'  HIST [{r[0]}]: {r[1]} rows')

print('Repopulating T_NOMINAL_TODAY_AGG (5-min)...')
cur.execute('EXEC dbo.SP_REFRESH_NOMINAL_TODAY')
conn.commit()
cur.execute('SELECT STATUS_CODE, COUNT(*) FROM T_NOMINAL_TODAY_AGG GROUP BY STATUS_CODE')
for r in cur.fetchall():
    print(f'  TODAY [{r[0]}]: {r[1]} rows')

# ---------------------------------------------------------------
# 5. Sample output UC05 (verifikasi bucket 5 menit)
# ---------------------------------------------------------------
print()
print('Sample V_UC05 (5-min bucket, top 5 by START_TIME DESC):')
cur.execute("""
SELECT TOP 5 BIC, START_TIME, END_TIME,
    CAST(AVG_NOMINAL_30D AS BIGINT) AS AVG_30D,
    CAST(CURRENT_NOMINAL AS BIGINT) AS CURRENT_NOMINAL,
    PCT_INCREASE
FROM V_UC05_KENAIKAN_NOMINAL
ORDER BY START_TIME DESC
""")
rows = cur.fetchall()
if rows:
    cols = [d[0] for d in cur.description]
    print('  '.join(f'{c:<18}' for c in cols))
    print('-' * 110)
    for r in rows:
        print('  '.join(f'{str(v):<18}' for v in r))
else:
    print('  (no data for today — SP will populate when ETL runs)')

conn.close()
print()
print('All done.')
