import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

sql = """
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
WHERE POSITION_STATE IN ('R', 'A', 'G')
"""

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!', database='grafana_db', tds_version='7.4')
cur = conn.cursor()
cur.execute(sql)
conn.commit()
print("View updated.")

cur.execute("SELECT TOP 3 NO, BIC, STATUS, MINIMUM_BALANCE_RP, CURRENT_BALANCE_LIQUIDITY_RP FROM V_UC04_LIKUIDITAS")
rows = cur.fetchall()
cols = [d[0] for d in cur.description]
print('  '.join(f'{c:<30}' for c in cols))
print('-' * 120)
for r in rows:
    print('  '.join(f'{str(v):<30}' for v in r))
conn.close()
