-- GMT 352 Final Project: Smart Waste Container Monitoring System (Ankara)
-- PostGIS-Compatible Relational & Geospatial Database Schema
-- Matches er_diagram.png (7 Entities, EPSG:4326)

CREATE EXTENSION IF NOT EXISTS postgis;

DROP TABLE IF EXISTS collection_record CASCADE;
DROP TABLE IF EXISTS alert CASCADE;
DROP TABLE IF EXISTS measurement CASCADE;
DROP TABLE IF EXISTS sensor CASCADE;
DROP TABLE IF EXISTS container CASCADE;
DROP TABLE IF EXISTS driver CASCADE;
DROP TABLE IF EXISTS neighborhood CASCADE;

-- 1. NEIGHBORHOOD (Polygon boundaries)
CREATE TABLE neighborhood (
    neighborhood_id  SERIAL PRIMARY KEY,
    name             VARCHAR(100) NOT NULL,
    district_name    VARCHAR(80)  NOT NULL,
    population       INTEGER      NOT NULL CHECK (population > 0),
    boundary_polygon GEOMETRY(Polygon, 4326) NOT NULL
);

-- 2. CONTAINER (Point locations)
CREATE TABLE container (
    container_id    SERIAL PRIMARY KEY,
    neighborhood_id INTEGER NOT NULL REFERENCES neighborhood(neighborhood_id) ON DELETE RESTRICT,
    waste_type      VARCHAR(20) NOT NULL CHECK (waste_type IN ('residual', 'plastic', 'paper', 'glass')),
    capacity_liters NUMERIC(6,2) NOT NULL CHECK (capacity_liters > 0),
    status          VARCHAR(20) NOT NULL CHECK (status IN ('active', 'maintenance')),
    location        GEOMETRY(Point, 4326) NOT NULL
);

-- 3. SENSOR (1:1 with container)
CREATE TABLE sensor (
    sensor_id      SERIAL PRIMARY KEY,
    container_id   INTEGER UNIQUE NOT NULL REFERENCES container(container_id) ON DELETE CASCADE,
    model          VARCHAR(50) NOT NULL,
    installed_date DATE NOT NULL,
    battery_level  NUMERIC(5,2) NOT NULL CHECK (battery_level BETWEEN 0 AND 100),
    sensor_status  VARCHAR(20) NOT NULL CHECK (sensor_status IN ('active', 'fault', 'offline'))
);

-- 4. MEASUREMENT (Time-series IoT readings)
CREATE TABLE measurement (
    measurement_id SERIAL PRIMARY KEY,
    sensor_id      INTEGER NOT NULL REFERENCES sensor(sensor_id) ON DELETE CASCADE,
    recorded_at    TIMESTAMP NOT NULL,
    fill_level_pct NUMERIC(5,2) NOT NULL CHECK (fill_level_pct BETWEEN 0 AND 100),
    temperature_c  NUMERIC(5,2) NOT NULL,
    battery_pct    NUMERIC(5,2) NOT NULL CHECK (battery_pct BETWEEN 0 AND 100)
);

-- 5. ALERT (Triggered by overflow, fault, or low battery)
CREATE TABLE alert (
    alert_id     SERIAL PRIMARY KEY,
    container_id INTEGER NOT NULL REFERENCES container(container_id) ON DELETE CASCADE,
    sensor_id    INTEGER NOT NULL REFERENCES sensor(sensor_id) ON DELETE CASCADE,
    alert_type   VARCHAR(20) NOT NULL CHECK (alert_type IN ('overflow', 'fault', 'low_battery')),
    severity     VARCHAR(20) NOT NULL CHECK (severity IN ('low', 'medium', 'critical')),
    status       VARCHAR(20) NOT NULL CHECK (status IN ('open', 'assigned', 'resolved')),
    created_at   TIMESTAMP NOT NULL
);

-- 6. DRIVER (Collection truck operators)
CREATE TABLE driver (
    driver_id     SERIAL PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    license_no    VARCHAR(30)  UNIQUE NOT NULL,
    vehicle_plate VARCHAR(20)  NOT NULL,
    shift         VARCHAR(20)  NOT NULL CHECK (shift IN ('morning', 'afternoon', 'night'))
);

-- 7. COLLECTION_RECORD (Operational pickups linked to controlled facilities for SDG 11.6.1)
CREATE TABLE collection_record (
    record_id           SERIAL PRIMARY KEY,
    container_id        INTEGER NOT NULL REFERENCES container(container_id) ON DELETE RESTRICT,
    driver_id           INTEGER NOT NULL REFERENCES driver(driver_id) ON DELETE RESTRICT,
    collected_at        TIMESTAMP NOT NULL,
    collected_weight_kg NUMERIC(7,2) NOT NULL CHECK (collected_weight_kg > 0),
    facility_type       VARCHAR(20) NOT NULL CHECK (facility_type IN ('landfill', 'recycling', 'transfer'))
);

-- Spatial and Temporal Indexes
CREATE INDEX idx_neighborhood_geom ON neighborhood USING GIST (boundary_polygon);
CREATE INDEX idx_container_geom    ON container    USING GIST (location);
CREATE INDEX idx_measurement_time  ON measurement (recorded_at);
CREATE INDEX idx_alert_status      ON alert (status, severity);
CREATE INDEX idx_collection_time   ON collection_record (collected_at);