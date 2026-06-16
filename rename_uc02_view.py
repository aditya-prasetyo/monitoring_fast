import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!', database='grafana_db', tds_version='7.4')
cur = conn.cursor()

cur.execute("DROP VIEW IF EXISTS dbo.V_UC02_BIC_ERROR_15MIN")
conn.commit()
print("Dropped V_UC02_BIC_ERROR_15MIN")

sql = """
CREATE VIEW dbo.V_UC02_BIC_ERROR AS
WITH TAGGED AS (
    SELECT
        t.BANK_ID,
        t.LOG_TIMESTAMP,
        CASE WHEN m.STATUS_CODE IS NOT NULL THEN 1 ELSE 0 END AS IS_UNEXPECTED
    FROM IPF_TRANS_LOG_MONIT t
    LEFT JOIN T_MASTER_STATUS m
           ON t.STATUS_REASON_CODE = m.STATUS_CODE
          AND m.STATUS_CATEGORY    = 'UNEXPECTED_ISSUE'
    WHERE CAST(t.LOG_TIMESTAMP AS DATE) = (SELECT MAX(CAST(LOG_TIMESTAMP AS DATE)) FROM IPF_TRANS_LOG_MONIT)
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
    )
"""

cur.execute(sql)
conn.commit()
print("Created V_UC02_BIC_ERROR")

cur.execute("""
    SELECT TOP 5
        ROW_NUMBER() OVER (ORDER BY TIME_EVENT DESC) AS NO,
        BIC, TIME_EVENT, PCT_UNEXPECTED_ERR, VOL_UNEXPECTED_ERR
    FROM V_UC02_BIC_ERROR
    WHERE VOL_UNEXPECTED_ERR > 10
      AND TIME_BUCKET = (SELECT MAX(TIME_BUCKET) FROM V_UC02_BIC_ERROR WHERE VOL_UNEXPECTED_ERR > 10)
    ORDER BY VOL_UNEXPECTED_ERR DESC
""")
rows = cur.fetchall()
cols = [d[0] for d in cur.description]
print('  ' + '  '.join(f'{c:<22}' for c in cols))
print('  ' + '-' * 110)
for r in rows:
    print('  ' + '  '.join(f'{str(v):<22}' for v in r))
conn.close()
