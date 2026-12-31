-- Run every step in order. In pgAdmin's PSQL Tool, first type \cd and the project folder, then: \i sql/run_all.sql
\set ON_ERROR_STOP on
\pset pager off
SELECT current_database() = 'landed_cost' AS right_database \gset
\if :right_database
\else
    \echo Stopped: connect to landed_cost first.
    \quit
\endif
SET client_min_messages = warning;
\o data/processed/checks/run_output.txt
\echo Running 01_create_tables
\qecho '== 01_create_tables'
\i sql/01_create_tables.sql
\echo Running 02_load_raw
\qecho '== 02_load_raw'
\i sql/02_load_raw.sql
\echo Running 03_check_load
\qecho '== 03_check_load'
\i sql/03_check_load.sql
\echo Running 04_trap_01_totals_mixed_with_details
\qecho '== 04_trap_01_totals_mixed_with_details'
\i sql/04_trap_01_totals_mixed_with_details.sql
\echo Running 05_trap_02_two_kinds_of_imports
\qecho '== 05_trap_02_two_kinds_of_imports'
\i sql/05_trap_02_two_kinds_of_imports.sql
\echo Running 06_build_clean_tables
\qecho '== 06_build_clean_tables'
\i sql/06_build_clean_tables.sql
\echo Running 07_trap_03_air_and_ocean_carry_different_goods
\qecho '== 07_trap_03_air_and_ocean_carry_different_goods'
\i sql/07_trap_03_air_and_ocean_carry_different_goods.sql
\echo Running 08_trap_04_truck_rail_and_other
\qecho '== 08_trap_04_truck_rail_and_other'
\i sql/08_trap_04_truck_rail_and_other.sql
\echo Running 09_trap_05_origin_is_not_the_route
\qecho '== 09_trap_05_origin_is_not_the_route'
\i sql/09_trap_05_origin_is_not_the_route.sql
\echo Running 10_trap_06_estimated_duty
\qecho '== 10_trap_06_estimated_duty'
\i sql/10_trap_06_estimated_duty.sql
\echo Running 11_trap_07_tiny_shipments
\qecho '== 11_trap_07_tiny_shipments'
\i sql/11_trap_07_tiny_shipments.sql
\echo Running 12_trap_08_missing_weights_and_zero_charges
\qecho '== 12_trap_08_missing_weights_and_zero_charges'
\i sql/12_trap_08_missing_weights_and_zero_charges.sql
\echo Running 13_trap_09_product_codes_change
\qecho '== 13_trap_09_product_codes_change'
\i sql/13_trap_09_product_codes_change.sql
\echo Running 14_trap_10_extreme_years
\qecho '== 14_trap_10_extreme_years'
\i sql/14_trap_10_extreme_years.sql
\echo Running 15_trap_11_revisions
\qecho '== 15_trap_11_revisions'
\i sql/15_trap_11_revisions.sql
\echo Running 16_trap_12_quiet_failures
\qecho '== 16_trap_12_quiet_failures'
\i sql/16_trap_12_quiet_failures.sql
\echo Running 17_removal_log
\qecho '== 17_removal_log'
\i sql/17_removal_log.sql
\echo Running 18_export_checks
\qecho '== 18_export_checks'
\i sql/18_export_checks.sql
\echo Running 19_new_findings
\qecho '== 19_new_findings'
\i sql/19_new_findings.sql
\echo Running 20_model_totals
\qecho '== 20_model_totals'
\i sql/20_model_totals.sql
\o
\echo All steps finished.
