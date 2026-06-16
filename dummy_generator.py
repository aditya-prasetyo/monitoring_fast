"""
Dummy data generator untuk IPF_TRANS_LOG di Oracle NRTDB.
Mensimulasikan transaksi BIFAST real-time untuk keperluan monitoring.
Jalankan: python dummy_generator.py
Stop    : Ctrl+C
"""
import sys, time, random, signal
from datetime import datetime, timezone

sys.path.insert(0, r'C:\Users\defus\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import oracledb

# ---------------------------------------------------------------
# Konfigurasi
# ---------------------------------------------------------------
BATCH_INTERVAL_SEC  = 5      # insert batch setiap N detik
BATCH_SIZE_MIN      = 10     # minimum transaksi per batch
BATCH_SIZE_MAX      = 50     # maximum transaksi per batch
BURST_PROBABILITY   = 0.1    # 10% kemungkinan burst (volume tinggi)
BURST_SIZE_MAX      = 200    # max transaksi saat burst

BANK_IDS = [
    'CENAIDJA', 'BSDRIDJA', 'BMRIIDJA', 'BNIAIDJA', 'BDINIDJA',
    'BBIJIDJA', 'BSMDIDJA', 'CITIIDJX', 'HSBCIDJA', 'BRINIDJA',
    'KSEIIDJ1', 'PDJGIDJ1', 'SYBTIDJ1', 'SYCAIDJ1', 'BSDRIDJA',
    'DEUTIDJA', 'DBSBIDJA', 'CHASIDJX', 'BOTKIDJX', 'BOFAID2X',
]

# Distribusi STATUS_REASON_CODE: (kode, bobot)
STATUS_DIST = [
    ('U000', 78),   # sukses
    ('U258', 8),    # reject
    ('U173', 4),    # error
    ('U170', 3),    # error
    ('U900', 3),    # error
    ('U901', 2),    # error
    ('U993', 2),    # error
]
STATUS_CODES   = [s[0] for s in STATUS_DIST]
STATUS_WEIGHTS = [s[1] for s in STATUS_DIST]

# STATUS_CODE (ACTC=accepted, RJCT=rejected)
def get_status_code(reason_code):
    return 'RJCT' if reason_code != 'U000' else 'ACTC'

# D_AMOUNT: mayoritas kecil, sesekali nominal besar
def get_amount():
    r = random.random()
    if r < 0.80:  return round(random.uniform(50_000, 5_000_000), 2)
    if r < 0.95:  return round(random.uniform(5_000_000, 100_000_000), 2)
    return round(random.uniform(100_000_000, 500_000_000), 2)

# ---------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------
def main():
    conn = oracledb.connect(user='NRTDB', password='OracleX3_2026!', dsn='192.168.10.41:1521/XEPDB1')
    cur  = conn.cursor()

    total_inserted = 0
    print(f'[{datetime.now():%H:%M:%S}] Generator started. Ctrl+C to stop.\n')

    try:
        while True:
            # tentukan batch size (normal atau burst)
            is_burst   = random.random() < BURST_PROBABILITY
            batch_size = random.randint(BATCH_SIZE_MIN, BURST_SIZE_MAX if is_burst else BATCH_SIZE_MAX)

            now  = datetime.now()  # waktu lokal mesin
            rows = []
            for _ in range(batch_size):
                bank_id     = random.choice(BANK_IDS)
                reason_code = random.choices(STATUS_CODES, STATUS_WEIGHTS)[0]
                status_code = get_status_code(reason_code)
                d_amount    = get_amount()

                rows.append((bank_id, now, now, reason_code, status_code, d_amount))

            cur.executemany("""
                INSERT INTO IPF_TRANS_LOG
                    (BANK_ID, LOG_TIMESTAMP, LAST_MODIFIED,
                     STATUS_REASON_CODE, STATUS_CODE, D_AMOUNT,
                     PAYMENT_TYPE, STATE, SERVICE_TYPE)
                VALUES
                    (:1, :2, :3,
                     :4, :5, :6,
                     'CREDIT_TRANSFER', 'COMPLETED', 'BIFAST')
            """, rows)
            conn.commit()

            total_inserted += batch_size
            burst_label = ' [BURST]' if is_burst else ''
            print(f'[{datetime.now():%H:%M:%S}] +{batch_size:>4} trx{burst_label} | total: {total_inserted:,}')

            time.sleep(BATCH_INTERVAL_SEC)

    except KeyboardInterrupt:
        print(f'\n[{datetime.now():%H:%M:%S}] Stopped. Total inserted: {total_inserted:,}')
    finally:
        conn.close()

if __name__ == '__main__':
    main()
