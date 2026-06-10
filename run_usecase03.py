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
    print(f"\n{'='*65}")
    print(f" {label}")
    print(f"  File: {sql_file}")
    print(f"{'='*65}")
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

run("STAT -- Jumlah Peserta Melebihi Threshold",          "sql/03a_stat_jumlah_peserta_threshold.sql")
run("STAT -- Peserta % Error Tertinggi",                  "sql/03b_stat_peserta_error_tertinggi.sql")
run("STAT -- Total Volume Error Peserta Bermasalah",      "sql/03c_stat_total_vol_error_bermasalah.sql")
run("STAT -- Threshold Aktif",                            "sql/03d_stat_threshold_aktif.sql")
run("MAIN TABLE -- Peserta Melebihi Threshold",           "sql/03e_main_table_with_bank_name.sql")
run("TABLE -- Detail Kumulatif per Jam",                  "sql/03f_detail_per_jam_peserta_bermasalah.sql")

cur.close()
conn.close()
