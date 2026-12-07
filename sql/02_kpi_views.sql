-- 1. Station performance, scrap rate, and attainment
CREATE VIEW IF NOT EXISTS v_station_performance AS
SELECT
    s.station_id,
    s.station_name,
    s.target_units_per_shift,
    COUNT(*) AS shift_runs,
    SUM(p.planned_units) AS total_planned_units,
    SUM(p.actual_units) AS total_actual_units,
    SUM(p.scrap_units) AS total_scrap_units,
    SUM(p.downtime_mins) AS total_downtime_mins,
    ROUND(100.0 * SUM(p.actual_units) / NULLIF(SUM(p.planned_units), 0), 2) AS plan_attainment_pct,
    ROUND(100.0 * SUM(p.scrap_units) / NULLIF(SUM(p.actual_units), 0), 2) AS scrap_rate_pct,
    ROUND(AVG(p.downtime_mins), 1) AS avg_downtime_mins_per_shift
FROM production_logs p
JOIN stations s ON p.station_id = s.station_id
GROUP BY s.station_id, s.station_name, s.target_units_per_shift;

-- 2. Daily bottleneck ranking (lowest attainment & highest downtime per day)
CREATE VIEW IF NOT EXISTS v_daily_bottlenecks AS
WITH daily_station AS (
    SELECT
        p.log_date,
        p.station_id,
        s.station_name,
        SUM(p.planned_units) AS planned_units,
        SUM(p.actual_units) AS actual_units,
        SUM(p.scrap_units) AS scrap_units,
        SUM(p.downtime_mins) AS downtime_mins,
        ROUND(100.0 * SUM(p.actual_units) / NULLIF(SUM(p.planned_units), 0), 2) AS attainment_pct
    FROM production_logs p
    JOIN stations s ON p.station_id = s.station_id
    GROUP BY p.log_date, p.station_id, s.station_name
)
SELECT
    *,
    RANK() OVER (PARTITION BY log_date ORDER BY attainment_pct ASC, downtime_mins DESC) AS bottleneck_rank
FROM daily_station;

-- 3. Inventory days of supply & stockout risk
CREATE VIEW IF NOT EXISTS v_inventory_health AS
SELECT
    i.log_date,
    i.part_id,
    pt.part_name,
    i.station_id,
    s.station_name,
    i.closing_stock,
    i.daily_consumption,
    pt.reorder_point,
    pt.lead_time_days,
    ROUND(1.0 * i.closing_stock / NULLIF(i.daily_consumption, 0), 1) AS days_of_supply,
    CASE
        WHEN i.closing_stock <= pt.reorder_point THEN 'Below Reorder Point'
        WHEN (1.0 * i.closing_stock / NULLIF(i.daily_consumption, 0)) <= pt.lead_time_days THEN 'Low Days of Supply'
        ELSE 'Healthy'
    END AS stock_status
FROM inventory_logs i
JOIN parts pt ON i.part_id = pt.part_id
JOIN stations s ON i.station_id = s.station_id;