-- 13. Trap 9: Product Codes Change
-- Any 6-digit code that does not have imports in every year from 2017 to 2026.
DROP TABLE IF EXISTS report.trap_09_codes;
CREATE TABLE report.trap_09_codes AS
SELECT product, hs6, count(DISTINCT extract(year FROM month)) AS years_with_imports,
       to_char(min(month), 'YYYY-MM') AS first_month, to_char(max(month), 'YYYY-MM') AS last_month, sum(gen_val) AS value
FROM clean.imports WHERE gen_val > 0 GROUP BY 1, 2;
SELECT * FROM report.trap_09_codes WHERE years_with_imports < 10 ORDER BY hs6;
SELECT extract(year FROM month) AS year, round(sum(gen_val) FILTER (WHERE hs6 = '150910') / 1e6, 1) AS old_code_millions,
       round(sum(gen_val) FILTER (WHERE hs6 IN ('150920', '150930', '150940')) / 1e6, 1) AS new_codes_millions
FROM clean.imports WHERE hs6_stable = '1509V' GROUP BY 1 ORDER BY 1;
