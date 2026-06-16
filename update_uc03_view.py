import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

sql = """
CREATE OR ALTER VIEW dbo.V_UC03_LIKUIDITAS AS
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
    CURRENT_BALANCE_RP
FROM LQM_PARTICIPANT_STATUS_MONIT
WHERE POSITION_STATE IN ('R', 'A', 'G')
"""

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!', database='grafana_db', tds_version='7.4')
cur = conn.cursor()
cur.execute(sql)
conn.commit()
print('View updated.')

cur.execute("SELECT STATUS, COUNT(*) AS CNT FROM V_UC03_LIKUIDITAS GROUP BY STATUS ORDER BY MIN(CASE STATUS WHEN 'RED' THEN 1 WHEN 'AMBER' THEN 2 WHEN 'GREEN' THEN 3 END)")
for r in cur.fetchall():
    print(f'  {r[0]}: {r[1]} peserta')
conn.close()
