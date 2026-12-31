-- 08. Trap 4: Canada and Mexico Mostly Ship by Truck and Rail
-- Whatever is not air or ocean is labeled "Truck, Rail, and Other". It has no weight.
DROP TABLE IF EXISTS report.trap_04_other;
CREATE TABLE report.trap_04_other AS
SELECT cty_name, sum(gen_val) AS value, sum(other_val) AS other_value,
       round(100.0 * sum(other_val) / sum(gen_val), 1) AS other_share_pct,
       round(100.0 * sum(other_cha) / nullif(sum(other_val), 0), 2) AS other_freight_share_pct
FROM clean.imports GROUP BY 1 HAVING sum(gen_val) > 0;
SELECT * FROM report.trap_04_other ORDER BY other_value DESC LIMIT 10;
SELECT count(*) FILTER (WHERE other_val < 0) AS negative_values, count(*) FILTER (WHERE other_cha < 0) AS negative_charges
FROM clean.imports;
