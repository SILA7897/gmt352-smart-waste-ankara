-- GMT 352 Final Project: Smart Waste Container Monitoring System (Ankara)
-- 6 Sample Analytical & Spatial PostGIS Queries Supporting Project Use-Cases & SDG 11.6.1

-- Query 1 (Row Count Verification): Confirm >= 200 rows per table
SELECT 'neighborhood'      AS table_name, COUNT(*) AS row_count FROM neighborhood
UNION ALL SELECT 'container',         COUNT(*) FROM container
UNION ALL SELECT 'sensor',            COUNT(*) FROM sensor
UNION ALL SELECT 'measurement',       COUNT(*) FROM measurement
UNION ALL SELECT 'alert',             COUNT(*) FROM alert
UNION ALL SELECT 'driver',            COUNT(*) FROM driver
UNION ALL SELECT 'collection_record', COUNT(*) FROM collection_record;

-- Query 2 (SDG 11.6.1 Indicator - Total Waste Collected by Facility & Category)
-- Supports: Municipality Manager evaluating controlled waste & recycling share
SELECT
    c.waste_type,
    cr.facility_type,
    COUNT(cr.record_id)                     AS pickup_count,
    ROUND(SUM(cr.collected_weight_kg), 2)   AS total_weight_kg,
    ROUND(AVG(cr.collected_weight_kg), 2)   AS avg_pickup_kg
FROM collection_record cr
JOIN container c ON cr.container_id = c.container_id
GROUP BY c.waste_type, cr.facility_type
ORDER BY total_weight_kg DESC;

-- Query 3 (Spatial Containment - Open Critical Overflow Alerts by District)
-- Supports: Operations Dispatcher prioritizing high-risk districts
SELECT
    n.district_name,
    COUNT(a.alert_id) AS open_critical_alerts
FROM alert a
JOIN container c ON a.container_id = c.container_id
JOIN neighborhood n ON ST_Contains(n.boundary_polygon, c.location)
WHERE a.status = 'open'
  AND a.severity = 'critical'
  AND a.alert_type = 'overflow'
GROUP BY n.district_name
ORDER BY open_critical_alerts DESC;

-- Query 4 (Spatial Proximity - Nearby Active Containers Within 1,500 m of Kizilay Square)
-- Supports: Citizen finding the nearest available waste or recycling container
SELECT
    c.container_id,
    c.waste_type,
    n.district_name,
    ROUND(
        ST_Distance(
            c.location::geography,
            ST_SetSRID(ST_MakePoint(32.8543, 39.9208), 4326)::geography
        )::numeric, 1
    ) AS distance_meters
FROM container c
JOIN neighborhood n ON c.neighborhood_id = n.neighborhood_id
WHERE c.status = 'active'
  AND ST_DWithin(
        c.location::geography,
        ST_SetSRID(ST_MakePoint(32.8543, 39.9208), 4326)::geography,
        1500
  )
ORDER BY distance_meters ASC
LIMIT 10;

-- Query 5 (Maintenance Priority - Sensors with Fault Status or Low Battery < 25%)
-- Supports: Maintenance Technician scheduling repairs
SELECT
    s.sensor_id,
    c.container_id,
    n.district_name,
    s.model,
    s.battery_level,
    s.sensor_status
FROM sensor s
JOIN container c ON s.container_id = c.container_id
JOIN neighborhood n ON c.neighborhood_id = n.neighborhood_id
WHERE s.sensor_status IN ('fault', 'offline')
   OR s.battery_level < 25.0
ORDER BY s.battery_level ASC
LIMIT 15;

-- Query 6 (Fleet Performance - Top Collection Shifts & Total Waste Hauled)
-- Supports: Operations Dispatcher & Municipality Manager workforce planning
SELECT
    d.shift,
    COUNT(cr.record_id)                   AS total_collections,
    ROUND(SUM(cr.collected_weight_kg), 2) AS total_weight_kg,
    ROUND(AVG(cr.collected_weight_kg), 2) AS avg_weight_per_pickup
FROM collection_record cr
JOIN driver d ON cr.driver_id = d.driver_id
GROUP BY d.shift
ORDER BY total_weight_kg DESC;