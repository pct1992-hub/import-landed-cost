-- 09. Trap 5: Country of Origin Is Not the Shipping Route
-- Landlocked countries have no seaport, so any ocean shipment of their goods left from another country.
DROP TABLE IF EXISTS report.trap_05_landlocked;
CREATE TABLE report.trap_05_landlocked AS
SELECT cty_name, sum(gen_val) AS value, sum(ves_val) AS ocean_value,
       round(100.0 * sum(ves_val) / sum(gen_val), 1) AS ocean_share_pct
FROM clean.imports
WHERE cty_name IN ('SWITZERLAND', 'AUSTRIA', 'HUNGARY', 'CZECH REPUBLIC', 'SLOVAKIA', 'SERBIA', 'MOLDOVA', 'ARMENIA',
                   'NORTH MACEDONIA', 'ETHIOPIA', 'UGANDA', 'RWANDA', 'BURUNDI', 'MALAWI', 'ZAMBIA', 'ZIMBABWE',
                   'BOLIVIA', 'PARAGUAY', 'LAOS', 'NEPAL')
GROUP BY 1 HAVING sum(gen_val) > 0;
SELECT * FROM report.trap_05_landlocked ORDER BY ocean_value DESC;
SELECT sum(value) AS value, sum(ocean_value) AS ocean_value, round(100.0 * sum(ocean_value) / sum(value), 1) AS ocean_share_pct
FROM report.trap_05_landlocked;
