-- 05. Trap 2: Two Different Kinds of Imports
-- Duty belongs to goods cleared for sale (con_val), not to everything that arrived (gen_val).
DROP TABLE IF EXISTS report.trap_02_duty_base;
CREATE TABLE report.trap_02_duty_base AS
SELECT p.product, left(month, 4) AS year, sum(gen_val) AS arrived_value, sum(con_val) AS cleared_value,
       sum(cal_dut) AS estimated_duty,
       round(100.0 * sum(cal_dut) / nullif(sum(con_val), 0), 2) AS duty_rate_correct_pct,
       round(100.0 * sum(cal_dut) / nullif(sum(gen_val), 0), 2) AS duty_rate_wrong_pct
FROM raw.imports_monthly r JOIN clean.products p ON p.hs4 = left(r.hs6, 4)
GROUP BY 1, 2 ORDER BY 1, 2;
SELECT product, year, duty_rate_correct_pct, duty_rate_wrong_pct,
       duty_rate_wrong_pct - duty_rate_correct_pct AS gap_points
FROM report.trap_02_duty_base ORDER BY abs(duty_rate_wrong_pct - duty_rate_correct_pct) DESC LIMIT 10;
SELECT count(*) FILTER (WHERE gen_val = 0 AND con_val > 0) AS cleared_but_nothing_arrived,
       count(*) FILTER (WHERE gen_val > 0 AND con_val = 0) AS arrived_but_nothing_cleared
FROM raw.imports_monthly;
