import os, oracledb
from dotenv import load_dotenv

load_dotenv("config.env")
ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

tables = ['IPF_MESSAGE', 'IPF_TRANS_LOG', 'LQM_ADJUST_LOG', 'LQM_PARAMETERS',
          'LQM_POSITION_BALANCE', 'LQM_POSITION_DATA', 'LQM_POSITION_STATE']

print("NRT_ADMIN Database Summary:")
print("=" * 60)
for t in tables:
    oc.execute(f"SELECT COUNT(*) FROM {t}")
    cnt = oc.fetchone()[0]
    print(f"{t:<30} {cnt:>8,} rows")

oc.close()
ora.close()
