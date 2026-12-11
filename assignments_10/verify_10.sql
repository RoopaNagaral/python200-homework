-- Step 6: Verify with SQL
-- Query 1: Dates in weather_raw with no enrichment
SELECT r.date
FROM weather_raw r
LEFT JOIN weather_enriched e ON r.date = e.date
WHERE e.date IS NULL
ORDER BY r.date;

-- Result:
-- Before : rows : 367 start date: 2023-01-01 end date: 2026-12-02
-- After:
-- Success. No rows returned

-- Query 2: Good vs. not good for running
SELECT good_for_running, COUNT(*) AS days
FROM weather_enriched
GROUP BY good_for_running;

-- Result:
-- good_for_running | days
--  false           | 225
--  true            | 142

-- 
-- 1. How did the result of Query 1 change between the two runs?
-- Before the transform, Query 1 returned all dates that existed in
-- weather_raw but had not yet been processed into weather_enriched.
-- After the transform completed, the query returned 0 rows (or fewer rows),
-- showing that the missing dates were successfully added to
-- weather_enriched. This confirms that the incremental processing
-- correctly transformed and loaded the missing records.

-- If the transform had already been run before this step:
-- I would have expected Query 1 to return all dates that were present
-- in weather_raw but not yet in weather_enriched. After running the
-- transform, I would expect the query to return 0 rows because all
-- available source records should have been processed.

-- 2. Does the result of Query 2 match the good-day count your Python code printed in Step 5?
-- Yes. the true count of SQL query2 matches the Step 5 Python good-day count. .