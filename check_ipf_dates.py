import os, oracledb
from dotenv import load_dotenv

load_dotenv("config.env")
ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

oc.execute("SELECT MIN(LOG_TIMESTAMP), MAX(LOG_TIMESTAMP), COUNT(*) FROM IPF_TRANS_LOG")
min_dt, max_dt, cnt = oc.fetchone()
print(f"IPF_TRANS_LOG:")
print(f"  Min date: {min_dt}")
print(f"  Max date: {max_dt}")
print(f"  Rows: {cnt}")

oc.execute("SELECT MIN(LOG_TIMESTAMP), MAX(LOG_TIMESTAMP), COUNT(*) FROM IPF_MESSAGE")
min_dt, max_dt, cnt = oc.fetchone()
print(f"\nIPF_MESSAGE:")
print(f"  Min date: {min_dt}")
print(f"  Max date: {max_dt}")
print(f"  Rows: {cnt}")

oc.close()
ora.close()
