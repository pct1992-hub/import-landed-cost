-- 15. Trap 11: The Numbers Get Revised
-- The Census "last update" column is empty (always 0), so our own download time is the only record.
SELECT last_update, count(*) AS rows, min(pulled_at) AS first_pull, max(pulled_at) AS last_pull
FROM raw.imports_monthly GROUP BY 1;
-- After the next download this lists every month whose value changed. Today there is one download, so it is empty.
DROP TABLE IF EXISTS report.trap_11_revisions;
CREATE TABLE report.trap_11_revisions AS
SELECT hs6, cty_code, month, pulled_at, gen_val, old_val, gen_val - old_val AS change
FROM (SELECT *, lag(gen_val) OVER (PARTITION BY hs6, cty_code, month ORDER BY pulled_at) AS old_val FROM raw.imports_monthly) x
WHERE old_val IS NOT NULL AND gen_val <> old_val;
SELECT count(*) AS revised_rows FROM report.trap_11_revisions;
