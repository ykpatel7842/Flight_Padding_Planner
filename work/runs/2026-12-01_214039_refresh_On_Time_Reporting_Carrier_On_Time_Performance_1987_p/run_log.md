# Run 2026-12-01_214039_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p

- Command: `fpp refresh --month 2026-09`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T21:40:39

## Steps

- `21:40:39` **input** - OK: On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip, 28.1 MB, sha256 df860a15cf6fa004... -> `input.json`
- `21:41:05` **load** - OK (26.4 s): 2026-09: 570,266 rows in file, 80,751 AA, 27,095 AA x DFW loaded, 0 rejected; DFW on-time 72.15% -> `load.json`
- `21:41:43` **analyst** - OK (38.1 s): window 2025-10..2026-09: 331,354 flights (321,530 completed), 3,563 route/time cells, 111,555 DFW turn pairs
- `21:42:19` **planner+reviewer** - OK (35.6 s): 981 lines: 223 recommended, 583 no change, 175 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `21:42:19` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-09; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-09.csv`, `brief_2026-09.md`
- `21:42:27` **verify** - OK (8.0 s): rules PASS (223); coverage PASS (331354); recompute PASS (964); arithmetic PASS (981); ranks PASS (223); load PASS (37) -> `verify.json`
- `21:42:27` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `21:42:27` **awaiting approval** - INFO: brief 2026-09 is PENDING. A person approves with: python -m fpp approve 2026-09 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_214039_refresh_On_Time_Reporting_Carrier_On_Time_Performance_1987_p"
- `21:43:48` **dashboard-check** - OK: September 2026 brief renders as AWAITING APPROVAL; no console errors -> `dashboard.png`
- `21:48:55` **reviewer-agent** - OK: PASS: all rules met, top 5 recompute exactly, 0 rejected rows -> `reviewer_report.md`
- `21:52:27` **approval** - OK: APPROVED by Yash Patel

## Outcome: APPROVED - brief is live on the dashboard
- `22:34:58` **dashboard-check** - OK: Retook full-page screenshot (viewport 1400x3300 via DevTools emulation); September 2026 shows APPROVED; no console errors -> `dashboard.png`
