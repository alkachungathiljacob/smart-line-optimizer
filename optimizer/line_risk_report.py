import os
import sqlite3

BASE_DIR = os.path.join(
    os.path.expanduser("~"),
    "OneDrive",
    "Desktop",
    "smart-line-optimizer",
)
DB_PATH = os.path.join(BASE_DIR, "data", "sample_factory.db")


def print_report(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        print("=== TOP DAILY BOTTLENECKS (RANK 1 DAYS) ===")
        top_bn = conn.execute(
            """
            SELECT log_date, station_id, station_name, attainment_pct, downtime_mins, scrap_units
            FROM v_daily_bottlenecks
            WHERE bottleneck_rank = 1
            ORDER BY log_date DESC
            LIMIT 7
            """
        ).fetchall()
        for row in top_bn:
            print(
                f"{row[0]} | {row[1]} ({row[2]}) | Attain: {row[3]:.1f}% | "
                f"Downtime: {row[4]}m | Scrap: {row[5]}"
            )

        print("\n=== INVENTORY BELOW REORDER POINT (LOWEST DAYS OF SUPPLY) ===")
        low_inv = conn.execute(
            """
            SELECT log_date, part_id, part_name, station_id, closing_stock, reorder_point, days_of_supply
            FROM v_inventory_health
            WHERE stock_status = 'Below Reorder Point'
            ORDER BY days_of_supply ASC, log_date DESC
            LIMIT 10
            """
        ).fetchall()
        for row in low_inv:
            print(
                f"{row[0]} | {row[1]} ({row[2]}) @ {row[3]} | "
                f"Stock: {row[4]}/{row[5]} | DOS: {row[6]:.1f}d"
            )
    finally:
        conn.close()


if __name__ == "__main__":
    print_report(DB_PATH)