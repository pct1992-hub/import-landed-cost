-- 02. Load the Original Data
-- Each table loads only when it is empty, so running this again never overwrites original data.
SELECT NOT EXISTS (SELECT 1 FROM raw.imports_monthly) AS load_detail,
       NOT EXISTS (SELECT 1 FROM raw.control_totals)  AS load_control,
       NOT EXISTS (SELECT 1 FROM raw.mixed_levels)    AS load_mixed,
       NOT EXISTS (SELECT 1 FROM raw.pull_log)        AS load_log \gset
\if :load_detail
    \copy raw.imports_monthly FROM 'data/load/detail.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\else
    \echo raw.imports_monthly already holds data, so nothing was loaded.
\endif
\if :load_control
    \copy raw.control_totals FROM 'data/load/control.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\else
    \echo raw.control_totals already holds data, so nothing was loaded.
\endif
\if :load_mixed
    \copy raw.mixed_levels FROM 'data/load/mixed.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\else
    \echo raw.mixed_levels already holds data, so nothing was loaded.
\endif
\if :load_log
    \copy raw.pull_log FROM 'data/raw/pull_log.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\else
    \echo raw.pull_log already holds data, so nothing was loaded.
\endif
