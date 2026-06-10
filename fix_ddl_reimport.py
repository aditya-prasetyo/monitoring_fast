import os, re, oracledb
from dotenv import load_dotenv

load_dotenv("config.env")

ora = oracledb.connect(
    user=os.getenv("ORACLE_LOCAL_USER"),
    password=os.getenv("ORACLE_LOCAL_PASSWORD"),
    dsn=f"{os.getenv('ORACLE_LOCAL_HOST')}:{os.getenv('ORACLE_LOCAL_PORT')}/{os.getenv('ORACLE_LOCAL_SERVICE')}"
)
oc = ora.cursor()

# ── Fix 1: Recreate IPF_TRANS_LOG dengan BLOB columns ────────────────────
print("Fixing IPF_TRANS_LOG...")
try: oc.execute("DROP TABLE IPF_TRANS_LOG PURGE")
except: pass

oc.execute("""
CREATE TABLE IPF_TRANS_LOG (
    TENANT_ID                       VARCHAR2(50),
    BANK_ID                         VARCHAR2(50),
    TRN                             NUMBER,
    SERVICE_TYPE                    VARCHAR2(10),
    SERVICE_CLASS                   VARCHAR2(10),
    INBOUND_CHANNEL_NAME            VARCHAR2(200),
    TRANSACTION_DIRECTION           VARCHAR2(5),
    PAYMENT_TYPE                    VARCHAR2(10),
    STATE                           VARCHAR2(50),
    SUBSTATE                        VARCHAR2(50),
    STATUS_CODE                     VARCHAR2(20),
    STATUS_REASON_CODE              VARCHAR2(20),
    EXCEPTION_REASON_CODE           VARCHAR2(20),
    PRODUCT_ID                      VARCHAR2(50),
    OUTBOUND_CHANNEL_NAME           VARCHAR2(200),
    PMTID_INSTRID                   VARCHAR2(500),
    PMTID_ENDTOENDID                VARCHAR2(500),
    PMTID_TXID                      VARCHAR2(500),
    PMTID_CLRSYSREF                 VARCHAR2(200),
    PMTINFID                        VARCHAR2(200),
    D_AMOUNT                        NUMBER,
    D_AMOUNT_ORIGIN_CCY             VARCHAR2(10),
    D_AMOUNT_DESTINATION_CCY        VARCHAR2(10),
    D_CRDAMT                        NUMBER,
    D_CRDAMT_ORIGIN_CCY             VARCHAR2(10),
    D_CRDAMT_DESTINATION_CCY        VARCHAR2(10),
    D_DBTAMT                        NUMBER,
    D_DBTAMT_ORIGIN_CCY             VARCHAR2(10),
    D_DBTAMT_DESTINATION_CCY        VARCHAR2(10),
    PMTMTD                          VARCHAR2(20),
    ORIGINAGT_FI_BICFI              VARCHAR2(50),
    ORIGINACCT_ID                   VARCHAR2(200),
    ORIGIN_NM                       VARCHAR2(500),
    ORIGIN_ALIAS                    VARCHAR2(200),
    ORIGIN_ALIAS_TYPE               VARCHAR2(50),
    DESTAGT_FI_BICFI                VARCHAR2(50),
    DESTACCT_ID                     VARCHAR2(200),
    DESTAGT_FI_NM                   VARCHAR2(500),
    DEST_ALIAS                      VARCHAR2(200),
    DEST_ALIAS_TYPE                 VARCHAR2(50),
    BUSINESS_CYCLE                  VARCHAR2(20),
    TRANSACTION_DATE                TIMESTAMP,
    SUBMISSION_DATE                 TIMESTAMP,
    INTRBKSTTLMDT                   TIMESTAMP,
    REPEAT_FLAG                     NUMBER(1),
    TREAT_AS_REPEAT_FLAG            NUMBER(1),
    PAYMENT_DATA_TYPE               VARCHAR2(50),
    PAYMENT_DATA                    BLOB,
    ORIGINAL_PAYMENT_DATA           BLOB,
    AUTHORIZATION_STATUS_DATA       BLOB,
    SETTLEMENT_STATUS_DATA          BLOB,
    SCHEME_ID                       VARCHAR2(20),
    SCOPE_ID                        VARCHAR2(50),
    ROW_SEQUENCE_NUMBER             NUMBER,
    LOG_TIMESTAMP                   TIMESTAMP,
    EVENT_DATA                      BLOB,
    UNIQUE_PAYMENT_IDENTIFIER       VARCHAR2(500),
    ORIGINAL_ENDPOINT_ID            VARCHAR2(200),
    MESSAGE_TYPE                    VARCHAR2(100),
    ORIGINAL_CHANNEL_ID             VARCHAR2(200),
    RETURN_ID                       VARCHAR2(200),
    CUSTOM_FIELD_1                  VARCHAR2(500),
    CUSTOM_FIELD_2                  VARCHAR2(500),
    CUSTOM_FIELD_3                  VARCHAR2(500),
    CUSTOM_FIELD_4                  VARCHAR2(500),
    CUSTOM_FIELD_5                  VARCHAR2(500),
    CUSTOM_DATA                     BLOB,
    INITIATING_MESSAGE_ID           VARCHAR2(500),
    INTERNAL_FIELDS                 BLOB,
    D_AMOUNT_CCY                    VARCHAR2(10),
    D_CRDAMT_CCY                    VARCHAR2(10),
    DEST_NM                         VARCHAR2(500),
    ORIGINAGT_FI_NM                 VARCHAR2(500),
    ACCOUNT_NUMBER_INDEX            VARCHAR2(500),
    MESSAGE_TRANSACTION_ID_INDEX    VARCHAR2(500),
    BANK_CUSTOMER_ID                VARCHAR2(200),
    MCAS_SESSION_ID                 VARCHAR2(200),
    INBOUND_BANK_ID                 VARCHAR2(50),
    OUTBOUND_BANK_ID                VARCHAR2(50),
    INBOUND_SETTLEMENT_BANK_ID      VARCHAR2(50),
    OUTBOUND_SETTLEMENT_BANK_ID     VARCHAR2(50),
    INBOUND_SCHEME_ID               VARCHAR2(20),
    OUTBOUND_SCHEME_ID              VARCHAR2(20),
    FORWARDED_DATA                  BLOB,
    ACCPTNCDTTM                     TIMESTAMP,
    SESS_ERROR_CODE                 VARCHAR2(20),
    SERVICE_RESPONSE_DATA           BLOB,
    LAST_MODIFIED                   TIMESTAMP
)
""")
print("  IPF_TRANS_LOG recreated with BLOB columns.")

# ── Fix 2: Recreate LQM_PARAMETERS dengan tipe yang benar ────────────────
print("Fixing LQM_PARAMETERS...")
try: oc.execute("DROP TABLE LQM_PARAMETERS PURGE")
except: pass

oc.execute("""
CREATE TABLE LQM_PARAMETERS (
    TENANT_ID                   VARCHAR2(50),
    PRODUCT_ID                  VARCHAR2(50),
    POSITION_ID                 VARCHAR2(50),
    TIME_WINDOW_ID              VARCHAR2(50),
    CCY                         VARCHAR2(10),
    POSITION_ID_ALIAS           VARCHAR2(100),
    AUTO_ADJUST                 VARCHAR2(5),
    REFERENCE_BALANCE           NUMBER,
    THRESHOLD_UPPER_LIMIT       NUMBER,
    REJECT_ALL                  VARCHAR2(5),
    D_THRESHOLD_AMBER           NUMBER,
    D_THRESHOLD_RED             NUMBER,
    CLEAR_AMBER_THRESHOLD_ALERT NUMBER,
    CLEAR_RED_THRESHOLD_ALERT   NUMBER,
    CALC_SYNC_THRESHOLD         NUMBER,
    SETTLE_SYNC_THRESHOLD       NUMBER,
    CREATED_TIME                TIMESTAMP,
    DELETED_TIME                TIMESTAMP,
    LAST_MODIFIED               TIMESTAMP,
    AUTO_ADJUST_REF_BAL         VARCHAR2(50),
    CLEAR_UPPER_LIMIT_ALERT     NUMBER
)
""")
print("  LQM_PARAMETERS recreated.")
ora.commit()

# ── Reimport kedua tabel ──────────────────────────────────────────────────
def fix_hextoraw(sql):
    return re.sub(r"HEXTORAW\(''\s*(.*?)\s*''\)", r"HEXTORAW('\1')", sql, flags=re.DOTALL)

def split_rows(content):
    header_m = re.match(
        r"(INSERT INTO \S+\s*\([^)]+\)\s*VALUES)\s*\n",
        content, re.IGNORECASE
    )
    if not header_m:
        return []
    header = header_m.group(1).strip()
    rest = content[header_m.end():]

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
                i += 1
                while i < len(rest) and rest[i] in (",", "\n", "\r", "\t", " "):
                    i += 1
                continue
        else:
            buf += ch
        i += 1
    return rows

SQL_DIR = "sql/nrt_db"
targets = {
    "IPF_TRANS_LOG_202606081838.sql",
    "LQM_PARAMETERS_202606081842.sql",
}

for fname in sorted(targets):
    fpath = os.path.join(SQL_DIR, fname)
    print(f"\nReimporting: {fname}")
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
                print(f"  ERROR: {str(e)[:120]}")
    ora.commit()
    print(f"  OK: {ok} | Error: {err}")

oc.close()
ora.close()
print("\nFix selesai.")
