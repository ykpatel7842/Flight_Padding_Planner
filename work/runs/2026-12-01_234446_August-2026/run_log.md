# Run 2026-12-01_234446_August-2026

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip --label August-2026`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T23:44:46

## Steps

- `23:44:46` **input** - OK: On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip, 32.0 MB, sha256 203509350f574f81... -> `input.json`
- `23:44:58` **load** - OK (12.1 s): 2026-08: 608,389 rows in file, 84,271 AA, 27,885 AA x DFW loaded, 0 rejected; DFW on-time 71.73% -> `load.json`
- `23:45:13` **analyst** - OK (14.5 s): window 2025-09..2026-08: 329,960 flights (319,537 completed), 3,534 route/time cells, 110,873 DFW turn pairs
- `23:45:28` **planner+reviewer** - OK (15.1 s): 980 lines: 5 recommended, 792 no change, 183 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `23:45:28` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-08; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-08.csv`, `brief_2026-08.md`
- `23:45:32` **verify** - OK (3.5 s): rules PASS (5); coverage PASS (329960); recompute PASS (963); arithmetic PASS (980); ranks PASS (5); load PASS (37) -> `verify.json`
- `23:45:32` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `23:45:32` **awaiting approval** - INFO: brief 2026-08 is PENDING. A person approves with: python -m fpp approve 2026-08 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_234446_August-2026"
- `23:51:30` **reviewer-agent** - OK: PASS: 5 trims, +$52,739.56/month net, all recomputed from flights table; 3 lines end below 85% on-time -> `reviewer_report.md`
- `23:51:33` **dashboard-check** - OK: August 2026 renders as AWAITING APPROVAL; full-page screenshot (1400x3700 viewport); no console errors -> `dashboard.png`
- `23:52:38` **approval** - OK: APPROVED by Yash Patel

## Outcome: APPROVED - brief is live on the dashboard
