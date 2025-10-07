# src/create_db.py
import sqlite3
import pandas as pd
from pathlib import Path

# -----------------------------
# 1. Paths
# -----------------------------
# Base directory is the project root
BASE_DIR = Path(__file__).resolve().parent.parent

# Path to cleaned CSV
csv_path = BASE_DIR / "data" / "clean" / "traffic_stops_cleaned.csv"

# Path to SQLite database
db_path = BASE_DIR / "traffic_stops.db"

# -----------------------------
# 2. Check CSV exists
# -----------------------------
if not csv_path.is_file():
    raise FileNotFoundError(f"CSV file not found: {csv_path}")

# -----------------------------
# 3. Load CSV
# -----------------------------
data = pd.read_csv(csv_path)

# Optional: Strip column names to remove whitespace issues
data.columns = data.columns.str.strip()

# -----------------------------
# 4. Connect to SQLite
# -----------------------------
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# -----------------------------
# 5. Create table
# -----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS traffic_stops (
    stop_date TEXT,
    stop_time TEXT,
    country_name TEXT,
    driver_gender TEXT,
    driver_age_raw INTEGER,
    driver_age INTEGER,
    driver_race TEXT,
    violation_raw TEXT,
    violation TEXT,
    search_conducted INTEGER,
    search_type TEXT,
    stop_outcome TEXT,
    is_arrested INTEGER,
    stop_duration TEXT,
    drugs_related_stop INTEGER,
    vehicle_number TEXT
)
""")

# -----------------------------
# 6. Insert data into table
# -----------------------------
data.to_sql('traffic_stops', conn, if_exists='replace', index=False)

# -----------------------------
# 7. Commit & Close
# -----------------------------
conn.commit()
conn.close()

print(f"✅ Database created successfully at: {db_path}")
print(f"✅ Inserted {len(data)} rows from CSV: {csv_path}")
