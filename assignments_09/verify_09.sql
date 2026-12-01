-- Step 5: Verify with SQL
-- Query 1: Row count and date range
SELECT
    COUNT(*) AS total_rows,
    MIN(date) AS earliest_date,
    MAX(date) AS latest_date
FROM weather_raw;

-- Result:
-- total_rows | earliest_date | latest_date
-- 367        | 2023-01-01    | 2026-12-02

-- Query 2: Missing values
SELECT COUNT(*) AS rows_with_null
FROM weather_raw 
WHERE date IS NULL 
OR temperature_2m_max IS NULL 
OR temperature_2m_min IS NULL 
OR wind_speed_10m_max IS NULL 
OR precipitation_sum IS null

-- Result:
-- total_null_rows
-- 0    

-- Q: Do your SQL results match your Python results from Step 4?
-- A: Yes, the SQL results and Python results from Step 4 do match

-- Q: Is the row count exactly what you expected for one year of daily data? Is the latest date what you expected? 
-- A: Yes, the row count exactly what I was expected for one year of daily data is 365 but result is showing 367 because in Python warmup tasks I have added two rows to the table using present date. 
--    And Yes the latest date is "2026-12-02" as I expected because as stated above I have added two rows to the table using present date.