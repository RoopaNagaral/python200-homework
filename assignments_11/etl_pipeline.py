import os
import pandas as pd
import requests
import json
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client
from weather_model import WeatherClassifier
from openai import OpenAI
from prefect import task, flow
from prefect.logging import get_run_logger

# Video link - https://youtu.be/dwIALd7G4tk

load_dotenv()
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

model_folder = Path(__file__).parent / "models"
model_json = model_folder / "weather_classifier_metadata.json"

with open(model_json) as f:
    metadata = json.load(f)
FEATURES = metadata["feature_names"]

SYSTEM_PROMPT = (
    "You are writing a one-sentence running recommendation for a daily weather summary app. "
    "You will receive weather conditions for a single day and a machine learning prediction "
    "about whether the day is good for running. "
    "Write exactly one sentence — direct, practical, and specific to the conditions. "
    "Do not use bullet points, headers, or phrases like 'Based on the data'."
)
# extract task
LATITUDE = 33.32  #I have selected Celina,TX city
LONGITUDE = -96.78

@task(retries=2, retry_delay_seconds=10)
def extract() -> list:
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "daily": FEATURES,
        "timezone": "America/New_York",
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    daily = response.json()["daily"]
    records = [
        {
            "date": daily["time"][i],
            "temperature_2m_max": daily["temperature_2m_max"][i],
            "temperature_2m_min": daily["temperature_2m_min"][i],
            "precipitation_sum":  daily["precipitation_sum"][i],
            "wind_speed_10m_max": daily["wind_speed_10m_max"][i],
        }
        for i in range(len(daily["time"]))
    ]
    print(f"Extracted {len(records)} daily records from Open-Meteo")
    return records

# load_raw task
@task(retries=2, retry_delay_seconds=5)
def load_raw(records: list) -> None:
    response = (
        supabase.table("weather_raw")
        .upsert(records, on_conflict="date")
        .execute()
    )
    print(f"Upserted {len(response.data)} rows into weather_raw")
    
# transform task
@task
def transform(raw_records: list) -> list:
    # --- Incremental check ---
    already_done = {
        r["date"]
        for r in supabase.table("weather_enriched").select("date").execute().data
    }
    to_process = [r for r in raw_records if r["date"] not in already_done]
    print(f"Records to transform: {len(to_process)} (skipping {len(already_done)} already enriched)")

    if not to_process:
        print("All records already enriched — nothing to do.")
        return []

    # --- ML classify ---
    model_path = model_folder / "weather_classifier.pkl"
    clf = WeatherClassifier(model_path)
   
    predictions   = clf.predict(to_process)
    
    good_days = sum(p.label == "good" for p in predictions)

    print(f"ML classification complete. Good days: {good_days} / {len(predictions)}")
    
    enrichment_records = []
    
    for row, prediction in zip(to_process, predictions):
        is_good_day = prediction.label == "good"
        enrichment_records.append({
            "date": row["date"],
            "good_for_running": is_good_day,
            "confidence": prediction.probability,
            "llm_summary": ""
    })

    # --- LLM enrich ---
    for i, record in enumerate(enrichment_records):
        raw_row = to_process[i]
        prediction_text = "good for running" if record["good_for_running"] else "not ideal for running"
        user_message = (
            f"Date: {raw_row['date']}\n"
            f"High: {raw_row['temperature_2m_max']}°C, Low: {raw_row['temperature_2m_min']}°C\n"
            f"Precipitation: {raw_row['precipitation_sum']} mm\n"
            f"Max wind speed: {raw_row['wind_speed_10m_max']} km/h\n"
            f"Model prediction: {prediction_text} (confidence: {record['confidence']:.0%})"
        )
        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": user_message},
                ],
                max_tokens=100,
            )
            record["llm_summary"] = response.choices[0].message.content.strip() or "Recommendation unavailable."
        except Exception as e:
            print(f"  LLM error on {record['date']}: {e}")
            record["llm_summary"] = "Recommendation unavailable."

        if (i + 1) % 50 == 0:
            print(f"  LLM enriched {i + 1} / {len(enrichment_records)} records")

    print(f"Transform complete: {len(enrichment_records)} records enriched")
    return enrichment_records

# load_enriched task
@task(retries=2, retry_delay_seconds=5)
def load_enriched(enrichment_records: list) -> None:
    if not enrichment_records:
        print("No new enrichment records to load.")
        return

    response = (
        supabase.table("weather_enriched")
        .upsert(enrichment_records, on_conflict="date")
        .execute()
    )
    print(f"Upserted {len(response.data)} rows into weather_enriched")
    
# Flow
@flow(log_prints=True)
def etl_pipeline():
    raw_records        = extract()
    load_raw(raw_records)
    enrichment_records = transform(raw_records)
    load_enriched(enrichment_records)
    print("Pipeline complete.")

if __name__ == "__main__":
    etl_pipeline()
    
