-- 16. Trap 12: The API Can Fail Quietly
SELECT status, count(*) AS requests, sum(rows) AS rows, max(note) AS note FROM raw.pull_log GROUP BY 1;
-- Every product should have every month. This lists any that are missing.
DROP TABLE IF EXISTS report.trap_12_gaps;
CREATE TABLE report.trap_12_gaps AS
SELECT p.product, to_char(m, 'YYYY-MM') AS month
FROM clean.products p CROSS JOIN generate_series('2017-01-01'::date, '2026-10-01'::date, '1 month') m
WHERE NOT EXISTS (SELECT 1 FROM raw.imports_monthly r WHERE left(r.hs6, 4) = p.hs4 AND r.month = to_char(m, 'YYYY-MM'));
SELECT count(*) AS missing_product_months FROM report.trap_12_gaps;
-- The rows in each file must equal the rows the API returned.
SELECT count(*) AS files, count(*) FILTER (WHERE l.rows = r.rows) AS files_that_match
FROM (SELECT source_file, count(*) AS rows FROM raw.imports_monthly GROUP BY 1) r
JOIN raw.pull_log l ON l.file = r.source_file AND l.status = 'ok';
