import os
import random
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "sample_factory.db")

STATIONS = [
    ("ST-01", "Cell Prep & Coating", 120),
    ("ST-02", "Electrode Winding", 110),
    ("ST-03", "Assembly & Welding", 95),   # Intentionally tighter bottleneck capacity
    ("ST-04", "Electrolyte Filling", 115),
    ("ST-05", "Formation & Grading", 105),
]

SHIFTS = [
    ("S1", "Early (06:00-14:00)"),
    ("S2", "Late (14:00-22:00)"),
    ("S3", "Night (22:00-06:00)"),
]

PARTS = [
    ("PRT-101", "Anode Foil Roll", "ST-01", 4200, 380, 4),
    ("PRT-102", "Cathode Foil Roll", "ST-01", 3900, 360, 5),
    ("PRT-103", "Separator Film", "ST-02", 2600, 340, 6),
    ("PRT-104", "Busbar & Tab Kit", "ST-03", 1450, 310, 5),
    ("PRT-105", "Electrolyte Solution (L)", "ST-04", 1900, 330, 4),
]


def init_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS production_logs;
        DROP TABLE IF EXISTS inventory_logs;
        DROP TABLE IF EXISTS stations;
        DROP TABLE IF EXISTS parts;

        CREATE TABLE stations (
            station_id TEXT PRIMARY KEY,
            station_name TEXT NOT NULL,
            target_units_per_shift INTEGER NOT NULL
        );

        CREATE TABLE parts (
            part_id TEXT PRIMARY KEY,
            part_name TEXT NOT NULL,
            station_id TEXT NOT NULL,
            reorder_point INTEGER NOT NULL,
            lead_time_days INTEGER NOT NULL,
            FOREIGN KEY (station_id) REFERENCES stations(station_id)
        );

        CREATE TABLE production_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            shift_id TEXT NOT NULL,
            shift_name TEXT NOT NULL,
            station_id TEXT NOT NULL,
            planned_units INTEGER NOT NULL,
            actual_units INTEGER NOT NULL,
            scrap_units INTEGER NOT NULL,
            downtime_mins INTEGER NOT NULL,
            FOREIGN KEY (station_id) REFERENCES stations(station_id)
        );

        CREATE TABLE inventory_logs (
            inv_id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            part_id TEXT NOT NULL,
            station_id TEXT NOT NULL,
            opening_stock INTEGER NOT NULL,
            daily_consumption INTEGER NOT NULL,
            replenishment_received INTEGER NOT NULL,
            closing_stock INTEGER NOT NULL,
            FOREIGN KEY (part_id) REFERENCES parts(part_id),
            FOREIGN KEY (station_id) REFERENCES stations(station_id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection, days: int = 21, seed: int = 42) -> None:
    rng = random.Random(seed)
    cur = conn.cursor()

    cur.executemany(
        "INSERT INTO stations (station_id, station_name, target_units_per_shift) VALUES (?, ?, ?)",
        STATIONS,
    )
    cur.executemany(
        "INSERT INTO parts (part_id, part_name, station_id, reorder_point, lead_time_days) VALUES (?, ?, ?, ?, ?)",
        [(p[0], p[1], p[2], p[3], p[4]) for p in PARTS],
    )

    start_date = datetime(2026, 11, 16)
    stock_tracker = {p[0]: p[3] for p in PARTS}

    for day_idx in range(days):
        current_date = (start_date + timedelta(days=day_idx)).strftime("%Y-%m-%d")

        # Simulate daily part usage and periodic deliveries
        for part_id, _, station_id, _, base_usage, lead_time in PARTS:
            opening = stock_tracker[part_id]
            consumption = int(base_usage * rng.uniform(0.85, 1.15))
            delivery = 0
            if day_idx > 0 and day_idx % lead_time == 0:
                delivery = int(base_usage * lead_time * rng.uniform(0.95, 1.1))

            closing = max(0, opening - consumption + delivery)
            stock_tracker[part_id] = closing

            cur.execute(
                """
                INSERT INTO inventory_logs (
                    log_date, part_id, station_id, opening_stock,
                    daily_consumption, replenishment_received, closing_stock
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (current_date, part_id, station_id, opening, consumption, delivery, closing),
            )

        # Simulate shift-level production per station
        for shift_id, shift_name in SHIFTS:
            for station_id, _, target in STATIONS:
                planned = target
                # ST-03 has slightly higher downtime & scrap variance to create a clear bottleneck
                if station_id == "ST-03":
                    downtime = int(rng.triangular(10, 95, 45))
                    scrap_rate = rng.uniform(0.02, 0.065)
                else:
                    downtime = int(rng.triangular(5, 65, 20))
                    scrap_rate = rng.uniform(0.008, 0.035)

                availability_factor = max(0.55, 1.0 - (downtime / 480.0))
                gross_output = int(planned * availability_factor * rng.uniform(0.92, 1.03))
                actual = min(planned, gross_output)
                scrap = int(actual * scrap_rate)

                cur.execute(
                    """
                    INSERT INTO production_logs (
                        log_date, shift_id, shift_name, station_id,
                        planned_units, actual_units, scrap_units, downtime_mins
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (current_date, shift_id, shift_name, station_id, planned, actual, scrap, downtime),
                )

    conn.commit()


if __name__ == "__main__":
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    try:
        init_db(connection)
        populate_data(connection)
        print(f"Database created successfully at: {DB_PATH}")
    finally:
        connection.close()