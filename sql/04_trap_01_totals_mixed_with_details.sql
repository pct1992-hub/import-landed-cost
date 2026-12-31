-- 04. Trap 1: Totals Are Mixed in with the Details
-- What one month looks like when nothing is filtered: every level repeats the same imports.
DROP TABLE IF EXISTS report.trap_01_levels;
CREATE TABLE report.trap_01_levels AS
SELECT comm_lvl AS product_level,
       CASE WHEN summary_lvl = 'CGP' THEN 'Regions and trade groups'
            WHEN cty_code = '-' THEN 'All-country total'
            ELSE 'Single countries' END AS country_level,
       count(*) AS rows, sum(gen_val) AS value,
       (comm_lvl = 'HS6' AND summary_lvl = 'DET' AND summary_lvl2 = 'HSCY' AND cty_code <> '-') AS kept
FROM raw.mixed_levels GROUP BY 1, 2, 5 ORDER BY 1, 2;
SELECT * FROM report.trap_01_levels;
SELECT sum(value) AS everything_added_up, sum(value) FILTER (WHERE kept) AS correct_total,
       round(sum(value) / sum(value) FILTER (WHERE kept), 1) AS times_overstated
FROM report.trap_01_levels;

-- Add up our rows for every product and month, and compare all 15 measures with the Census total.
DROP TABLE IF EXISTS report.control_check;
CREATE TABLE report.control_check AS
WITH ours AS (
    SELECT left(hs6, 4) AS hs4, month,
           sum(gen_val) a, sum(gen_cha) b, sum(air_val) c, sum(air_wgt) d, sum(air_cha) e, sum(ves_val) f,
           sum(ves_wgt) g, sum(ves_cha) h, sum(cnt_val) i, sum(cnt_wgt) j, sum(cnt_cha) k,
           sum(con_val) l, sum(con_cha) m, sum(dut_val) n, sum(cal_dut) o
    FROM raw.imports_monthly GROUP BY 1, 2)
SELECT hs4, month, ours.a AS our_value, t.gen_val AS census_value,
       (ours.a, b, c, d, e, f, g, h, i, j, k, l, m, n, o) IS NOT DISTINCT FROM
       (t.gen_val::numeric, t.gen_cha::numeric, t.air_val::numeric, t.air_wgt::numeric, t.air_cha::numeric,
        t.ves_val::numeric, t.ves_wgt::numeric, t.ves_cha::numeric, t.cnt_val::numeric, t.cnt_wgt::numeric,
        t.cnt_cha::numeric, t.con_val::numeric, t.con_cha::numeric, t.dut_val::numeric, t.cal_dut::numeric) AS all_15_match
FROM ours FULL JOIN raw.control_totals t USING (hs4, month);
SELECT count(*) AS product_months, count(*) FILTER (WHERE all_15_match) AS exact_matches,
       count(*) FILTER (WHERE all_15_match IS NOT TRUE) AS mismatches
FROM report.control_check;
