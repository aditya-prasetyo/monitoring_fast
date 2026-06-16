import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

conn = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!', database='grafana_db', tds_version='7.4')
cur = conn.cursor()

def show(name, sql, note=''):
    print(f'\n{"="*72}')
    print(f'  {name}')
    if note: print(f'  {note}')
    print(f'{"="*72}')
    cur.execute(sql)
    rows = cur.fetchall()
    if not rows:
        print('  (no rows)'); return
    cols = [d[0] for d in cur.description]
    W = 18
    print('  ' + '  '.join(f'{c[:W]:<{W}}' for c in cols))
    print('  ' + '-' * ((W+2) * len(cols)))
    for r in rows:
        print('  ' + '  '.join(f'{str(v)[:W]:<{W}}' for v in r))
    print(f'\n  Rows shown: {len(rows)}')

show("V_UC01_TRX_ERROR_HARIAN",
     "SELECT TOP 10 * FROM V_UC01_TRX_ERROR_HARIAN ORDER BY TGL DESC, TOTAL_TRX DESC",
     "UC01 | 30 hari terakhir, top 10 per status")

show("V_UC01_TRX_ERROR_PERJAM  [JAM=23]",
     "SELECT * FROM V_UC01_TRX_ERROR_PERJAM WHERE JAM='23' ORDER BY TOTAL_TRX DESC",
     "UC01 | H+0 per jam, contoh jam 23")

show("V_UC02_BIC_ERROR_15MIN  [threshold>10, bucket terakhir]",
     """SELECT TOP 10 BANK_ID, FORMAT(TIME_BUCKET,'HH:mm') TIME_BUCKET,
        TOTAL_TRX, FORMAT(LAST_ERROR_TIME,'HH:mm') LAST_ERROR,
        VOLUME_UNEXPECTED_ERROR AS VOL_ERR, PCT_UNEXPECTED_ERROR AS PCT_ERR
        FROM V_UC02_BIC_ERROR_15MIN
        WHERE VOLUME_UNEXPECTED_ERROR > 10
          AND TIME_BUCKET = (SELECT MAX(TIME_BUCKET) FROM V_UC02_BIC_ERROR_15MIN WHERE VOLUME_UNEXPECTED_ERROR > 10)
        ORDER BY VOLUME_UNEXPECTED_ERROR DESC""",
     "UC02 | Grafana filter: threshold>10, tampil bucket terakhir")

show("V_UC03_LIKUIDITAS  [RED & AMBER saja]",
     "SELECT TOP 20 * FROM V_UC03_LIKUIDITAS WHERE STATUS IN ('RED','AMBER') ORDER BY NO",
     "UC03 | Peserta status RED dan AMBER")

show("V_UC04_KENAIKAN_NOMINAL  [bucket 23:45]",
     """SELECT TOP 10 BIC, START_TIME, END_TIME,
        CAST(AVG_NOMINAL_30D AS BIGINT) AS AVG_30D,
        CAST(CURRENT_NOMINAL AS BIGINT) AS NOMINAL_HARI_INI,
        PCT_INCREASE
        FROM V_UC04_KENAIKAN_NOMINAL
        WHERE BUCKET_HOUR=23 AND BUCKET_MINUTE=45
        ORDER BY PCT_INCREASE DESC""",
     "UC04 | Kenaikan nominal, contoh bucket 23:45")

show("V_UC05_KENAIKAN_REJECT_U258  [bucket 23:45]",
     """SELECT TOP 10 BIC, START_TIME, END_TIME,
        CAST(AVG_NOMINAL_30D AS BIGINT) AS AVG_30D,
        CAST(CURRENT_NOMINAL AS BIGINT) AS NOMINAL_HARI_INI,
        PCT_INCREASE
        FROM V_UC05_KENAIKAN_REJECT_U258
        WHERE BUCKET_HOUR=23 AND BUCKET_MINUTE=45
        ORDER BY PCT_INCREASE DESC""",
     "UC05 | Kenaikan reject U258, contoh bucket 23:45")

conn.close()
