# Run 2026-12-01_232824_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T23:28:24

## Steps

- `23:28:24` **input** - OK: On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip, 32.0 MB, sha256 203509350f574f81... -> `input.json`
- `23:28:47` **load** - OK (23.3 s): 2026-08: 608,389 rows in file, 84,271 AA, 27,885 AA x DFW loaded, 0 rejected; DFW on-time 71.73% -> `load.json`
- `23:29:22` **analyst** - OK (35.2 s): window 2025-09..2026-08: 329,960 flights (319,537 completed), 3,534 route/time cells, 110,873 DFW turn pairs
- `23:30:04` **planner+reviewer** - OK (41.5 s): 980 lines: 5 recommended, 792 no change, 183 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `23:30:04` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-08; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-08.csv`, `brief_2026-08.md`
- `23:30:14` **verify** - OK (9.4 s): rules PASS (5); coverage PASS (329960); recompute PASS (963); arithmetic PASS (980); ranks PASS (5); load PASS (37) -> `verify.json`
- `23:30:14` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `23:30:14` **awaiting approval** - INFO: brief 2026-08 is PENDING. A person approves with: python -m fpp approve 2026-08 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_232824_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p"
- `23:47:11` **reviewer-agent** - OK: Figures PASS; SUPERSEDED by the final labelled run (brief footnote still had the old ranking text) -> `reviewer_report.md`
