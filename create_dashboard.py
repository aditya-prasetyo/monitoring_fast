import os, json, requests
from dotenv import load_dotenv

load_dotenv("config.env")

GRAFANA_URL = os.getenv("GRAFANA_URL")
AUTH        = (os.getenv("GRAFANA_USER"), os.getenv("GRAFANA_PASSWORD"))
DS          = {"type": "mssql", "uid": "obda-mssql"}

EC = ("'U173','U170','U993','U258','U901','U900',"
      "'U902','U172','U904','U908','U912','U314','U171'")

def err_case(total="TOTAL", src="STATUS_REASON_CODE"):
    return f"SUM(CASE WHEN TRIM({src}) IN ({EC}) THEN {total} ELSE 0 END)"

def hist_filter():
    return ("LOG_DATE >= DATEADD(day,-29,CAST(GETDATE() AS DATE)) "
            "AND LOG_DATE < CAST(GETDATE() AS DATE)")

# ── SQL per panel ────────────────────────────────────────────────────────
SQL = {
    "stat_total_30d": f"""
        SELECT SUM(v) AS [Total TRX 30 Hari] FROM (
            SELECT SUM(TOTAL) AS v FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()}
            UNION ALL SELECT SUM(TOTAL) FROM dbo.T_TRN_LOG_DAILY
        ) x""",

    "stat_err_30d": f"""
        SELECT SUM(v) AS [Total Unexpected Error] FROM (
            SELECT {err_case()} AS v FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()}
            UNION ALL SELECT {err_case()} FROM dbo.T_TRN_LOG_DAILY
        ) x""",

    "stat_pct_30d": f"""
        SELECT CAST(AVG(pct) AS DECIMAL(5,2)) AS [% Error Rata-rata] FROM (
            SELECT CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS pct
            FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()} GROUP BY LOG_DATE
            UNION ALL
            SELECT CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))
            FROM dbo.T_TRN_LOG_DAILY
        ) x""",

    "stat_total_today": """
        SELECT SUM(TOTAL) AS [Total TRX Hari Ini]
        FROM dbo.T_TRN_LOG_DAILY""",

    "stat_pct_today": f"""
        SELECT CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error Hari Ini]
        FROM dbo.T_TRN_LOG_DAILY""",

    "main_chart": f"""
        SELECT CONVERT(VARCHAR(10),LOG_DATE,23) AS TGL,
            SUM(TOTAL) AS [Total TRX],
            {err_case()} AS [Unexpected Error]
        FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()} GROUP BY LOG_DATE
        UNION ALL
        SELECT CONVERT(VARCHAR(10),CAST(GETDATE() AS DATE),23),
            SUM(TOTAL), {err_case()}
        FROM dbo.T_TRN_LOG_DAILY
        ORDER BY TGL""",

    "top5_kode_err": f"""
        SELECT TOP 5 TRIM(STATUS_REASON_CODE) AS [Kode Error], SUM(TOTAL) AS [Total]
        FROM (
            SELECT STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()}
            UNION ALL SELECT STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
        ) x WHERE TRIM(STATUS_REASON_CODE) IN ({EC})
        GROUP BY TRIM(STATUS_REASON_CODE) ORDER BY [Total] DESC""",

    "payment_type": f"""
        SELECT
            CASE CAST(PAYMENT_TYPE AS INT)
                WHEN 10 THEN 'CT (10)' WHEN 110 THEN 'RTP (110)'
                WHEN 510 THEN 'AE (510)'
                ELSE CAST(CAST(PAYMENT_TYPE AS INT) AS VARCHAR) END AS [Payment Type],
            SUM(TOTAL) AS [Total TRX],
            {err_case()} AS [Unexpected Error],
            CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
        FROM (
            SELECT PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()}
            UNION ALL SELECT PAYMENT_TYPE,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
        ) x GROUP BY CAST(PAYMENT_TYPE AS INT) ORDER BY [Total TRX] DESC""",

    "top10_ofi": f"""
        SELECT TOP 10 ISNULL(p.BANK_NAME,t.BANK_OFI) AS [Bank Name], t.BANK_OFI AS BIC,
            SUM(TOTAL) AS [Total TRX], {err_case()} AS [Unexpected Error],
            CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
        FROM (
            SELECT BANK_OFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()}
            UNION ALL SELECT BANK_OFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
        ) t LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_OFI=p.BANK_ID
        WHERE t.BANK_OFI IS NOT NULL
        GROUP BY t.BANK_OFI,p.BANK_NAME ORDER BY [Unexpected Error] DESC""",

    "top10_rfi": f"""
        SELECT TOP 10 ISNULL(p.BANK_NAME,t.BANK_RFI) AS [Bank Name], t.BANK_RFI AS BIC,
            SUM(TOTAL) AS [Total TRX], {err_case()} AS [Unexpected Error],
            CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
        FROM (
            SELECT BANK_RFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()}
            UNION ALL SELECT BANK_RFI,STATUS_REASON_CODE,TOTAL FROM dbo.T_TRN_LOG_DAILY
        ) t LEFT JOIN dbo.T_PESERTA_DETAIL p ON t.BANK_RFI=p.BANK_ID
        WHERE t.BANK_RFI IS NOT NULL
        GROUP BY t.BANK_RFI,p.BANK_NAME ORDER BY [Unexpected Error] DESC""",

    "trend": f"""
        SELECT CAST(LOG_DATE AS DATETIME) AS time,
            CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2)) AS [% Error]
        FROM dbo.T_TRN_DET_DAILY WHERE {hist_filter()} GROUP BY LOG_DATE
        UNION ALL
        SELECT CAST(CAST(GETDATE() AS DATE) AS DATETIME),
            CAST({err_case()}*100.0/NULLIF(SUM(TOTAL),0) AS DECIMAL(5,2))
        FROM dbo.T_TRN_LOG_DAILY ORDER BY time""",
}

# ── Panel builders ───────────────────────────────────────────────────────
def target(sql, fmt="table"):
    return {"datasource": DS, "rawSql": sql.strip(), "format": fmt, "refId": "A"}

def stat(pid, title, sql, x, y, w=5, h=4, unit="short", color="blue", decimals=0):
    return {
        "id": pid, "type": "stat", "title": title,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "datasource": DS,
        "options": {
            "reduceOptions": {"calcs": ["lastNotNull"]},
            "orientation": "auto", "textMode": "auto", "colorMode": "background",
            "graphMode": "none",
        },
        "fieldConfig": {
            "defaults": {
                "unit": unit, "decimals": decimals,
                "color": {"mode": "fixed", "fixedColor": color},
                "thresholds": {"mode": "absolute",
                               "steps": [{"color": color, "value": None}]},
            }
        },
        "targets": [target(sql)],
    }

def barchart(pid, title, sql, x, y, w=24, h=9, x_field="TGL"):
    return {
        "id": pid, "type": "barchart", "title": title,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "datasource": DS,
        "options": {
            "xField": x_field, "stacking": "none",
            "groupWidth": 0.7, "barWidth": 0.9, "fillOpacity": 80,
            "tooltip": {"mode": "multi"},
            "legend": {"displayMode": "list", "placement": "bottom"},
        },
        "fieldConfig": {
            "defaults": {"custom": {"lineWidth": 1}},
            "overrides": [
                {"matcher": {"id": "byName", "options": "Unexpected Error"},
                 "properties": [{"id": "color",
                                 "value": {"mode": "fixed", "fixedColor": "red"}}]},
                {"matcher": {"id": "byName", "options": "Total TRX"},
                 "properties": [{"id": "color",
                                 "value": {"mode": "fixed", "fixedColor": "blue"}}]},
            ],
        },
        "targets": [target(sql)],
    }

def table_panel(pid, title, sql, x, y, w=12, h=9):
    return {
        "id": pid, "type": "table", "title": title,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "datasource": DS,
        "options": {"showHeader": True, "cellHeight": "sm",
                    "footer": {"show": False}},
        "targets": [target(sql)],
    }

def timeseries(pid, title, sql, x, y, w=8, h=8):
    return {
        "id": pid, "type": "timeseries", "title": title,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "datasource": DS,
        "options": {"tooltip": {"mode": "multi"},
                    "legend": {"displayMode": "list", "placement": "bottom"}},
        "fieldConfig": {
            "defaults": {
                "unit": "percent", "decimals": 2,
                "color": {"mode": "fixed", "fixedColor": "orange"},
                "custom": {"lineWidth": 2, "fillOpacity": 15},
            }
        },
        "targets": [target(sql, fmt="time_series")],
    }

# ── Build dashboard ──────────────────────────────────────────────────────
panels = [
    # Row 1 — Stat panels (y=0)
    stat(1,  "Total TRX 30 Hari",        SQL["stat_total_30d"],   0,  0, w=5, color="blue"),
    stat(2,  "Total Unexpected Error",    SQL["stat_err_30d"],     5,  0, w=5, color="red"),
    stat(3,  "% Error Rata-rata 30H",     SQL["stat_pct_30d"],    10,  0, w=4, unit="percent", decimals=2, color="orange"),
    stat(4,  "Total TRX Hari Ini",        SQL["stat_total_today"],14,  0, w=5, color="green"),
    stat(5,  "% Error Hari Ini",          SQL["stat_pct_today"],  19,  0, w=5, unit="percent", decimals=2, color="purple"),

    # Row 2 — Main bar chart (y=4)
    barchart(6, "Volume Transaksi vs Unexpected Error (30 Hari)", SQL["main_chart"], 0, 4),

    # Row 3 — Supporting (y=13)
    table_panel(7,  "Top 5 Kode Unexpected Error",   SQL["top5_kode_err"],  0, 13, w=8),
    table_panel(8,  "Breakdown per Payment Type",    SQL["payment_type"],   8, 13, w=8),
    timeseries(9,   "Trend % Error Rate (30 Hari)",  SQL["trend"],         16, 13, w=8),

    # Row 4 — Top banks (y=21)
    table_panel(10, "Top 10 BANK_OFI — Unexpected Error Terbanyak", SQL["top10_ofi"],  0, 21, w=12),
    table_panel(11, "Top 10 BANK_RFI — Unexpected Error Terbanyak", SQL["top10_rfi"], 12, 21, w=12),
]

dashboard = {
    "dashboard": {
        "title": "01 - Transaksi vs Unexpected Error (30 Hari)",
        "tags": ["bifast", "monitoring", "unexpected-error"],
        "timezone": "Asia/Jakarta",
        "refresh": "1m",
        "schemaVersion": 38,
        "panels": panels,
        "time": {"from": "now-30d", "to": "now"},
    },
    "overwrite": True,
    "folderId": 0,
}

resp = requests.post(
    f"{GRAFANA_URL}/api/dashboards/db",
    auth=AUTH, verify=False, timeout=10,
    headers={"Content-Type": "application/json"},
    data=json.dumps(dashboard),
)

result = resp.json()
if resp.status_code == 200:
    print(f"Dashboard berhasil dibuat!")
    print(f"URL : {GRAFANA_URL}{result.get('url')}")
    print(f"UID : {result.get('uid')}")
else:
    print(f"Gagal: {resp.status_code}")
    print(json.dumps(result, indent=2))
