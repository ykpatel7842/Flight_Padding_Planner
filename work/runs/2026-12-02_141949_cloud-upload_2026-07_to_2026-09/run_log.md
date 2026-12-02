# Run 2026-12-02_141949_cloud-upload_2026-07_to_2026-09

- Command: `fpp cloud-upload --as-of 2026-07 2026-08 2026-09`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-02T14:19:49

## Steps

- `14:19:49` **approved briefs** - OK: briefs 2026-07, 2026-08, 2026-09 are approved; copying them to the class MySQL database (connection details in .env, not logged)
- `14:21:05` **upload flights** - OK (74.9 s): 384,386 rows in the cloud, 384,386 expected
- `14:21:06` **upload load_log** - OK (0.3 s): 14 rows in the cloud, 14 expected
- `14:21:12` **upload recommendations** - OK (6.3 s): 25,709 rows in the cloud, 25,709 expected
- `14:21:14` **upload cell_stats** - OK (1.8 s): 10,663 rows in the cloud, 10,663 expected
- `14:21:14` **upload turn_stats** - OK (0.4 s): 54 rows in the cloud, 54 expected
- `14:21:15` **upload run_log** - OK (0.3 s): 30 rows in the cloud, 30 expected
- `14:21:15` **upload brief_status** - OK (0.3 s): 3 rows in the cloud, 3 expected
- `14:21:15` **upload simulate_real.json** - OK: 0.0 MB
- `14:21:17` **upload fpp_models.joblib** - OK: 3.3 MB
- `14:21:20` **check 2026-07 recommended lines and net value** - OK: local 3 lines $28,588.10, cloud 3 lines $28,588.10
- `14:21:20` **check 2026-08 recommended lines and net value** - OK: local 5 lines $52,739.56, cloud 5 lines $52,739.56
- `14:21:20` **check 2026-09 recommended lines and net value** - OK: local 4 lines $38,535.72, cloud 4 lines $38,535.72
- `14:21:20` **check flights per month** - OK: 14 months (2025-08 to 2026-09), 384,386 flights

## Outcome: UPLOADED - cloud copy matches SQLite
