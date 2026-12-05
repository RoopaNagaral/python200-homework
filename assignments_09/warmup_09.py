import os
from datetime import date
from dotenv import load_dotenv
from supabase import create_client

# --- Supabase Connection ---
# Q1
"""
Two pieces needed: the Project URL and the anon (public) API key, both found in Project Settings → API. 
Should never be hardcoded because committing keys to a public repo exposes them (can be scraped in minutes) — 
load from environment/.env instead.
"""

# Q2

def get_client():
    load_dotenv()
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if not url or not key:
        raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in environment.")
    return create_client(url, key)

supabase = get_client()
#response = supabase.table("connection_test").select("*").execute()
#print(response.data)

# Q3
"""
RLS = Row Level Security, Postgres policies controlling which rows a user can read/write. 
Disabled here for course simplicity (single trusted user, no auth layer). Should stay enabled 
in any real multi-user app where users must only see their own data (e.g. a SaaS app with per-user records).
"""

# --- supabase-py CRUD ---
# Q1

def insert_test_record(supabase):
    record = {
        "date": date.today().isoformat(),
        "temperature_2m_max": 12.3,
        "temperature_2m_min": 4.1,
        "precipitation_sum":  0.0,
        "wind_speed_10m_max": 18.5,
    }

    response = supabase.table("weather_raw").insert(record).execute()
    return response.data
    
print(insert_test_record(supabase))

"""
Comment: running it twice fails — date is the PRIMARY KEY, so the second insert violates the unique constraint. 
Fix = use upsert (on conflict date) instead of insert.
"""

# Q2

def get_records_by_date_range(supabase, start, end):
    resp = supabase.table("weather_raw").select("*").gte("date", start).lte("date", end).execute()
    return resp.data    

print(get_records_by_date_range(supabase, "2026-11-30", "2026-12-02"))

# Q3

# insert adds new rows and errors on a duplicate key; upsert inserts or updates if the key already exists.
# Use insert for guaranteed-new records; upsert when re-running or when the row may already exist.
# safe_upsert upserts a list with on_conflict="date" and prints the affected row count:

records = [
    {"date": "2026-12-01", "temperature_2m_max": 12.3, "temperature_2m_min": 4.1, "precipitation_sum":  0.0,
            "wind_speed_10m_max": 18.5,},
    {"date": "2026-12-02", "temperature_2m_max": 9.7, "temperature_2m_min": 3.1, "precipitation_sum":  0.0,
            "wind_speed_10m_max": 20.5,},
]
 
def safe_upsert(supabase, records):
    resp = supabase.table("weather_raw").upsert(records, on_conflict="date").execute()
    print(f"Upserted {len(resp.data)} rows")    
    
safe_upsert(supabase, records)

# --- Idempotency ---
# Q1
"""
Idempotency = running the operation N times has the same effect as running it once. 
Matters because pipelines fail/retry and re-run. Concrete non-idempotent failure: a script using insert 
crashes halfway, is restarted, and either errors on the already-inserted rows or creates duplicates — 
corrupting the table. Upsert (or a pre-check) makes re-runs safe.
"""