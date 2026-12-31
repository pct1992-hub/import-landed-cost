-- 06. Build the Clean Tables
-- clean.imports drops only rows where every measure is zero. clean.freight has one row per shipping method.
DROP TABLE IF EXISTS clean.freight;
DROP TABLE IF EXISTS clean.imports;
CREATE TABLE clean.imports AS
SELECT p.product, p.product_group, left(r.hs6, 4) AS hs4, r.hs6,
       CASE WHEN r.hs6 IN ('150910', '150920', '150930', '150940') THEN '1509V' ELSE r.hs6 END AS hs6_stable,
       r.hs6_name, r.cty_code, r.cty_name, to_date(r.month, 'YYYY-MM') AS month,
       gen_val, gen_cha, air_val, air_wgt, air_cha, ves_val, ves_wgt, ves_cha, cnt_val, cnt_wgt, cnt_cha,
       gen_val - air_val - ves_val AS other_val, gen_cha - air_cha - ves_cha AS other_cha,
       con_val, con_cha, dut_val, cal_dut, pulled_at
FROM raw.imports_monthly r JOIN clean.products p ON p.hs4 = left(r.hs6, 4)
WHERE greatest(gen_val, gen_cha, air_val, air_wgt, air_cha, ves_val, ves_wgt, ves_cha,
               cnt_val, cnt_wgt, cnt_cha, con_val, con_cha, dut_val, cal_dut) > 0;

-- Placeholder charges are under 0.1% of value, usually $1 to $5 (see file 12).
-- 1509V joins the four virgin olive oil codes, which changed in 2022 (trap 9).
CREATE TABLE clean.freight AS
WITH lines AS (
    SELECT i.product, i.product_group, i.hs4, i.hs6_stable, i.cty_code, i.cty_name, i.month, m.method,
           sum(m.val) AS value, sum(m.wgt) AS weight_kg, sum(m.cha) AS charges
    FROM clean.imports i
    CROSS JOIN LATERAL (VALUES ('Air', air_val, air_wgt, air_cha), ('Ocean', ves_val, ves_wgt, ves_cha),
                               ('Truck, Rail, and Other', other_val, NULL::bigint, other_cha)) m(method, val, wgt, cha)
    WHERE m.val > 0
    GROUP BY 1, 2, 3, 4, 5, 6, 7, 8)
SELECT *,
       CASE WHEN method = 'Truck, Rail, and Other' THEN 'No weight: share of value only'
            WHEN weight_kg = 0 THEN 'Missing weight'
            WHEN charges = 0 THEN 'Charges reported as zero'
            WHEN charges * 1000 < value THEN 'Placeholder charges'
            WHEN weight_kg < 1000 OR value < 10000 THEN 'Below minimum size'
            ELSE 'Kept' END AS status
FROM lines;
SELECT (SELECT count(*) FROM raw.imports_monthly) AS raw_rows, (SELECT count(*) FROM clean.imports) AS clean_rows,
       (SELECT sum(gen_val) FROM raw.imports_monthly) - (SELECT sum(gen_val) FROM clean.imports) AS value_lost,
       (SELECT sum(value) FROM clean.freight) - (SELECT sum(gen_val) FROM clean.imports) AS value_gap_after_split;
