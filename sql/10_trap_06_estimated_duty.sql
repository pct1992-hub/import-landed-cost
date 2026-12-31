-- 10. Trap 6: Estimated Duty Is Not Duty Paid
-- The monthly estimated duty rate since January 2024, and rows where the estimate exceeds the goods' value.
DROP TABLE IF EXISTS report.trap_06_duty_by_month;
CREATE TABLE report.trap_06_duty_by_month AS
SELECT product, month, sum(con_val) AS cleared_value, sum(cal_dut) AS estimated_duty,
       round(100.0 * sum(cal_dut) / nullif(sum(con_val), 0), 2) AS duty_rate_pct
FROM clean.imports WHERE month >= '2024-01-01' GROUP BY 1, 2;
SELECT month, round(100.0 * sum(estimated_duty) / sum(cleared_value), 2) AS duty_rate_pct,
       round(sum(estimated_duty) / 1e6, 1) AS duty_millions
FROM report.trap_06_duty_by_month GROUP BY 1 ORDER BY 1;
SELECT count(*) AS rows_with_duty_above_value, sum(con_val) AS their_value, sum(cal_dut) AS their_duty
FROM clean.imports WHERE cal_dut > con_val;
