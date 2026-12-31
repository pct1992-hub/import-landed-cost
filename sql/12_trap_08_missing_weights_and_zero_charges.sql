-- 12. Trap 8: Missing Weights, and New Findings: Charges Reported as Zero or as a Few Dollars
DROP TABLE IF EXISTS report.trap_08_missing;
CREATE TABLE report.trap_08_missing AS
SELECT method, status, count(*) AS lines, sum(value) AS value, sum(weight_kg) AS weight_kg
FROM clean.freight WHERE method <> 'Truck, Rail, and Other' GROUP BY 1, 2;
SELECT * FROM report.trap_08_missing ORDER BY 1, 2;
SELECT method, product, cty_name, count(*) AS lines, sum(value) AS value
FROM clean.freight WHERE status = 'Charges reported as zero' GROUP BY 1, 2, 3 ORDER BY value DESC LIMIT 10;

-- Charges as a share of value, for lines at or above the minimum size. The gap near 0.1% separates placeholders from real freight.
DROP TABLE IF EXISTS report.trap_08_charge_share;
CREATE TABLE report.trap_08_charge_share AS
SELECT b.step, b.charges_as_share_of_value, count(*) FILTER (WHERE f.method = 'Air') AS air_lines,
       count(*) FILTER (WHERE f.method = 'Ocean') AS ocean_lines, sum(f.value) AS value,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY f.charges) AS median_charge_dollars
FROM clean.freight f
JOIN (VALUES (1, 'Under 0.01%', 0, 0.0001), (2, '0.01% to 0.03%', 0.0001, 0.0003), (3, '0.03% to 0.1%', 0.0003, 0.001),
             (4, '0.1% to 0.2%', 0.001, 0.002), (5, '0.2% to 0.5%', 0.002, 0.005), (6, '0.5% to 1%', 0.005, 0.01),
             (7, '1% and Over', 0.01, 1e9)) b(step, charges_as_share_of_value, low, high)
  ON f.charges >= b.low * f.value AND f.charges < b.high * f.value
WHERE f.charges > 0 AND f.weight_kg >= 1000 AND f.value >= 10000
GROUP BY 1, 2;
SELECT * FROM report.trap_08_charge_share ORDER BY step;
