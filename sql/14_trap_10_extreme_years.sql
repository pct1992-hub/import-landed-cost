-- 14. Trap 10: 2021 and 2022 Were Extreme
DROP TABLE IF EXISTS report.trap_10_years;
CREATE TABLE report.trap_10_years AS
SELECT coalesce(product, 'All Products') AS product, method, extract(year FROM month)::int AS year,
       round(sum(charges) / sum(weight_kg), 3) AS per_kg, round(100.0 * sum(charges) / sum(value), 2) AS share_of_value_pct
FROM clean.freight WHERE status = 'Kept' GROUP BY GROUPING SETS ((product, method, extract(year FROM month)), (method, extract(year FROM month)));
SELECT year, max(per_kg) FILTER (WHERE method = 'Ocean') AS ocean_per_kg, max(per_kg) FILTER (WHERE method = 'Air') AS air_per_kg,
       max(share_of_value_pct) FILTER (WHERE method = 'Ocean') AS ocean_share_pct,
       max(share_of_value_pct) FILTER (WHERE method = 'Air') AS air_share_pct
FROM report.trap_10_years WHERE product = 'All Products' GROUP BY 1 ORDER BY 1;
