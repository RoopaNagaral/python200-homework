# --- ML vs. LLM in Pipelines ---
# Q1
""" 
The ML classifier produces a structured, deterministic output — a binary good/skip label + probability — 
from numeric features. Fast, cheap, consistent.
The LLM produces fluent natural-language text (the recommendation). Good at phrasing, bad as a precise 
numeric classifier.
Swapping them fails: an LLM making the binary call is slower, costlier, and non-deterministic 
(may vary run to run); an ML regression/classifier can't write a readable sentence. Right tool for right job. 
"""

# Q2
""" 
Date string → day-of-week → deterministic code (datetime), no ML/LLM needed.
Job posting → entry/mid/senior from freeform text → LLM (unstructured language understanding; 
no labeled training set implied).
Customer churn from 15 numeric features + labeled data → trained ML model (classic supervised classification).
Normalizing messy city names to canonical form → LLM (fuzzy, many variants) — accept deterministic code/lookup 
if the variants are bounded; reasoning matters.
Summing a revenue column → deterministic code (never an LLM for arithmetic).
"""

# Q3
""" 
Incremental processing = only process new/unprocessed records, not the whole table each run. 
Important because re-processing all 365 rows every run wastes money (repeat LLM API calls), wastes time, 
and risks overwriting/duplicating. The incremental check (skip dates already in weather_enriched) keeps 
runs cheap and idempotent.
"""

# --- Prompt Design ---
# Q1
""" 
ASYSTEM_PROMPT = (
    "You are a weather recommendation assistant. "
    "Respond with exactly two sentences. The first sentence must state the prediction "
    "(GOOD or SKIP). The second sentence must briefly explain the weather conditions "
    "that led to the prediction."
)

# Validation change:
# Update the validation logic to expect exactly two sentences instead of one.
# Verify that sentence 1 contains a valid prediction label (GOOD or SKIP)
# and that sentence 2 contains a non-empty explanation/reasoning.
"""

# Q2
import time
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def call_with_retry(client, messages, max_retries=3):
    """
    Calls the OpenAI chat completion API and retries on failure.

    Args:
        client: OpenAI client instance
        messages: List of chat messages
        max_retries: Maximum number of retry attempts

    Returns:
        Response object on success, None on final failure
    """
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages
            )
            return response

        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")

            if attempt < max_retries - 1:
                time.sleep(2)
            else:
                print("Max retries reached. Returning None.")
                return None


# Example usage
messages = [
    {"role": "user", "content": "Explain data engineering in one sentence."}
]

response = call_with_retry(client, messages)

if response:
    print(response.choices[0].message.content)
    
# In a production data pipeline, retries help handle temporary issues
# such as network interruptions, API rate limits, service timeouts,
# or transient server errors. This improves reliability and prevents
# the entire workflow from failing due to short-lived external issues.