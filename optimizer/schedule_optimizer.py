import csv
import os
import sqlite3
from ortools.sat.python import cp_model

BASE_DIR = os.path.join(
    os.path.expanduser("~"),
    "OneDrive",
    "Desktop",
    "smart-line-optimizer",
)
DB_PATH = os.path.join(BASE_DIR, "data", "sample_factory.db")
CSV_OUT_PATH = os.path.join(BASE_DIR, "data", "optimized_schedule.csv")


def load_station_capacities(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT station_id, station_name, target_units_per_shift
            FROM v_station_performance
            ORDER BY station_id
            """
        ).fetchall()
    finally:
        conn.close()
    return rows


def run_scenario(stations, multipliers=None, scenario_name="Baseline"):
    multipliers = multipliers or {}
    shifts = ["S1", "S2", "S3"]

    adjusted_stations = []
    for st_id, st_name, shift_target in stations:
        mult = multipliers.get(st_id, 1.0)
        adj_target = int(round(shift_target * mult))
        adjusted_stations.append((st_id, st_name, adj_target))

    model = cp_model.CpModel()

    sched = {}
    for st_id, st_name, shift_target in adjusted_stations:
        max_units = int(shift_target * 1.15)
        for sh in shifts:
            sched[(st_id, sh)] = model.NewIntVar(0, max_units, f"{scenario_name}{st_id}{sh}")

    for st_id, st_name, shift_target in adjusted_stations:
        base_shift_cap = int(shift_target)
        model.Add(sum(sched[(st_id, sh)] for sh in shifts) >= int(base_shift_cap * 3 * 0.85))
        for sh in shifts:
            model.Add(sched[(st_id, sh)] <= int(base_shift_cap * 1.10))

    station_ids = [s[0] for s in adjusted_stations]
    for i in range(1, len(station_ids)):
        prev_id = station_ids[i - 1]
        curr_id = station_ids[i]
        for sh in shifts:
            model.Add(sched[(curr_id, sh)] <= sched[(prev_id, sh)] + 120)

    model.Maximize(sum(sched.values()))

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"No feasible schedule found for scenario '{scenario_name}'.")

    rows_out = []
    station_totals = {}
    for st_id, st_name, _ in adjusted_stations:
        vals = [solver.Value(sched[(st_id, sh)]) for sh in shifts]
        station_totals[st_id] = sum(vals)
        for sh, v in zip(shifts, vals):
            rows_out.append(
                {
                    "scenario": scenario_name,
                    "station_id": st_id,
                    "station_name": st_name,
                    "shift": sh,
                    "scheduled_units": v,
                }
            )

    return {
        "name": scenario_name,
        "status": solver.StatusName(status),
        "total_units": int(solver.ObjectiveValue()),
        "station_totals": station_totals,
        "rows": rows_out,
        "stations": adjusted_stations,
    }


def save_schedule_csv(all_rows, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["scenario", "station_id", "station_name", "shift", "scheduled_units"],
        )
        writer.writeheader()
        writer.writerows(all_rows)


def main():
    stations = load_station_capacities(DB_PATH)
    baseline = run_scenario(stations, multipliers={}, scenario_name="Baseline")
    relieved = run_scenario(
        stations,
        multipliers={"ST-03": 1.15},
        scenario_name="ST03_Relieved_15pct",
    )

    gain = relieved["total_units"] - baseline["total_units"]
    gain_pct = (gain / baseline["total_units"]) * 100 if baseline["total_units"] else 0.0

    print(f"Baseline ({baseline['status']}): {baseline['total_units']} units")
    print(f"ST-03 +15% ({relieved['status']}): {relieved['total_units']} units")
    print(f"Net Throughput Gain: +{gain} units (+{gain_pct:.2f}%)\n")

    print(f"{'Station':<10} {'Name':<24} {'Base Tot':>9} {'Relieved':>9} {'Delta':>7}")
    print("-" * 63)
    for st_id, st_name, _ in stations:
        b_tot = baseline["station_totals"][st_id]
        r_tot = relieved["station_totals"][st_id]
        print(f"{st_id:<10} {st_name:<24} {b_tot:>9} {r_tot:>9} {r_tot - b_tot:>+7}")

    save_schedule_csv(baseline["rows"] + relieved["rows"], CSV_OUT_PATH)
    print(f"\nSaved schedule comparison to: {CSV_OUT_PATH}")


if __name__ == "__main__":
    main()