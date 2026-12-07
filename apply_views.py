import os
import sqlite3

DB_PATH = os.path.join(
    os.path.expanduser("~"),
    "OneDrive",
    "Desktop",
    "smart-line-optimizer",
    "data",
    "sample_factory.db",
)
SQL_PATH = os.path.join(
    os.path.expanduser("~"),
    "OneDrive",
    "Desktop",
    "smart-line-optimizer",
    "sql",
    "02_kpi_views.sql",
)

conn = sqlite3.connect(DB_PATH)
try:
    with open(SQL_PATH, "r", encoding="utf-8") as f:
        sql_script = f.read()
    conn.executescript(sql_script)
    conn.commit()

    rows = conn.execute("SELECT * FROM v_station_performance").fetchall()
    print("SQL views created! Station summary:")
    for r in rows:
        print(r)
finally:
    conn.close()