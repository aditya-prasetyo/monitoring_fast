import os
import oracledb
from dotenv import load_dotenv

load_dotenv("config.env")

# ── Step 1: Connect sebagai SYSTEM untuk buat user nrt_admin ─────────────
print("Connecting sebagai SYSTEM...")
conn_sys = oracledb.connect(
    user="system",
    password="Oracle123",
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)

cur = conn_sys.cursor()

# Buat user nrt_admin jika belum ada
print("Membuat user nrt_admin...")
try:
    cur.execute("CREATE USER nrt_admin IDENTIFIED BY nrt_admin")
    print("  User nrt_admin berhasil dibuat.")
except oracledb.DatabaseError as e:
    if "ORA-01920" in str(e):
        print("  User nrt_admin sudah ada.")
    else:
        raise

# Grant selalu dijalankan (create atau existing user)
cur.execute("GRANT CONNECT, RESOURCE, DBA TO nrt_admin")
cur.execute("GRANT UNLIMITED TABLESPACE TO nrt_admin")
conn_sys.commit()
print("  Privileges granted.")

cur.close()
conn_sys.close()

# ── Step 2: Test koneksi sebagai nrt_admin ───────────────────────────────
print("\nTest koneksi sebagai nrt_admin...")
conn = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)

cur = conn.cursor()
cur.execute("SELECT USER, SYS_CONTEXT('USERENV','DB_NAME') FROM DUAL")
user, db = cur.fetchone()
print(f"  Connected  : {user}")
print(f"  Database   : {db}")

cur.execute("SELECT VERSION FROM V$INSTANCE")
print(f"  Version    : {cur.fetchone()[0]}")

cur.close()
conn.close()
print("\nKoneksi Oracle local berhasil.")
