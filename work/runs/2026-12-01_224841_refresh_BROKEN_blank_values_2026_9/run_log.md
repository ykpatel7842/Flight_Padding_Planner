# Run 2026-12-01_224841_refresh_BROKEN_blank_values_2026_9

- Command: `fpp --db data/synth_broken.db refresh data/test_files/BROKEN_blank_values_2026_9.csv`
- Database: `data\synth_broken.db` (SYNTHETIC data)
- Started: 2026-12-01T22:48:41

## Steps

- `22:48:41` **input** - OK: BROKEN_blank_values_2026_9.csv, 0.4 MB, sha256 733b5d2f0371f72d... -> `input.json`
- `22:48:41` **load** - WARN (0.5 s): 2026-09: 3,183 rows in file, 3,036 AA, 2,943 AA x DFW loaded, 5 rejected; DFW on-time 90.33%. Warnings: 5 row(s) dropped for bad values (blank crs_elapsed x5) -> `load.json`, `rejected_rows.csv`
- `22:48:41` **file raw input** - OK: moved into C:\Users\ypate\Projects\Flight_Padding_Project\data\synthetic (read-only from here on)
- `22:48:44` **analyst** - OK (3.0 s): window 2025-10..2026-09: 36,111 flights (35,518 completed), 222 route/time cells, 4,814 DFW turn pairs
- `22:48:46` **planner+reviewer** - OK (1.9 s): 110 lines: 18 recommended, 87 no change, 5 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds)
- `22:48:46` **write outputs** - OK: database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-09; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) -> `recommendations_2026-09.csv`, `brief_2026-09.md`
- `22:48:47` **verify** - OK (1.1 s): rules PASS (18); coverage PASS (36111); recompute PASS (102); arithmetic PASS (110); ranks PASS (18); load PASS (37) -> `verify.json`
- `22:48:47` **raw file unchanged** - OK: sha256 identical before and after the run -> `input.json`
- `22:48:47` **awaiting approval** - INFO: brief 2026-09 is PENDING. A person approves with: python -m fpp approve 2026-09 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_224841_refresh_BROKEN_blank_values_2026_9"
