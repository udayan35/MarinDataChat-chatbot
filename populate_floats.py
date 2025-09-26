import mysql.connector
import pandas as pd

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "te31357",
    "database": "AgroSIH"
}

# Read CSV
df = pd.read_csv("ARGO_OBSERVATIONS.csv")

# --- FIX COLUMN SWAP ---
df.rename(columns={"wmo_id": "deployed_country", "deployed_country": "wmo_id"}, inplace=True)

# Convert wmo_id to INT (important, because it was previously text)
df["wmo_id"] = df["wmo_id"].astype(int)

# Connect to DB
conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor()

insert_sql = """
INSERT INTO FLOATS (wmo_id, first_obs_date, latitude, longitude, no_of_profiles, status, deployed_country)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    first_obs_date = VALUES(first_obs_date),
    latitude = VALUES(latitude),
    longitude = VALUES(longitude),
    no_of_profiles = VALUES(no_of_profiles),
    status = VALUES(status),
    deployed_country = VALUES(deployed_country)
"""

for _, row in df.iterrows():
    cursor.execute(insert_sql, (
        row["wmo_id"],
        row["first_obs_date"],
        row["latitude"],
        row["longitude"],
        row["no_of_profiles"],
        row["status"],
        row["deployed_country"]
    ))

conn.commit()
conn.close()

print("✅ FLOATS table populated successfully with correct column mapping!")
