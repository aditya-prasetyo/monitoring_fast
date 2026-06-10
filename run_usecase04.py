import os
import pymssql
from dotenv import load_dotenv

load_dotenv("config.env")

conn = pymssql.connect(
    server=os.getenv("MSSQL_HOST"),
    port=os.getenv("MSSQL_PORT"),
    database="obda",
    user=os.getenv("MSSQL_USER"),
    password=os.getenv("MSSQL_PASSWORD"),
)
cur = conn.cursor()

def run(label, sql_file):
    sql = open(sql_file).read()
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    print(f"\n{'='*70}")
    print(f" {label}")
    print(f"  File: {sql_file}")
    print(f"{'='*70}")
    col_w = min(max(len(c) for c in cols) + 2, 25)
    print("  ".join(f"{c:<{col_w}}" for c in cols))
    print("-" * (col_w * len(cols) + 2 * (len(cols) - 1)))
    for r in rows:
        def fmt(v):
            if isinstance(v, float): return f"{v:,.2f}"
            if isinstance(v, int):   return f"{v:,}"
            return str(v) if v is not None else "-"
        print("  ".join(f"{fmt(v):<{col_w}}" for v in r))
    print(f"  >> {len(rows)} baris")

run("STAT -- Jumlah BIC Melebihi Threshold",     "sql/04a_stat_jumlah_bic_threshold.sql")
run("STAT -- BIC Kenaikan Nominal Tertinggi",    "sql/04b_stat_bic_kenaikan_tertinggi.sql")
run("STAT -- Total Selisih Nominal",             "sql/04c_stat_total_selisih_nominal.sql")
run("STAT -- Threshold & Jam Monitoring",        "sql/04d_stat_threshold_jam_monitoring.sql")
run("STAT -- Rata-rata Nominal & BIC Aktif",     "sql/04e_stat_rata_nominal_jam_ini.sql")
run("MAIN TABLE -- BIC Kenaikan Nominal",        "sql/04f_main_table_enhanced.sql")
run("TABLE -- Trend Historis TOP 5 BIC",         "sql/04g_trend_historis_top5_bic.sql")

cur.close()
conn.close()
