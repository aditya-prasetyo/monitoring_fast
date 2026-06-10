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

def fix_hextoraw(sql):
    # HEXTORAW(''...'') → HEXTORAW('...')  (SQL*Plus escape → standard Oracle)
    return re.sub(r"HEXTORAW\(''\s*(.*?)\s*''\)", r"HEXTORAW('\1')", sql, flags=re.DOTALL)

def split_rows(content):
    """
    Pisah multi-row VALUES menjadi list row string.
    Format file:
      INSERT INTO table (cols) VALUES
           (row1),
           (row2),
           (rowN),
    """
    # Ambil header INSERT INTO ... VALUES
    header_m = re.match(
        r"(INSERT INTO \S+\s*\([^)]+\)\s*VALUES)\s*\n",
        content, re.IGNORECASE
    )
    if not header_m:
        return []

    header = header_m.group(1).strip()
    rest = content[header_m.end():]

    # Split tiap baris row: dimulai \t (tab+spasi), berakhir ), atau )\n\n
    rows = []
    buf = ""
    depth = 0
    in_str = False
    i = 0

    while i < len(rest):
        ch = rest[i]
        if ch == "'" and not in_str:
            in_str = True; buf += ch
        elif ch == "'" and in_str:
            # Doubled quote (escaped)
            if i+1 < len(rest) and rest[i+1] == "'":
                buf += "''"; i += 1
            else:
                in_str = False; buf += ch
        elif ch == "(" and not in_str:
            depth += 1; buf += ch
        elif ch == ")" and not in_str:
            depth -= 1; buf += ch
            if depth == 0:
                row = buf.strip()
                if row:
                    rows.append(f"{header} {row}")
                buf = ""
                # skip trailing comma dan newline
                i += 1
                while i < len(rest) and rest[i] in (",", "\n", "\r", "\t", " "):
                    i += 1
                continue
        else:
            buf += ch
        i += 1

    return rows

for fname in sorted(os.listdir(SQL_DIR)):
    if not fname.endswith(".sql") or fname.startswith("00_"):
        continue

    fpath = os.path.join(SQL_DIR, fname)
    print(f"\nImporting: {fname}")

    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()

    content = fix_hextoraw(content)
    statements = split_rows(content)

    ok = err = 0
    for stmt in statements:
        try:
            oc.execute(stmt)
            ok += 1
        except Exception as e:
            err += 1
            if err <= 2:
                print(f"  ERROR: {str(e)[:150]}")
                print(f"  STMT : {stmt[:120]}")

    ora.commit()
    print(f"  OK: {ok} | Error: {err}")

oc.close()
ora.close()
print("\nImport selesai.")
