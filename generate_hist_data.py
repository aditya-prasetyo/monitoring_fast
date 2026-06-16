"""
Generate 30 hari data historis langsung ke T_TRX_5MIN_AGG di MSSQL.
Data hari ini (H+0) tidak disentuh.
Jalankan: python generate_hist_data.py
"""
import sys, random
from datetime import datetime, timedelta

sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import pymssql

# ---------------------------------------------------------------
# Config
# ---------------------------------------------------------------
BANK_IDS = [
    'CENAIDJA', 'BSDRIDJA', 'BMRIIDJA', 'BNIAIDJA', 'BDINIDJA',
    'BBIJIDJA', 'BSMDIDJA', 'CITIIDJX', 'HSBCIDJA', 'BRINIDJA',
    'KSEIIDJ1', 'PDJGIDJ1', 'SYBTIDJ1', 'SYCAIDJ1', 'DEUTIDJA',
    'DBSBIDJA', 'CHASIDJX', 'BOTKIDJX', 'BOFAID2X', 'BNLIIDJA',
]

STATUS_DIST = [
    ('U000', 78), ('U258', 8), ('U173', 4),
    ('U170', 3),  ('U900', 3), ('U901', 2), ('U993', 2),
]
STATUS_CODES   = [s[0] for s in STATUS_DIST]
STATUS_WEIGHTS = [s[1] for s in STATUS_DIST]

# Volume multiplier per jam (0=tengah malam, 8=jam sibuk)
HOUR_WEIGHTS = {
    0:0.05, 1:0.03, 2:0.02, 3:0.02, 4:0.03, 5:0.05,
    6:0.10, 7:0.30, 8:0.70, 9:0.90, 10:0.85, 11:0.80,
    12:0.65, 13:0.85, 14:0.90, 15:0.85, 16:0.75, 17:0.60,
    18:0.50, 19:0.40, 20:0.30, 21:0.20, 22:0.10, 23:0.07,
}

# Base volume per 5-menit per bank (normal day)
BASE_TRX_MIN = 2
BASE_TRX_MAX = 20

# Volume factor per bank (bank besar vs kecil)
BANK_FACTOR = {b: round(random.uniform(0.4, 1.6), 2) for b in BANK_IDS}

def get_amount():
    r = random.random()
    if r < 0.80: return round(random.uniform(50_000, 5_000_000), 2)
    if r < 0.95: return round(random.uniform(5_000_000, 100_000_000), 2)
    return round(random.uniform(100_000_000, 500_000_000), 2)

def is_weekend(dt):
    return dt.weekday() >= 5  # Sabtu=5, Minggu=6

def generate_bucket(bucket_dt, bank_id):
    """Return list of (bank_id, bucket_dt, status, total_trx, total_nominal, src_lm) per status."""
    hour   = bucket_dt.hour
    hw     = HOUR_WEIGHTS[hour]
    wfactor = 0.4 if is_weekend(bucket_dt) else 1.0
    bfactor = BANK_FACTOR[bank_id]

    base = random.randint(BASE_TRX_MIN, BASE_TRX_MAX)
    total_in_bucket = max(0, int(base * hw * wfactor * bfactor))

    if total_in_bucket == 0:
        return []

    # distribusikan total_in_bucket ke status codes
    statuses = random.choices(STATUS_CODES, STATUS_WEIGHTS, k=total_in_bucket)
    from collections import Counter
    dist = Counter(statuses)

    rows = []
    src_lm = bucket_dt + timedelta(minutes=4, seconds=random.randint(30, 59))
    for code, cnt in dist.items():
        nominal = sum(get_amount() for _ in range(cnt))
        rows.append((bank_id, bucket_dt, code, cnt, round(nominal, 2), src_lm))
    return rows

# ---------------------------------------------------------------
# Main
# ---------------------------------------------------------------
conn = pymssql.connect(
    server='192.168.10.41', port=1433, user='sa',
    password='SqlServerX3_2026!', database='grafana_db', tds_version='7.4'
)
cur = conn.cursor()

today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
start = today - timedelta(days=30)

print(f'Range  : {start.date()} s/d {(today - timedelta(days=1)).date()} (30 hari)')
print(f'Banks  : {len(BANK_IDS)}')
print('Clearing old historical data (BUCKET_DT < today)...')
cur.execute('DELETE FROM dbo.T_TRX_5MIN_AGG WHERE BUCKET_DT < %s', (today,))
deleted = cur.rowcount
conn.commit()
print(f'  Deleted {deleted:,} rows')
print()

INSERT_SQL = '''
    INSERT INTO dbo.T_TRX_5MIN_AGG
        (BANK_ID, BUCKET_DT, STATUS_REASON_CODE, TOTAL_TRX, TOTAL_NOMINAL, SRC_LAST_MODIFIED)
    VALUES (%s, %s, %s, %s, %s, %s)
'''

total_rows  = 0
batch       = []
BATCH_SIZE  = 2000

current = start
while current < today:
    for minute in range(0, 24 * 60, 5):
        bucket_dt = current + timedelta(minutes=minute)
        for bank in BANK_IDS:
            for row in generate_bucket(bucket_dt, bank):
                batch.append(row)
                if len(batch) >= BATCH_SIZE:
                    cur.executemany(INSERT_SQL, batch)
                    conn.commit()
                    total_rows += len(batch)
                    batch = []

    print(f'  [{datetime.now():%H:%M:%S}] {current.date()} done  | total: {total_rows:,}')
    current += timedelta(days=1)

if batch:
    cur.executemany(INSERT_SQL, batch)
    conn.commit()
    total_rows += len(batch)

print()
print(f'Done. Total inserted: {total_rows:,} rows')

cur.execute('SELECT COUNT(*), MIN(BUCKET_DT), MAX(BUCKET_DT) FROM dbo.T_TRX_5MIN_AGG')
r = cur.fetchone()
print(f'T_TRX_5MIN_AGG: {r[0]:,} rows | {r[1]} ~ {r[2]}')
conn.close()
