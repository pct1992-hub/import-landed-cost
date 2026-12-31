-- 12. Trap 8: Missing Weights, and a New Finding: Charges Reported as Zero
DROP TABLE IF EXISTS report.trap_08_missing;
CREATE TABLE report.trap_08_missing AS
SELECT method, status, count(*) AS lines, sum(value) AS value, sum(weight_kg) AS weight_kg
FROM clean.freight WHERE method <> 'Truck, Rail, and Other' GROUP BY 1, 2;
SELECT * FROM report.trap_08_missing ORDER BY 1, 2;
SELECT method, product, cty_name, count(*) AS lines, sum(value) AS value
FROM clean.freight WHERE status = 'Charges reported as zero' GROUP BY 1, 2, 3 ORDER BY value DESC LIMIT 10;
