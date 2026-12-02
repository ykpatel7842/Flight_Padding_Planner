# Run 2026-12-01_213808_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T21:38:08

## Steps

- `21:38:08` **input** - OK: On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip, 32.0 MB, sha256 203509350f574f81... -> `input.json`
- `21:38:28` **load** - OK (20.5 s): 2026-08: 608,389 rows in file, 84,271 AA, 27,885 AA x DFW loaded, 0 rejected; DFW on-time 71.73% -> `load.json`
- `21:38:58` **analyst** - OK (29.5 s): window 2025-09..2026-08: 329,960 flights (319,537 completed), 3,534 route/time cells, 110,873 DFW turn pairs
- `21:39:32` **planner+reviewer** - OK (33.8 s): 980 lines: 230 recommended, 567 no change, 183 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `21:39:32` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-08; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-08.csv`, `brief_2026-08.md`
- `21:39:40` **verify** - OK (8.3 s): rules PASS (230); coverage PASS (329960); recompute PASS (963); arithmetic PASS (980); ranks PASS (230); load PASS (36) -> `verify.json`
- `21:39:40` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `21:39:40` **awaiting approval** - INFO: brief 2026-08 is PENDING. A person approves with: python -m fpp approve 2026-08 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_213808_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p"
- `21:42:10` **dashboard-check** - OK: August 2026 brief renders as AWAITING APPROVAL; no console errors -> `dashboard.png`
- `21:44:17` **reviewer-agent** - OK: PASS: all rules met, top 5 recompute exactly, 0 rejected rows -> `reviewer_report.md`
- `21:52:24` **approval** - OK: APPROVED by Yash Patel

## Outcome: APPROVED - brief is live on the dashboard
- `22:34:54` **dashboard-check** - OK: Retook full-page screenshot (viewport 1400x3300 via DevTools emulation); August 2026 shows APPROVED; no console errors -> `dashboard.png`
