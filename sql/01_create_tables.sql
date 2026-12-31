-- 01. Create the Schemas and the Original Data Tables
-- raw holds the data exactly as downloaded. clean and report are rebuilt from it at any time.
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS clean;
CREATE SCHEMA IF NOT EXISTS report;

-- One row per 6-digit code, country, and month. Values and charges are US dollars, weights are kilograms.
CREATE TABLE IF NOT EXISTS raw.imports_monthly (
    hs6 text NOT NULL, hs6_name text, cty_code text NOT NULL, cty_name text, month text NOT NULL,
    gen_val bigint, gen_cha bigint,
    air_val bigint, air_wgt bigint, air_cha bigint,
    ves_val bigint, ves_wgt bigint, ves_cha bigint,
    cnt_val bigint, cnt_wgt bigint, cnt_cha bigint,
    con_val bigint, con_cha bigint, dut_val bigint, cal_dut bigint,
    last_update text, source_file text NOT NULL, pulled_at timestamptz NOT NULL,
    PRIMARY KEY (hs6, cty_code, month, pulled_at)
);

-- The Census Bureau's own all-country total for each 4-digit product and month.
CREATE TABLE IF NOT EXISTS raw.control_totals (
    hs4 text NOT NULL, cty_code text NOT NULL, cty_name text, month text NOT NULL,
    gen_val bigint, gen_cha bigint,
    air_val bigint, air_wgt bigint, air_cha bigint,
    ves_val bigint, ves_wgt bigint, ves_cha bigint,
    cnt_val bigint, cnt_wgt bigint, cnt_cha bigint,
    con_val bigint, con_cha bigint, dut_val bigint, cal_dut bigint,
    source_file text NOT NULL, pulled_at timestamptz NOT NULL,
    PRIMARY KEY (hs4, month, pulled_at)
);

-- October 2026 with nothing filtered out, kept only to show trap 1.
CREATE TABLE IF NOT EXISTS raw.mixed_levels (
    commodity text NOT NULL, comm_lvl text, summary_lvl text, summary_lvl2 text,
    cty_code text, cty_name text, month text, gen_val bigint,
    source_file text NOT NULL, pulled_at timestamptz NOT NULL
);

-- Every request made, including the ones that failed.
CREATE TABLE IF NOT EXISTS raw.pull_log (
    pulled_at_utc timestamptz, file text, request text, status text, rows integer, note text
);

CREATE TABLE IF NOT EXISTS clean.products (hs4 text PRIMARY KEY, product text NOT NULL, product_group text NOT NULL);
INSERT INTO clean.products VALUES
    ('0901', 'Coffee', 'Food'), ('1509', 'Olive Oil', 'Food'), ('0406', 'Cheese', 'Food'),
    ('1902', 'Pasta', 'Food'), ('1806', 'Chocolate', 'Food'), ('1704', 'Sugar Candy and Gum', 'Food'),
    ('2204', 'Wine', 'Drinks'), ('2208', 'Spirits', 'Drinks'), ('2009', 'Juice', 'Drinks'),
    ('2202', 'Soft Drinks and Other', 'Drinks'),
    ('3304', 'Beauty and Skin Care', 'Personal Care'), ('3401', 'Soap and Body Wash', 'Personal Care')
ON CONFLICT (hs4) DO UPDATE SET product = EXCLUDED.product, product_group = EXCLUDED.product_group;
