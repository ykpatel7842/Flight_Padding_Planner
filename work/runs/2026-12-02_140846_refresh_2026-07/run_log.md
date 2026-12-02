# Run 2026-12-02_140846_refresh_2026-07

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-02T14:08:46

## Steps

- `14:08:46` **input** - OK: On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip, 33.1 MB, sha256 61d657eb17f5b6f8... -> `input.json`
- `14:08:59` **load** - OK (12.7 s): 2026-07: 631,970 rows in file, 89,200 AA, 29,487 AA x DFW loaded, 0 rejected; DFW on-time 64.21% -> `load.json`
- `14:09:14` **analyst** - OK (15.1 s): window 2025-08..2026-07: 329,406 flights (317,980 completed), 3,566 route/time cells, 109,976 DFW turn pairs
- `14:09:30` **planner+reviewer** - OK (15.9 s): 979 lines: 3 recommended, 793 no change, 183 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `14:09:30` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-07; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-07.csv`, `brief_2026-07.md`
- `14:09:34` **verify** - OK (4.1 s): rules PASS (3); coverage PASS (329406); recompute PASS (962); arithmetic PASS (979); ranks PASS (3); load PASS (37) -> `verify.json`
- `14:09:35` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `14:09:35` **awaiting approval** - INFO: brief 2026-07 is PENDING. A person approves with: python -m fpp approve 2026-07 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-02_140846_refresh_2026-07"
- `14:12:05` **reviewer-agent** - OK: PASS: verify PASS; 3 recommended lines recomputed exactly from flights; coverage complete; current pays-for-itself rule in the brief -> `reviewer_report.md`
- `14:14:50` **dashboard-check** - OK: no console errors; July 2026 shows AWAITING APPROVAL, 3 trims, $28,588/month -> `dashboard.png`
- `14:15:15` **approval** - OK: APPROVED by Yash Patel

## Outcome: APPROVED - brief is live on the dashboard
- `14:15:16` **approval** - OK: APPROVED by Yash Patel

## Outcome: APPROVED - brief is live on the dashboard
