"""
GMT 352 Final Project: Smart Waste Container Monitoring System (Ankara)
Generates >= 200 consistent rows PER TABLE (220 rows each = 1,540 total rows)
with realistic Ankara bounding-box coordinates (EPSG:4326).

Outputs:
  - insert_data.sql  (PostGIS-compatible INSERT statements)
  - smart_waste_ankara.db (SQLite verification database to inspect outputs immediately)
"""

import random
import sqlite3
from datetime import datetime, timedelta

random.seed(42)

ROWS_PER_TABLE = 220

DISTRICTS = [
    ("Cankaya", 39.88, 39.94, 32.81, 32.90),
    ("Yenimahalle", 39.94, 40.00, 32.74, 32.84),
    ("Kecioren", 39.96, 40.03, 32.83, 32.91),
    ("Pursaklar", 40.01, 40.05, 32.88, 32.95),
    ("Altindag", 39.93, 39.98, 32.85, 32.93),
    ("Mamak", 39.89, 39.95, 32.90, 32.98),
    ("Etimesgut", 39.92, 39.99, 32.65, 32.75),
]

WASTE_TYPES = ["residual", "plastic", "paper", "glass"]
CAPACITIES = [660.0, 800.0, 1100.0, 1500.0]
SENSOR_MODELS = ["EcoSense-U20", "SmartBin-Pro3", "WasteTrack-IoT1", "TerraFill-X4"]
FACILITY_TYPES = ["landfill", "recycling", "transfer"]
SHIFTS = ["morning", "afternoon", "night"]

FIRST_NAMES = [
    "Ahmet", "Mehmet", "Mustafa", "Ali", "Emre", "Burak", "Can", "Murat",
    "Serkan", "Hakan", "Ayse", "Fatma", "Zeynep", "Elif", "Merve", "Ece",
    "Selin", "Deniz", "Gokhan", "Kemal",
]
LAST_NAMES = [
    "Yilmaz", "Kaya", "Demir", "Celik", "Sahin", "Yildiz", "Ozturk", "Aydin",
    "Arslan", "Kilic", "Aslan", "Cetin", "Kara", "Koc", "Kurt", "Ozdemir",
]

BASE_DATE = datetime(2026, 11, 1, 6, 0, 0)


def make_square_polygon_wkt(lat, lon, half_size=0.006):
    p1 = f"{lon - half_size:.6f} {lat - half_size:.6f}"
    p2 = f"{lon + half_size:.6f} {lat - half_size:.6f}"
    p3 = f"{lon + half_size:.6f} {lat + half_size:.6f}"
    p4 = f"{lon - half_size:.6f} {lat + half_size:.6f}"
    return f"POLYGON(({p1}, {p2}, {p3}, {p4}, {p1}))"


def sql_str(val):
    return "'" + str(val).replace("'", "''") + "'"


def main():
    sql_lines = [
        "-- Auto-generated synthetic data for GMT 352 Smart Waste Monitoring (Ankara)",
        f"-- {ROWS_PER_TABLE} rows per table (total {ROWS_PER_TABLE * 7} rows)",
        "BEGIN;",
        "",
    ]

    # SQLite mirror DB for quick verification & query output screenshots
    conn = sqlite3.connect("smart_waste_ankara.db")
    cur = conn.cursor()
    cur.executescript("""
        DROP TABLE IF EXISTS collection_record;
        DROP TABLE IF EXISTS alert;
        DROP TABLE IF EXISTS measurement;
        DROP TABLE IF EXISTS sensor;
        DROP TABLE IF EXISTS container;
        DROP TABLE IF EXISTS driver;
        DROP TABLE IF EXISTS neighborhood;

        CREATE TABLE neighborhood (
            neighborhood_id INTEGER PRIMARY KEY,
            name TEXT, district_name TEXT, population INTEGER,
            center_lat REAL, center_lon REAL, boundary_wkt TEXT
        );
        CREATE TABLE container (
            container_id INTEGER PRIMARY KEY,
            neighborhood_id INTEGER, waste_type TEXT,
            capacity_liters REAL, status TEXT,
            lat REAL, lon REAL
        );
        CREATE TABLE sensor (
            sensor_id INTEGER PRIMARY KEY,
            container_id INTEGER UNIQUE, model TEXT,
            installed_date TEXT, battery_level REAL, sensor_status TEXT
        );
        CREATE TABLE measurement (
            measurement_id INTEGER PRIMARY KEY,
            sensor_id INTEGER, recorded_at TEXT,
            fill_level_pct REAL, temperature_c REAL, battery_pct REAL
        );
        CREATE TABLE alert (
            alert_id INTEGER PRIMARY KEY,
            container_id INTEGER, sensor_id INTEGER,
            alert_type TEXT, severity TEXT, status TEXT, created_at TEXT
        );
        CREATE TABLE driver (
            driver_id INTEGER PRIMARY KEY,
            full_name TEXT, license_no TEXT UNIQUE,
            vehicle_plate TEXT, shift TEXT
        );
        CREATE TABLE collection_record (
            record_id INTEGER PRIMARY KEY,
            container_id INTEGER, driver_id INTEGER,
            collected_at TEXT, collected_weight_kg REAL, facility_type TEXT
        );
    """)

    # 1. NEIGHBORHOOD (220 rows)
    nbh_centers = {}
    for i in range(1, ROWS_PER_TABLE + 1):
        district, lat_min, lat_max, lon_min, lon_max = DISTRICTS[(i - 1) % len(DISTRICTS)]
        name = f"{district} Mahalle {i:03d}"
        pop = random.randint(2500, 38000)
        lat = round(random.uniform(lat_min, lat_max), 6)
        lon = round(random.uniform(lon_min, lon_max), 6)
        wkt = make_square_polygon_wkt(lat, lon)
        nbh_centers[i] = (lat, lon)
        sql_lines.append(
            f"INSERT INTO neighborhood (neighborhood_id, name, district_name, population, boundary_polygon) "
            f"VALUES ({i}, {sql_str(name)}, {sql_str(district)}, {pop}, ST_GeomFromText({sql_str(wkt)}, 4326));"
        )
        cur.execute("INSERT INTO neighborhood VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (i, name, district, pop, lat, lon, wkt))

    # 2. CONTAINER (220 rows)
    for i in range(1, ROWS_PER_TABLE + 1):
        nbh_id = i  # guarantee every neighborhood has at least 1 container
        c_lat, c_lon = nbh_centers[nbh_id]
        lat = round(c_lat + random.uniform(-0.004, 0.004), 6)
        lon = round(c_lon + random.uniform(-0.004, 0.004), 6)
        w_type = random.choices(WASTE_TYPES, weights=[0.45, 0.25, 0.18, 0.12])[0]
        cap = random.choice(CAPACITIES)
        status = random.choices(["active", "maintenance"], weights=[0.90, 0.10])[0]
        sql_lines.append(
            f"INSERT INTO container (container_id, neighborhood_id, waste_type, capacity_liters, status, location) "
            f"VALUES ({i}, {nbh_id}, {sql_str(w_type)}, {cap}, {sql_str(status)}, ST_SetSRID(ST_MakePoint({lon}, {lat}), 4326));"
        )
        cur.execute("INSERT INTO container VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (i, nbh_id, w_type, cap, status, lat, lon))

    # 3. SENSOR (220 rows, 1:1 with container)
    for i in range(1, ROWS_PER_TABLE + 1):
        model = random.choice(SENSOR_MODELS)
        inst_date = (datetime(2024, 1, 1) + timedelta(days=random.randint(0, 650))).strftime("%Y-%m-%d")
        batt = round(random.uniform(12.0, 100.0), 2)
        s_status = "fault" if batt < 18 else random.choices(["active", "offline"], weights=[0.93, 0.07])[0]
        sql_lines.append(
            f"INSERT INTO sensor (sensor_id, container_id, model, installed_date, battery_level, sensor_status) "
            f"VALUES ({i}, {i}, {sql_str(model)}, {sql_str(inst_date)}, {batt}, {sql_str(s_status)});"
        )
        cur.execute("INSERT INTO sensor VALUES (?, ?, ?, ?, ?, ?)",
                    (i, i, model, inst_date, batt, s_status))

    # 4. MEASUREMENT (220 rows)
    for i in range(1, ROWS_PER_TABLE + 1):
        sensor_id = random.randint(1, ROWS_PER_TABLE)
        rec_time = (BASE_DATE + timedelta(hours=random.randint(0, 1200))).strftime("%Y-%m-%d %H:%M:%S")
        fill = round(random.uniform(5.0, 100.0), 2)
        temp = round(random.uniform(-2.0, 32.0), 2)
        batt = round(random.uniform(15.0, 100.0), 2)
        sql_lines.append(
            f"INSERT INTO measurement (measurement_id, sensor_id, recorded_at, fill_level_pct, temperature_c, battery_pct) "
            f"VALUES ({i}, {sensor_id}, {sql_str(rec_time)}, {fill}, {temp}, {batt});"
        )
        cur.execute("INSERT INTO measurement VALUES (?, ?, ?, ?, ?, ?)",
                    (i, sensor_id, rec_time, fill, temp, batt))

    # 5. ALERT (220 rows)
    for i in range(1, ROWS_PER_TABLE + 1):
        c_id = random.randint(1, ROWS_PER_TABLE)
        a_type = random.choices(["overflow", "fault", "low_battery"], weights=[0.65, 0.15, 0.20])[0]
        severity = "critical" if a_type == "overflow" and random.random() > 0.35 else random.choice(["low", "medium", "critical"])
        status = random.choices(["open", "assigned", "resolved"], weights=[0.30, 0.25, 0.45])[0]
        c_time = (BASE_DATE + timedelta(hours=random.randint(0, 1200))).strftime("%Y-%m-%d %H:%M:%S")
        sql_lines.append(
            f"INSERT INTO alert (alert_id, container_id, sensor_id, alert_type, severity, status, created_at) "
            f"VALUES ({i}, {c_id}, {c_id}, {sql_str(a_type)}, {sql_str(severity)}, {sql_str(status)}, {sql_str(c_time)});"
        )
        cur.execute("INSERT INTO alert VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (i, c_id, c_id, a_type, severity, status, c_time))

    # 6. DRIVER (220 rows)
    for i in range(1, ROWS_PER_TABLE + 1):
        full_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        lic = f"TR-06-{10000 + i}"
        plate = f"06 ABB {100 + i}"
        shift = random.choice(SHIFTS)
        sql_lines.append(
            f"INSERT INTO driver (driver_id, full_name, license_no, vehicle_plate, shift) "
            f"VALUES ({i}, {sql_str(full_name)}, {sql_str(lic)}, {sql_str(plate)}, {sql_str(shift)});"
        )
        cur.execute("INSERT INTO driver VALUES (?, ?, ?, ?, ?)",
                    (i, full_name, lic, plate, shift))

    # 7. COLLECTION_RECORD (220 rows)
    for i in range(1, ROWS_PER_TABLE + 1):
        c_id = random.randint(1, ROWS_PER_TABLE)
        d_id = random.randint(1, ROWS_PER_TABLE)
        col_time = (BASE_DATE + timedelta(hours=random.randint(0, 1200))).strftime("%Y-%m-%d %H:%M:%S")
        weight = round(random.uniform(45.0, 520.0), 2)
        facility = random.choices(FACILITY_TYPES, weights=[0.42, 0.38, 0.20])[0]
        sql_lines.append(
            f"INSERT INTO collection_record (record_id, container_id, driver_id, collected_at, collected_weight_kg, facility_type) "
            f"VALUES ({i}, {c_id}, {d_id}, {sql_str(col_time)}, {weight}, {sql_str(facility)});"
        )
        cur.execute("INSERT INTO collection_record VALUES (?, ?, ?, ?, ?, ?)",
                    (i, c_id, d_id, col_time, weight, facility))

    sql_lines.append("")
    sql_lines.append("COMMIT;")

    with open("insert_data.sql", "w", encoding="utf-8") as f:
        f.write("\n".join(sql_lines))

    conn.commit()
    print("Generated insert_data.sql and smart_waste_ankara.db successfully!")
    for tbl in ["neighborhood", "container", "sensor", "measurement", "alert", "driver", "collection_record"]:
        cnt = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"  {tbl}: {cnt} rows")
    conn.close()


if __name__ == "__main__":
    main()