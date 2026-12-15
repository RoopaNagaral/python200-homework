-- Q1 Raw table summary
SELECT COUNT(*) AS raw_rows,
MAX(loaded_at) AS last_loaded
FROM weather_raw

-- Result
-- raw_rows | last_loaded
-- 376      | 2026-12-01 

-- Query 2: Enriched table summary
SELECT
  COUNT(*)         AS enriched_rows,
  MAX(enriched_at) AS last_enriched,
  ROUND(100.0 * (SELECT COUNT(*) FROM weather_enriched WHERE good_for_running = true) / COUNT(*), 1) AS pct_good
FROM weather_enriched;

-- Result
-- enriched_rows | last_enriched    | pct_good
-- 376           | 2026-12-06       | 38.7


-- 1. Look at the most recent loaded_at and enriched_at timestamps. 
-- Are they from the pipeline run you just finished? Explain why or why not.

-- Yes for the records processed during the latest run, the most recent loaded_at and enriched_at timestamps 
-- should reflect the time the pipeline was executed. This is because both columns use DEFAULT now(), 
-- which automatically inserts the current timestamp when a new row is created. However, if the transform task 
-- skipped dates that were already present in weather_enriched, those existing rows were not inserted again, 
-- so their enriched_at values were not updated. As a result, only newly processed records receive timestamps 
-- from the latest run, while previously enriched records retain their original timestamps.

-- 2. Is your percentage of good days for running what you expected for your city? Explain your answer in 
-- one or two sentences.

-- Yes, the percentage of good running days was generally what I expected for my city. 
-- The result reflects the local climate patterns, where moderate temperatures and 
-- favorable weather conditions occur frequently enough to produce a reasonable number of days classified 
-- as good for running
