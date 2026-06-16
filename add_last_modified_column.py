import sys
sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql
import oracledb

# ---------------------------------------------------------------
# 1. Tambah kolom LAST_MODIFIED ke IPF_TRANS_LOG_MONIT
# ---------------------------------------------------------------
print('Step 1: Alter table - add LAST_MODIFIED...')
mssql = pymssql.connect(server='192.168.10.41', port=1433, user='sa', password='SqlServerX3_2026!',
                        database='grafana_db', tds_version='7.4')
mc = mssql.cursor()

# Cek apakah kolom sudah ada
mc.execute("""
SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME='IPF_TRANS_LOG_MONIT' AND COLUMN_NAME='LAST_MODIFIED'
""")
if mc.fetchone()[0] == 0:
    mc.execute("ALTER TABLE dbo.IPF_TRANS_LOG_MONIT ADD LAST_MODIFIED DATETIME2 NULL")
    mssql.commit()
    print('  Column added.')
else:
    print('  Column already exists, skip.')

# ---------------------------------------------------------------
# 2. Backfill LAST_MODIFIED dari Oracle ke MSSQL
#    Ambil LAST_MODIFIED per (BANK_ID, LOG_TIMESTAMP) dari Oracle
#    lalu UPDATE ke MSSQL
#    (nilai hampir identik dengan LOG_TIMESTAMP, selisih <10ms)
# ---------------------------------------------------------------
print('Step 2: Backfill LAST_MODIFIED from Oracle...')

# Cek berapa row yang perlu di-backfill
mc.execute("SELECT COUNT(*) FROM dbo.IPF_TRANS_LOG_MONIT WHERE LAST_MODIFIED IS NULL")
total_null = mc.fetchone()[0]
print(f'  Rows needing backfill: {total_null}')

if total_null > 0:
    ora = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
    oc = ora.cursor()

    # Ambil distinct BANK_ID yang perlu di-update dari MSSQL
    mc.execute("SELECT DISTINCT BANK_ID FROM dbo.IPF_TRANS_LOG_MONIT WHERE LAST_MODIFIED IS NULL")
    bank_ids = [r[0] for r in mc.fetchall()]
    print(f'  Banks to process: {len(bank_ids)}')

    updated_total = 0
    for bank_id in bank_ids:
        # Ambil dari Oracle: LAST_MODIFIED per LOG_TIMESTAMP untuk bank ini
        oc.execute("""
            SELECT
                CAST(LOG_TIMESTAMP AS TIMESTAMP) AS LOG_TIMESTAMP,
                CAST(LAST_MODIFIED  AS TIMESTAMP) AS LAST_MODIFIED
            FROM IPF_TRANS_LOG
            WHERE BANK_ID = :bid
        """, bid=bank_id)
        oracle_rows = oc.fetchall()

        if not oracle_rows:
            continue

        # Batch UPDATE ke MSSQL
        batch = []
        for log_ts, last_mod in oracle_rows:
            if log_ts and last_mod:
                batch.append((
                    last_mod.strftime('%Y-%m-%d %H:%M:%S.%f')[:23],
                    bank_id,
                    log_ts.strftime('%Y-%m-%d %H:%M:%S.%f')[:23]
                ))

        if batch:
            mc.executemany("""
                UPDATE dbo.IPF_TRANS_LOG_MONIT
                SET LAST_MODIFIED = %s
                WHERE BANK_ID = %s AND LOG_TIMESTAMP = %s AND LAST_MODIFIED IS NULL
            """, batch)
            mssql.commit()
            updated_total += len(batch)
            print(f'  [{bank_id}] updated {len(batch)} rows')

    ora.close()
    print(f'  Total updated: {updated_total}')

    # Sisa yang tidak match Oracle (data sudah dihapus di Oracle), pakai LOG_TIMESTAMP
    mc.execute("""
        UPDATE dbo.IPF_TRANS_LOG_MONIT
        SET LAST_MODIFIED = CAST(LOG_TIMESTAMP AS DATETIME2)
        WHERE LAST_MODIFIED IS NULL
    """)
    mssql.commit()
    mc.execute("SELECT COUNT(*) FROM dbo.IPF_TRANS_LOG_MONIT WHERE LAST_MODIFIED IS NULL")
    remaining = mc.fetchone()[0]
    print(f'  Remaining NULL (fallback to LOG_TIMESTAMP): {remaining}')

# ---------------------------------------------------------------
# 3. Buat index pada LAST_MODIFIED
# ---------------------------------------------------------------
print('Step 3: Create index on LAST_MODIFIED...')
mc.execute("""
IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID('dbo.IPF_TRANS_LOG_MONIT')
      AND name = 'IX_IPF_TRANS_LOG_MONIT_LAST_MODIFIED'
)
CREATE INDEX IX_IPF_TRANS_LOG_MONIT_LAST_MODIFIED
    ON dbo.IPF_TRANS_LOG_MONIT (LAST_MODIFIED)
    INCLUDE (BANK_ID, LOG_TIMESTAMP, STATUS_REASON_CODE, D_AMOUNT)
""")
mssql.commit()
print('  Index IX_IPF_TRANS_LOG_MONIT_LAST_MODIFIED created.')

# ---------------------------------------------------------------
# 4. Verify
# ---------------------------------------------------------------
mc.execute("SELECT COUNT(*) FROM dbo.IPF_TRANS_LOG_MONIT WHERE LAST_MODIFIED IS NULL")
print(f'  NULL LAST_MODIFIED remaining: {mc.fetchone()[0]}')

mc.execute("SELECT MIN(LAST_MODIFIED), MAX(LAST_MODIFIED), COUNT(*) FROM dbo.IPF_TRANS_LOG_MONIT")
r = mc.fetchone()
print(f'  LAST_MODIFIED range: {r[0]} to {r[1]}, total rows: {r[2]}')

mssql.close()
print()
print('Done. Now run update_last_modified_filter.py to update SPs and views.')
