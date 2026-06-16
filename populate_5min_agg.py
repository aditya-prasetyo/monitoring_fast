import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!',
                       database='grafana_db', tds_version='7.4')
cur = conn.cursor()

print('Populating T_TRX_5MIN_AGG from 2026-05-04...')
cur.execute('TRUNCATE TABLE dbo.T_TRX_5MIN_AGG')
cur.execute("""
INSERT INTO dbo.T_TRX_5MIN_AGG
    (BANK_ID, BUCKET_DT, STATUS_REASON_CODE, TOTAL_TRX, TOTAL_NOMINAL, SRC_LAST_MODIFIED)
SELECT
    BANK_ID,
    DATEADD(MINUTE,
        (DATEPART(MINUTE, LOG_TIMESTAMP) / 5) * 5 - DATEPART(MINUTE, LOG_TIMESTAMP),
        DATEADD(SECOND, -DATEPART(SECOND, LOG_TIMESTAMP),
        DATEADD(MILLISECOND, -DATEPART(MILLISECOND, LOG_TIMESTAMP), LOG_TIMESTAMP))
    )                            AS BUCKET_DT,
    TRIM(STATUS_REASON_CODE)     AS STATUS_REASON_CODE,
    COUNT(*)                     AS TOTAL_TRX,
    SUM(D_AMOUNT)                AS TOTAL_NOMINAL,
    MAX(LAST_MODIFIED)           AS SRC_LAST_MODIFIED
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
""")
conn.commit()

cur.execute('SELECT COUNT(*) FROM T_TRX_5MIN_AGG')
print(f'  Rows inserted: {cur.fetchone()[0]}')

print()
print('Sample output:')
cur.execute("""
SELECT TOP 20
    BANK_ID, BUCKET_DT, STATUS_REASON_CODE, TOTAL_TRX,
    CAST(TOTAL_NOMINAL AS BIGINT) AS TOTAL_NOMINAL,
    SRC_LAST_MODIFIED
FROM T_TRX_5MIN_AGG
ORDER BY BUCKET_DT, BANK_ID, STATUS_REASON_CODE
""")
rows = cur.fetchall()
cols = [d[0] for d in cur.description]
print('  '.join(f'{c:<22}' for c in cols))
print('-' * 112)
for r in rows:
    print('  '.join(f'{str(v):<22}' for v in r))

conn.close()
