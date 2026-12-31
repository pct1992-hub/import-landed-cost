-- 11. Trap 7: Tiny Shipments Give Silly Numbers
-- What different minimum sizes keep, and how wild the freight rates are at each one.
DROP TABLE IF EXISTS report.trap_07_cutoffs;
CREATE TABLE report.trap_07_cutoffs AS
SELECT f.method, c.min_kg, c.min_value, count(*) AS lines_kept,
       round(100.0 * count(*) / max(t.lines), 1) AS lines_kept_pct,
       round(100.0 * sum(f.value) / max(t.value), 2) AS value_kept_pct,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY f.charges::numeric / f.weight_kg)::numeric, 2) AS median_per_kg,
       round(percentile_cont(0.99) WITHIN GROUP (ORDER BY f.charges::numeric / f.weight_kg)::numeric, 2) AS p99_per_kg,
       round(max(f.charges / f.weight_kg), 2) AS highest_per_kg
FROM clean.freight f
CROSS JOIN (VALUES (0, 0), (100, 1000), (500, 5000), (1000, 10000), (5000, 25000), (10000, 50000)) c(min_kg, min_value)
JOIN (SELECT method, count(*) AS lines, sum(value) AS value FROM clean.freight
      WHERE status IN ('Kept', 'Below minimum size') GROUP BY 1) t ON t.method = f.method
WHERE f.status IN ('Kept', 'Below minimum size') AND f.weight_kg >= c.min_kg AND f.value >= c.min_value
GROUP BY 1, 2, 3 ORDER BY 1, 2;
SELECT * FROM report.trap_07_cutoffs;
