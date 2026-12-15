from prefect import task,flow
from prefect.logging import get_run_logger

# --- Prefect Orchestration ---
# Q1

"""
@task : is a single unit of work; 
@flow: is the orchestrator that calls tasks in order and manages the run.
The Celsius to Fahrenheit helper (pure, in-memory, no I/O) does not need @task — 
tasks add overhead and are most valuable for I/O or failure-prone steps. 
Wrapping a trivial pure function just clutters the run graph.
"""

# Q2
@task(retries=3, retry_delay_seconds=30)
def call_api():
    print()
    
# Q3
    """
    Where to look when transform failed: the Prefect UI, the failed flow run → the transform task run → 
    its Logs (and state/exception details). Expect to find the traceback / error message, 
    which task failed and when, retry attempts, and the log output leading up to the failure. 
    Good answer names the logs/task-run detail view specifically.
    """
    
# --- Production Patterns ---
# Q1

"""
raise_for_status() aises an exception on a 404/500 HTTP response. 
Better than if response.status_code != 200: print("error") because the print doesn't stop execution — 
downstream tasks run on bad/empty data. 
With raise_for_status(), a 500 raises, the task fails, and Prefect halts downstream tasks (and can retry). 
With the print approach, the pipeline continues silently and corrupts later steps.
"""

# Q2
"""
upsert(on_conflict="date") on re-run updates existing rows instead of erroring on duplicates, 
so re-running from the start after a crash is safe (idempotent). Plain insert would fail on the already-loaded 
rows (primary-key violation) or create duplicates — forcing manual cleanup before re-running.
"""

# Q3
@task
def load_enriched(enrichment_records: list) -> None:
    logger = get_run_logger()
    logger.info(f"Upserting {len(enrichment_records)} enrichment records")
    
# Q4
"""
The incremental processing check helps make the pipeline idempotent by ensuring
only new records are processed. Running the pipeline multiple times produces the
same result without reprocessing existing data.

Without this check, all 365 records would go through the ML and LLM steps on
every run, increasing execution time and API costs. It could also create
duplicate records or inconsistent LLM summaries, reducing data correctness.
"""