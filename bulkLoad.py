import pandas as pd
import mysql.connector

# ---------- CONFIGURATION ----------
CSV_FILE = "Argo_details_2001.csv"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "te31357",
    "database": "AgroSIH"
}

# ---------- STEP 1: READ CSV ----------
df = pd.read_csv(CSV_FILE)

# ✅ Rename columns to match staging_observations table
df.columns = [
    "obs_id", "depth", "depth_flag",
    "temperature", "temperature_flag",
    "salinity", "salinity_flag",
    "density", "density_flag"
]

print(f"Loaded {len(df)} rows from {CSV_FILE}")

# ---------- STEP 2: CONNECT TO MYSQL ----------
conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor()

# ---------- STEP 3: INSERT INTO STAGING ----------
insert_query = """
INSERT INTO staging_observations (
    obs_id, depth, depth_flag,
    temperature, temperature_flag,
    salinity, salinity_flag,
    density, density_flag
) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""

# Convert DataFrame to list of tuples for bulk insert
data = [tuple(x) for x in df.to_numpy()]

cursor.executemany(insert_query, data)
conn.commit()

print(f"Inserted {cursor.rowcount} rows into staging_observations")

# ---------- STEP 4: CLOSE CONNECTION ----------
cursor.close()
conn.close()
