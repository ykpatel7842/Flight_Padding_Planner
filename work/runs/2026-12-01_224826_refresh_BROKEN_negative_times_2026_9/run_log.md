# Run 2026-12-01_224826_refresh_BROKEN_negative_times_2026_9

- Command: `fpp --db data/synth_broken.db refresh data/test_files/BROKEN_negative_times_2026_9.csv`
- Database: `data\synth_broken.db` (SYNTHETIC data)
- Started: 2026-12-01T22:48:26

## Steps

- `22:48:26` **input** - OK: BROKEN_negative_times_2026_9.csv, 0.4 MB, sha256 520108e6f50971f2... -> `input.json`
- `22:48:27` **stopped** - FAIL: LoadError: BROKEN_negative_times_2026_9.csv: 146 of 2,948 AA x DFW rows (5.0%) failed value checks, above the 1% limit, so nothing was loaded. Problems: actual block <= 0 or > 1440 min x146. Re-download the month from BTS or fix the file and try again.

## Outcome: STOPPED

The run stopped at the step above. Nothing after it ran. If the Loader refused the file, the database was not changed.
