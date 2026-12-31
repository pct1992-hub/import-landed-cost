-- 20. Model Totals
-- Yearly totals of the lines the models use, to check that Python and the database agree.
DROP TABLE IF EXISTS report.model_totals;
CREATE TABLE report.model_totals AS
SELECT extract(year FROM month)::int AS year, method, count(*) AS lines, sum(value) AS value, sum(weight_kg) AS weight_kg, sum(charges) AS charges,
       round(sum(charges)::numeric / sum(weight_kg), 4) AS freight_per_kg, round(100.0 * sum(charges) / sum(value), 3) AS freight_share_pct
FROM clean.freight WHERE status = 'Kept' GROUP BY 1, 2;
SELECT * FROM report.model_totals ORDER BY method, year;
\copy (SELECT * FROM report.model_totals ORDER BY method, year) TO 'data/processed/checks/model_totals.csv' WITH (FORMAT csv, HEADER true)
