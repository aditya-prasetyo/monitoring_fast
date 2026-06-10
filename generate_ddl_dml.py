import os, pymssql, oracledb
from dotenv import load_dotenv

load_dotenv("config.env")

# ── Koneksi MS SQL (source) ───────────────────────────────────────────────
mssql = pymssql.connect(
    server=os.getenv("MSSQL_HOST"), port=os.getenv("MSSQL_PORT"),
    database="obda", user=os.getenv("MSSQL_USER"), password=os.getenv("MSSQL_PASSWORD")
)
mc = mssql.cursor()

# ── Koneksi Oracle (target) ───────────────────────────────────────────────
ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

TABLES = [
    "T_PESERTA_DETAIL",
    "T_BANK_TABLE",
    "T_MASTER_STATUS",
    "T_JOB_LAST_UPDATE",
    "T_TRN_LOG_DAILY",
    "T_TRN_DET_DAILY",
    "T_TRN_SUM_DAILY",
    "T_OFFLOAD_STATUS",
    "T_TRANS_DET_LOG",
    "T_TPS",
    "T_TPS_DAILY",
]

# ── MS SQL → Oracle type mapping ─────────────────────────────────────────
def to_oracle_type(dtype, maxlen, prec, scale):
    dtype = dtype.lower()
    if dtype in ("varchar", "nvarchar", "char", "nchar"):
        n = maxlen if maxlen and maxlen != -1 else 4000
        return f"VARCHAR2({n})"
    if dtype in ("int", "smallint", "tinyint"):
        return "NUMBER(10)"
    if dtype == "bigint":
        return "NUMBER(19)"
    if dtype == "float":
        return "NUMBER"
    if dtype in ("decimal", "numeric", "money", "smallmoney"):
        p = prec or 18
        s = scale or 0
        return f"NUMBER({p},{s})"
    if dtype == "bit":
        return "NUMBER(1)"
    if dtype in ("datetime", "datetime2", "smalldatetime"):
        return "TIMESTAMP"
    if dtype == "date":
        return "DATE"
    if dtype == "time":
        return "VARCHAR2(20)"
    if dtype in ("text", "ntext"):
        return "CLOB"
    if dtype == "uniqueidentifier":
        return "VARCHAR2(36)"
    return "VARCHAR2(255)"

# ── Generate DDL & apply ke Oracle ───────────────────────────────────────
ddl_all = ["-- DDL: NRT_ADMIN Schema (Oracle XE 21c)\n-- Generated from OBDA MS SQL\n"]

for tbl in TABLES:
    mc.execute(f"""
        SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH,
               NUMERIC_PRECISION, NUMERIC_SCALE, IS_NULLABLE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = '{tbl}'
        ORDER BY ORDINAL_POSITION
    """)
    cols = mc.fetchall()
    if not cols:
        continue

    col_defs = []
    for name, dtype, maxlen, prec, scale, nullable in cols:
        ora_type = to_oracle_type(dtype, maxlen, prec, scale)
        null_str = "" if nullable == "YES" else " NOT NULL"
        col_defs.append(f"    {name:<35} {ora_type}{null_str}")

    ddl = f"CREATE TABLE {tbl} (\n" + ",\n".join(col_defs) + "\n);"
    ddl_all.append(ddl)

    # Drop + Create di Oracle
    try:
        oc.execute(f"DROP TABLE {tbl} PURGE")
    except:
        pass
    try:
        oc.execute(ddl)
        print(f"  Created: {tbl}")
    except Exception as e:
        print(f"  ERROR {tbl}: {e}")

ora.commit()

# Tulis DDL file
with open("nrt_db/01_ddl.sql", "w") as f:
    f.write("\n\n".join(ddl_all))
print(f"\nDDL saved: nrt_db/01_ddl.sql")

# ── Generate DML: ambil data dari MS SQL ──────────────────────────────────
dml_all = ["-- DML: Insert data ke NRT_ADMIN (Oracle XE 21c)\n"]

for tbl in TABLES:
    mc.execute(f"SELECT TOP 100 * FROM dbo.{tbl}")
    rows = mc.fetchall()
    cols_info = [d[0] for d in mc.description]

    if not rows:
        dml_all.append(f"-- {tbl}: no data\n")
        continue

    inserts = []
    ora_rows = []
    for row in rows:
        vals = []
        ora_row = []
        for v in row:
            if v is None:
                vals.append("NULL")
                ora_row.append(None)
            elif isinstance(v, bool):
                vals.append("1" if v else "0")
                ora_row.append(1 if v else 0)
            elif isinstance(v, (int, float)):
                vals.append(str(v))
                ora_row.append(v)
            else:
                s = str(v).replace("'", "''")
                vals.append(f"'{s}'")
                ora_row.append(str(v))
        inserts.append(f"INSERT INTO {tbl} VALUES ({', '.join(vals)});")
        ora_rows.append(tuple(ora_row))

    dml_all.append(f"-- {tbl} ({len(rows)} rows)")
    dml_all.extend(inserts)
    dml_all.append("")

    # Insert ke Oracle
    placeholders = ", ".join([f":{i+1}" for i in range(len(cols_info))])
    try:
        oc.executemany(
            f"INSERT INTO {tbl} VALUES ({placeholders})",
            ora_rows
        )
        print(f"  Inserted {len(ora_rows)} rows → {tbl}")
    except Exception as e:
        print(f"  ERROR insert {tbl}: {e}")

ora.commit()

# Tulis DML file
with open("nrt_db/02_dml.sql", "w") as f:
    f.write("\n".join(dml_all))
print(f"DML saved: nrt_db/02_dml.sql")

mc.close(); mssql.close()
oc.close(); ora.close()
print("\nSelesai.")
