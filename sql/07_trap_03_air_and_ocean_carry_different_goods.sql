-- 07. Trap 3: Air and Ocean Carry Different Goods
-- Compare freight per kilogram overall, then only among goods worth about the same per kilogram.
DROP TABLE IF EXISTS report.trap_03_same_value;
CREATE TABLE report.trap_03_same_value AS
WITH k AS (
    SELECT *, CASE WHEN value / weight_kg < 2 THEN '1. Under $2' WHEN value / weight_kg < 5 THEN '2. $2 to $5'
                   WHEN value / weight_kg < 10 THEN '3. $5 to $10' WHEN value / weight_kg < 25 THEN '4. $10 to $25'
                   WHEN value / weight_kg < 50 THEN '5. $25 to $50' ELSE '6. $50 and Over' END AS band
    FROM clean.freight WHERE status = 'Kept' AND month >= '2023-01-01')
SELECT coalesce(band, 'All') AS value_per_kg_band,
       round(sum(charges) FILTER (WHERE method = 'Air') / sum(weight_kg) FILTER (WHERE method = 'Air'), 2) AS air_per_kg,
       round(sum(charges) FILTER (WHERE method = 'Ocean') / sum(weight_kg) FILTER (WHERE method = 'Ocean'), 2) AS ocean_per_kg,
       round(sum(value) FILTER (WHERE method = 'Air') / sum(weight_kg) FILTER (WHERE method = 'Air'), 2) AS air_value_per_kg,
       round(sum(value) FILTER (WHERE method = 'Ocean') / sum(weight_kg) FILTER (WHERE method = 'Ocean'), 2) AS ocean_value_per_kg,
       round(100 * sum(weight_kg) FILTER (WHERE method = 'Air') / sum(weight_kg), 2) AS air_share_of_weight_pct
FROM k GROUP BY ROLLUP (band) ORDER BY 1;
SELECT * FROM report.trap_03_same_value;
