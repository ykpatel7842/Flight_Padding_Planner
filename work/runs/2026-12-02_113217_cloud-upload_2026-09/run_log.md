# Run 2026-12-02_113217_cloud-upload_2026-09

- Command: `fpp cloud-upload --as-of 2026-09`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-02T11:32:17

## Steps

- `11:32:17` **approved brief** - OK: brief 2026-09 is approved; copying it to the class MySQL database (connection details in .env, not logged)
- `11:33:28` **upload flights** - OK (70.2 s): 331,354 rows in the cloud, 331,354 expected
- `11:33:28` **upload load_log** - OK (0.3 s): 12 rows in the cloud, 12 expected
- `11:33:35` **upload recommendations** - OK (7.5 s): 25,709 rows in the cloud, 25,709 expected
- `11:33:36` **upload cell_stats** - OK (0.9 s): 3,563 rows in the cloud, 3,563 expected
- `11:33:37` **upload turn_stats** - OK (0.3 s): 18 rows in the cloud, 18 expected
- `11:33:37` **upload run_log** - OK (0.3 s): 9 rows in the cloud, 9 expected
- `11:33:37` **upload brief_status** - OK (0.3 s): 2 rows in the cloud, 2 expected
- `11:33:37` **upload simulate_real.json** - OK: 0.0 MB
- `11:33:40` **upload fpp_models.joblib** - OK: 3.3 MB
- `11:33:42` **check recommended lines and net value** - OK: local 4 lines $38,535.72, cloud 4 lines $38,535.72
- `11:33:42` **check flights per month** - OK: 12 months, 331,354 flights

## Outcome: UPLOADED - cloud copy matches SQLite
