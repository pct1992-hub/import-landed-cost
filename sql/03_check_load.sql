-- 03. Check the Load
-- Each product should have 118 months (January 2017 to October 2026) and no repeated rows.
DROP TABLE IF EXISTS report.load_check;
CREATE TABLE report.load_check AS
SELECT p.product, r.hs4, count(*) AS rows, count(DISTINCT r.hs6) AS codes, count(DISTINCT r.cty_code) AS countries,
       min(r.month) AS first_month, max(r.month) AS last_month, 118 - count(DISTINCT r.month) AS months_missing,
       count(*) - count(DISTINCT (r.hs6, r.cty_code, r.month)) AS repeated_rows,
       round(sum(r.gen_val) / 1e9, 3) AS value_billions
FROM (SELECT *, left(hs6, 4) AS hs4 FROM raw.imports_monthly) r
LEFT JOIN clean.products p USING (hs4)
GROUP BY p.product, r.hs4 ORDER BY r.hs4;
SELECT * FROM report.load_check;
