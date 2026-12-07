import requests
import os
from dotenv import load_dotenv
from supabase import create_client

# Video link - https://youtu.be/Zhya9HVRKRA

load_dotenv()
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# Step 1: Extract
url = "https://archive-api.open-meteo.com/v1/archive"
params = {
    "latitude": 33.32,  #I have selected Celina,TX city
    "longitude": -96.78,
    "start_date": "2023-01-01",
    "end_date":   "2023-12-31",
    "daily": [
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
        "wind_speed_10m_max",
    ],
    "timezone": "America/New_York",
}

response = requests.get(url, params=params)
response.raise_for_status()
data = response.json()
# Print a summary of the response
print("=== Open-Meteo Historical Weather Summary ===")
print(f"Location: ({data['latitude']}, {data['longitude']})")
print(f"Timezone: {data['timezone']}")
print(f"Elevation: {data.get('elevation')} m")

daily = data["daily"]

print(f"Records returned: {len(daily['time'])}")
print(f"Date range: {daily['time'][0]} to {daily['time'][-1]}")

print("\nSample data:")
print(f"Max temperature on first day: {daily['temperature_2m_max'][0]}")
print(f"Min temperature on first day: {daily['temperature_2m_min'][0]}")
print(f"Precipitation on first day: {daily['precipitation_sum'][0]}")
print(f"Max wind speed on first day: {daily['wind_speed_10m_max'][0]}")

# Step 2: Transform
daily = data["daily"]

records = [
    {
        "date":               daily["time"][i],
        "temperature_2m_max": daily["temperature_2m_max"][i],
        "temperature_2m_min": daily["temperature_2m_min"][i],
        "precipitation_sum":  daily["precipitation_sum"][i],
        "wind_speed_10m_max": daily["wind_speed_10m_max"][i],
    }
    for i in range(len(daily["time"]))
]

print(f"\nPrepared {len(records)} records")
print("First record:", records[0])
print("Last record:", records[-1])

# Comment on expected count: 365 records for 2023 (not a leap year). A mismatch might come from missing days 
# or API gaps — a student getting exactly 365 is the clean case.

# Step 3: Load
# --- Load ---
db_response = (
    supabase.table("weather_raw")
    .upsert(records, on_conflict="date")
    .execute()
)
print(f"\nUpserted {len(db_response.data)} rows into weather_raw")

# Idempotency Check:
# Running the upsert multiple times with the same source data does not
# increase the number of rows in weather_raw. Existing records are updated
# and new records are inserted only when they do not already exist.
# Because the row count remains unchanged after a second run, the load
# process is idempotent.

# Step 4: Verify
# 1. Total row count
count_response = supabase.table("weather_raw").select("date", count="exact").execute()
print(f"Total rows in weather_raw: {count_response.count}")

# 2. Earliest and latest dates
earliest = (
    supabase.table("weather_raw")
    .select("date")
    .order("date")
    .limit(1)
    .execute()
)

latest = (
    supabase.table("weather_raw")
    .select("date")
    .order("date", desc=True)
    .limit(1)
    .execute()
)

print(f"Earliest date: {earliest.data[0]['date']}")
print(f"Latest date: {latest.data[0]['date']}")

# 3. Row for 2023-07-04
july4 = (
    supabase.table("weather_raw")
    .select("*")
    .eq("date", "2023-07-04")
    .execute()
)

print("Record for 2023-07-04:")
print(july4.data[0])