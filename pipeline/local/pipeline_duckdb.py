"""
Local replication of the Hadoop pipeline (Hive + Pig) using DuckDB.
No Hadoop / Cloudera VM needed.

  Hive step : load the 5 CSVs, build avg_mileage and driver_mileage
  Pig step  : riskfactor = abnormal events / total miles * 1,000,000

Usage (from the repo root):
    pip install duckdb
    python pipeline/local/pipeline_duckdb.py
Outputs one CSV per table into data/processed/ and zips them as
data/processed/ANT_pipeline_export.zip (the input the notebook expects).
"""
import os, zipfile, duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW, OUT = os.path.join(ROOT, "data", "raw"), os.path.join(ROOT, "data", "processed")
os.makedirs(OUT, exist_ok=True)
con = duckdb.connect()

# ---- Hive section 2-3: create + load base tables ----
for t in ["drivers", "trucks", "driver_truck_assignments", "geolocation", "truck_mileage"]:
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{os.path.join(RAW, t + '.csv')}', header=true, all_varchar=false)")

# ---- Hive section 4: derived tables (same SQL as ant_risk_factor.sql) ----
con.execute("CREATE TABLE avg_mileage AS SELECT truckid, AVG(mpg) AS avgmpg FROM truck_mileage GROUP BY truckid")
con.execute("CREATE TABLE driver_mileage AS SELECT driverid, CAST(SUM(miles) AS BIGINT) AS totmiles FROM truck_mileage GROUP BY driverid")

# ---- Pig script (risk_factor.pig) written as SQL ----
con.execute("""
CREATE TABLE riskfactor AS
SELECT e.driverid,
       e.events,
       m.totmiles,
       CAST(e.events AS DOUBLE) / m.totmiles * 1000000 AS riskfactor
FROM  (SELECT driverid, COUNT(*) AS events
       FROM geolocation WHERE event <> 'normal'
       GROUP BY driverid) e
JOIN   driver_mileage m ON e.driverid = m.driverid
ORDER BY e.driverid
""")

tables = ["drivers", "trucks", "driver_truck_assignments", "geolocation", "truck_mileage",
          "avg_mileage", "driver_mileage", "riskfactor"]
for t in tables:
    con.execute(f"COPY (SELECT * FROM {t}) TO '{os.path.join(OUT, t + '.csv')}' (HEADER, DELIMITER ',')")

with zipfile.ZipFile(os.path.join(OUT, "ANT_pipeline_export.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for t in tables:
        z.write(os.path.join(OUT, t + ".csv"), f"ANT_pipeline_export/{t}.csv")

print(con.execute("""SELECT driverid, events, totmiles, ROUND(riskfactor, 2) AS riskfactor
                     FROM riskfactor ORDER BY riskfactor DESC LIMIT 7""").df().to_string(index=False))
n = con.execute("SELECT COUNT(*) FROM riskfactor WHERE riskfactor >= 7").fetchone()[0]
print(f"\nDrivers at or above the 7.0 alert threshold: {n}")
