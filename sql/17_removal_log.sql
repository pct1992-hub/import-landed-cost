-- 17. The Removal Log: What Each Step Takes Out
-- Steps 1 and 2 count downloaded rows. Steps 3 to 7 count lines, one per shipping method.
DROP TABLE IF EXISTS report.removal_log;
CREATE TABLE report.removal_log AS
WITH s AS (
    SELECT 1 AS step, 'Rows where every measure is zero' AS removed, 'Nothing arrived or cleared that month' AS reason,
           (SELECT count(*) FROM raw.imports_monthly) - (SELECT count(*) FROM clean.imports) AS rows_removed, 0::numeric AS value_removed
    UNION ALL SELECT 2, 'Rows with goods cleared for sale but no arrivals', 'Kept for duty, not used for freight',
           count(*), 0 FROM clean.imports WHERE gen_val = 0
    UNION ALL SELECT x.step, x.removed, x.reason, count(f.*), coalesce(sum(f.value), 0)
    FROM (VALUES (3, 'No weight: share of value only', 'Truck, rail, and other: freight shown only as a share of value'),
                 (4, 'Missing weight', 'Value but no weight'),
                 (5, 'Charges reported as zero', 'Freight cannot really be free'),
                 (6, 'Placeholder charges', 'Charges under 0.1% of value, usually a few dollars'),
                 (7, 'Below minimum size', 'Under 1,000 kilograms or $10,000 in the month'),
                 (8, 'Kept', 'Used for freight per kilogram')) x(step, removed, reason)
    LEFT JOIN clean.freight f ON f.status = x.removed GROUP BY 1, 2, 3)
SELECT *, round(100.0 * value_removed / (SELECT sum(value) FROM clean.freight), 3) AS pct_of_value FROM s ORDER BY step;
SELECT * FROM report.removal_log;
SELECT method, count(*) FILTER (WHERE status = 'Kept') AS lines_kept, count(*) AS lines,
       round(100.0 * sum(value) FILTER (WHERE status = 'Kept') / sum(value), 2) AS value_kept_pct
FROM clean.freight WHERE method <> 'Truck, Rail, and Other' GROUP BY 1;
