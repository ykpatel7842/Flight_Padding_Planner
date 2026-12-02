# Run 2026-12-01_233017_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T23:30:17

## Steps

- `23:30:17` **input** - OK: On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip, 28.1 MB, sha256 df860a15cf6fa004... -> `input.json`
- `23:30:39` **load** - OK (21.9 s): 2026-09: 570,266 rows in file, 80,751 AA, 27,095 AA x DFW loaded, 0 rejected; DFW on-time 72.15% -> `load.json`
- `23:31:14` **analyst** - OK (34.7 s): window 2025-10..2026-09: 331,354 flights (321,530 completed), 3,563 route/time cells, 111,555 DFW turn pairs
- `23:31:56` **planner+reviewer** - OK (41.6 s): 981 lines: 4 recommended, 802 no change, 175 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `23:31:56` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-09; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-09.csv`, `brief_2026-09.md`
- `23:32:06` **verify** - OK (9.4 s): rules PASS (4); coverage PASS (331354); recompute PASS (964); arithmetic PASS (981); ranks PASS (4); load PASS (37) -> `verify.json`
- `23:32:06` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `23:32:06` **awaiting approval** - INFO: brief 2026-09 is PENDING. A person approves with: python -m fpp approve 2026-09 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_233017_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p"
- `23:47:12` **reviewer-agent** - OK: Figures PASS; SUPERSEDED by the final labelled run (brief footnote still had the old ranking text) -> `reviewer_report.md`
