# Smart Line & Inventory Bottleneck Analyzer

An end-to-end production scheduling, bottleneck diagnostics, and inventory-risk analysis project built in Python, SQLite, and Google OR-Tools (CP-SAT). Designed to model multi-station manufacturing lines, quantify bottleneck relief scenarios, and surface component stockout risks before they starve downstream stations.

## Project Structure

smart-line-optimizer/
├── data/
│   ├── sample_factory.db        # SQLite factory operational & inventory database
│   └── optimized_schedule.csv   # Exported Baseline vs. Relieved shift schedules
├── sql/
│   └── apply_views.py           # Creates and verifies analytical SQL views
├── optimizer/
│   ├── schedule_optimizer.py    # OR-Tools CP-SAT shift scheduler & what-if runner
│   └── line_risk_report.py      # Surfaces top daily bottlenecks & low-DOS inventory
└── README.md

## Architecture & SQL KPI Views

sql/apply_views.py builds three analytical SQLite views over data/sample_factory.db:

* *v_station_performance*: Aggregates station-level baseline targets (target_units_per_shift), shift runs, planned/actual/scrap units, downtime minutes, plan attainment (%), scrap rate (%), and average downtime per shift across ST-01 through ST-05.
* *v_daily_bottlenecks*: Ranks daily station performance (bottleneck_rank) using attainment_pct, downtime_mins, scrap_units, and planned vs. actual throughput.
* *v_inventory_health*: Monitors closing_stock, daily_consumption, reorder_point, lead_time_days, days_of_supply (DOS), and stock_status (e.g., Below Reorder Point) by part and station.

## CP-SAT Optimization & Bottleneck Findings

optimizer/schedule_optimizer.py models 3-shift (S1, S2, S3) production across stations ST-01–ST-05 using Google OR-Tools CpModel:

* *Decision Variables & Constraints*: Integer shift schedules per station/shift subject to minimum 3-shift demand (>= 85% of 3 × shift_target), per-shift capacity ceilings (<= 110% of shift_target), and sequential line flow-balance caps (curr <= prev + 120).
* *Primary Bottleneck (ST-03 — Assembly & Welding): Anchors baseline 3-shift output at **1,794 units* (ST-03 capped at 104 units/shift, 312 total), matching daily rank-1 bottleneck logs (83.5%–84.2% attainment and 131–174 downtime minutes on 2026-12-03 to 2026-12-06).
* *What-If Scenario (ST-03 +15% Capacity): Increasing ST-03 capacity by 15% raises total 3-shift output from **1,794 to 1,839 units (+45 units / +2.51%)*, with all +45 incremental units realized directly at ST-03 (312 → 357) and exported to data/optimized_schedule.csv.
* *Inventory Risk Coupling (line_risk_report.py): Flags severe supply risk at ST-03 on PRT-104 (*Busbar & Tab Kit, dropping to 0.0 days of supply on 2026-11-20 and 0.3–1.8 DOS across critical dates), highlighting why capacity relief must be paired with material replenishment.

## How to Run

# 1. Create and verify SQL KPI views
python sql/apply_views.py

# 2. Run Baseline vs. ST-03 (+15%) CP-SAT optimizer and export CSV
python optimizer/schedule_optimizer.py

# 3. Print top daily bottlenecks and below-reorder-point inventory risks
python optimizer/line_risk_report.py

## Resume / CV Bullet Points

* Built an end-to-end *Smart Line & Inventory Bottleneck Analyzer* in Python, SQLite, and Google OR-Tools (CP-SAT) to optimize 3-shift production schedules across five manufacturing stations and evaluate bottleneck relief scenarios.
* Engineered SQL analytical views (v_station_performance, v_daily_bottlenecks, v_inventory_health) to track attainment, downtime, bottleneck rank, and days of supply, identifying ST-03 (Assembly & Welding) as the binding line bottleneck.
* Modeled shift-level capacity, 3-shift demand, and flow-balance constraints in CP-SAT, quantifying a *+45 unit (+2.51%)* 3-shift throughput gain (1,794 → 1,839 units) from a +15% capacity relief on ST-03 while cross-checking low-DOS parts (PRT-104) to prevent material starvation.
*