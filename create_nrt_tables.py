import os, re, oracledb
from dotenv import load_dotenv

load_dotenv("config.env")

ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

SQL_DIR = "sql/nrt_db"

# ── Infer Oracle type dari sample value ──────────────────────────────────
def infer_type(col_name, sample_val):
    col = col_name.upper()
    val = str(sample_val).strip()

    # BLOB jika HEXTORAW
    if val.startswith("HEXTORAW"):
        return "BLOB"
    # TIMESTAMP jika TIMESTAMP'...'
    if val.startswith("TIMESTAMP"):
        return "TIMESTAMP"
    # NUMBER jika angka murni
    if re.match(r"^-?\d+(\.\d+)?$", val.strip("'")):
        return "NUMBER"
    # NULL → VARCHAR2 default
    if val == "NULL":
        # Hint dari nama kolom
        if any(k in col for k in ["_TIME","TIMESTAMP","DATE","MODIFIED","CREATED","DELETED"]):
            return "TIMESTAMP"
        if any(k in col for k in ["_FLAG","_AMOUNT","_BALANCE","_LIMIT","_THRESHOLD",
                                    "_SHARD","_ORDER","_SEQUENCE","_COUNT","TRN","_ID_INDEX"]):
            return "NUMBER"
        return "VARCHAR2(500)"
    # String
    s = val.strip("'")
    l = len(s)
    if l <= 10:   return "VARCHAR2(50)"
    if l <= 50:   return "VARCHAR2(100)"
    if l <= 100:  return "VARCHAR2(200)"
    if l <= 200:  return "VARCHAR2(500)"
    return "VARCHAR2(4000)"

# ── Parse kolom + sample values dari baris INSERT ────────────────────────
def parse_insert(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read(8000)  # baca awal file saja

    # Ambil nama tabel dan kolom dari baris pertama
    m = re.search(r"INSERT INTO \S+\.(\w+)\s*\(([^)]+)\)\s*VALUES", content, re.IGNORECASE)
    if not m:
        return None, []

    table_name = m.group(1)
    cols = [c.strip() for c in m.group(2).split(",")]

    # Ambil baris VALUES pertama
    val_match = re.search(r"VALUES\s*\n\s*\((.+?)\),?\s*\n", content, re.DOTALL)
    if not val_match:
        return table_name, [(c, "VARCHAR2(500)") for c in cols]

    raw_vals = val_match.group(1)

    # Parse values sederhana (split by comma tapi hati-hati dengan HEXTORAW)
    values = []
    buf = ""
    depth = 0
    in_str = False
    i = 0
    while i < len(raw_vals):
        ch = raw_vals[i]
        if ch == "'" and not in_str:
            in_str = True; buf += ch
        elif ch == "'" and in_str:
            if i+1 < len(raw_vals) and raw_vals[i+1] == "'":
                buf += "''"; i += 1
            else:
                in_str = False; buf += ch
        elif ch == "(" and not in_str:
            depth += 1; buf += ch
        elif ch == ")" and not in_str:
            depth -= 1; buf += ch
        elif ch == "," and not in_str and depth == 0:
            values.append(buf.strip()); buf = ""
        else:
            buf += ch
        i += 1
    if buf.strip():
        values.append(buf.strip())

    col_types = []
    for i, col in enumerate(cols):
        v = values[i] if i < len(values) else "NULL"
        col_types.append((col, infer_type(col, v)))

    return table_name, col_types

# ── Generate DDL & apply ke Oracle ───────────────────────────────────────
ddl_statements = []

for fname in sorted(os.listdir(SQL_DIR)):
    if not fname.endswith(".sql"):
        continue

    fpath = os.path.join(SQL_DIR, fname)
    table_name, col_types = parse_insert(fpath)
    if not table_name:
        print(f"  SKIP (parse error): {fname}")
        continue

    col_defs = ",\n".join(f"    {col:<45} {dtype}" for col, dtype in col_types)
    ddl = f"CREATE TABLE {table_name} (\n{col_defs}\n)"
    ddl_statements.append(ddl)

    # Drop jika sudah ada
    try:
        oc.execute(f"DROP TABLE {table_name} PURGE")
        print(f"  Dropped existing: {table_name}")
    except:
        pass

    # Create
    try:
        oc.execute(ddl)
        print(f"  Created: {table_name} ({len(col_types)} columns)")
    except Exception as e:
        print(f"  ERROR {table_name}: {e}")

ora.commit()

# Simpan DDL ke file
ddl_file = os.path.join(SQL_DIR, "00_ddl_oracle.sql")
with open(ddl_file, "w", encoding="utf-8") as f:
    f.write("-- DDL: NRT_ADMIN Tables (Oracle XE 21c)\n\n")
    f.write(";\n\n".join(ddl_statements) + ";\n")

print(f"\nDDL saved: {ddl_file}")
oc.close()
ora.close()
print("Selesai buat tabel.")
