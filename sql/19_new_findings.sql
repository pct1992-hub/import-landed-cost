-- 19. New Findings Beyond the Twelve Traps
-- Canada: 50% duty on drinks (August 22, 2026) and cheese (September 15), then an import ban on packaged drinks (September 29).
DROP TABLE IF EXISTS report.new_canada_ban;
CREATE TABLE report.new_canada_ban AS
SELECT product, month, sum(gen_val) AS arrived_value, sum(con_val) AS cleared_value, sum(cal_dut) AS estimated_duty,
       round(100.0 * sum(cal_dut) / nullif(sum(con_val), 0), 1) AS duty_rate_pct
FROM clean.imports WHERE cty_name = 'CANADA' AND product IN ('Spirits', 'Wine', 'Cheese') AND month >= '2026-01-01'
GROUP BY 1, 2;
SELECT * FROM report.new_canada_ban ORDER BY 1, 2;

-- Lines where freight and other charges are more than half of the goods' value, or more than all of it.
DROP TABLE IF EXISTS report.new_high_charges;
CREATE TABLE report.new_high_charges AS
SELECT method, count(*) FILTER (WHERE charges > 0.5 * value) AS over_half, count(*) FILTER (WHERE charges > value) AS over_all,
       sum(value) FILTER (WHERE charges > 0.5 * value) AS value_over_half, count(*) AS lines_kept
FROM clean.freight WHERE status = 'Kept' GROUP BY 1;
SELECT * FROM report.new_high_charges;
\copy report.new_canada_ban TO 'data/processed/checks/new_canada_ban.csv' WITH (FORMAT csv, HEADER true)
\copy report.new_high_charges TO 'data/processed/checks/new_high_charges.csv' WITH (FORMAT csv, HEADER true)
