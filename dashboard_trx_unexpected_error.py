import os, oracledb
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd

load_dotenv("config.env")
ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

# ── Query: Transaksi vs Unexpected Error per 30 menit ───────────────────
# Gunakan IPF_MESSAGE yang punya data lebih lengkap
sql = """
WITH TRANS_30MIN AS (
    SELECT
        TRUNC(LOG_TIMESTAMP, 'HH') +
        TRUNC(EXTRACT(MINUTE FROM LOG_TIMESTAMP) / 30) * 30 / 1440 AS TIME_BUCKET,
        TO_CHAR(TRUNC(LOG_TIMESTAMP, 'HH') +
                TRUNC(EXTRACT(MINUTE FROM LOG_TIMESTAMP) / 30) * 30 / 1440,
                'HH24:MI') AS TIME_LABEL,
        COUNT(*) AS TOTAL_TRX,
        COUNT(CASE WHEN MESSAGE_TYPE NOT IN ('AdmnResp', 'pacs.008', 'camt.029')
                   THEN 1 END) AS UNEXPECTED_ERROR
    FROM IPF_MESSAGE
    WHERE LOG_TIMESTAMP >= (SELECT MAX(TRUNC(LOG_TIMESTAMP)) FROM IPF_MESSAGE) - 1
    GROUP BY
        TRUNC(LOG_TIMESTAMP, 'HH') + TRUNC(EXTRACT(MINUTE FROM LOG_TIMESTAMP) / 30) * 30 / 1440,
        TO_CHAR(TRUNC(LOG_TIMESTAMP, 'HH') + TRUNC(EXTRACT(MINUTE FROM LOG_TIMESTAMP) / 30) * 30 / 1440,
                'HH24:MI')
)
SELECT
    TIME_LABEL AS WAKTU,
    TOTAL_TRX AS VOLUME_TRX,
    UNEXPECTED_ERROR AS VOLUME_TRX_UNEXPECTED_ERROR
FROM TRANS_30MIN
ORDER BY TIME_BUCKET
"""

oc.execute(sql)
rows = oc.fetchall()
cols = [d[0] for d in oc.description]

print("\n" + "="*70)
print(" Dashboard: Data Transaksi vs Unexpected Error (Harian - 30 Menit)")
print("="*70)
print(f"\nTanggal: {datetime.now().strftime('%Y-%m-%d')}")
print(f"Update terakhir: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ── Display tabel ────────────────────────────────────────────────────────
print("\n" + "-"*70)
print(f"{'WAKTU':<15} {'VOLUME TRX':>15} {'VOLUME ERROR':>15} {'% ERROR':>15}")
print("-"*70)

total_trx = 0
total_error = 0
for r in rows:
    waktu, vol_trx, vol_error = r[0], r[1] or 0, r[2] or 0
    total_trx += vol_trx
    total_error += vol_error
    pct_err = (vol_error * 100.0 / vol_trx) if vol_trx > 0 else 0
    print(f"{waktu:<15} {vol_trx:>15,} {vol_error:>15,} {pct_err:>14.2f}%")

print("-"*70)
pct_total = (total_error * 100.0 / total_trx) if total_trx > 0 else 0
print(f"{'TOTAL':<15} {total_trx:>15,} {total_error:>15,} {pct_total:>14.2f}%")
print("-"*70)

# ── Export ke CSV ────────────────────────────────────────────────────────
df = pd.DataFrame(rows, columns=['WAKTU', 'VOLUME_TRX', 'VOLUME_TRX_UNEXPECTED_ERROR'])
csv_file = "dashboard_data_30min.csv"
df.to_csv(csv_file, index=False)
print(f"\nData exported: {csv_file}")

# ── Generate matplotlib chart ────────────────────────────────────────────
try:
    import matplotlib.pyplot as plt
    import numpy as np

    fig, ax = plt.subplots(figsize=(14, 6))

    x = np.arange(len(rows))
    width = 0.35

    volumes_trx = [r[1] or 0 for r in rows]
    volumes_err = [r[2] or 0 for r in rows]
    waktu_labels = [r[0] for r in rows]

    bars1 = ax.bar(x - width/2, volumes_trx, width, label='Volume Transaksi', color='#1f77b4')
    bars2 = ax.bar(x + width/2, volumes_err, width, label='Volume Unexpected Error', color='#d62728')

    ax.set_xlabel('Waktu (HH:MM)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Volume Transaksi', fontsize=12, fontweight='bold')
    ax.set_title('Data Transaksi vs Unexpected Error (Harian - Per 30 Menit)', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(waktu_labels, rotation=45, ha='right')
    ax.legend(fontsize=11)
    ax.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    chart_file = "dashboard_chart_30min.png"
    plt.savefig(chart_file, dpi=150)
    print(f"Chart saved: {chart_file}")
    print("\n[OK] Dashboard berhasil dibuat")

except ImportError:
    print("\n⚠ matplotlib not installed, chart skipped")
    print("  Install dengan: pip install matplotlib")

oc.close()
ora.close()
