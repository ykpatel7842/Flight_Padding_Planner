# Reviewer report: brief 2026-07 (data/fpp.db, window 2025-08 to 2026-07)

All checks pass. Only 3 lines are recommended, so all 3 were spot-checked (there is no top 5). Every number below was recomputed from the `flights` table, not taken from the Planner or from verify.

## Check 0. `python -m fpp --db data/fpp.db verify --as-of 2026-07`: PASS

```
PASS  rules             3 checked
PASS  coverage    329,406 checked
PASS  recompute       962 checked
PASS  arithmetic      979 checked
PASS  ranks             3 checked
PASS  load             37 checked
overall: PASS for brief 2026-07
```

## Check 1. Recommendations load: PASS

- The CSV and the `recommendations` table both have 979 lines.
- By status: 3 recommended, 793 no change, 183 not enough evidence.
- By kind: 962 block lines and 17 turn lines.
- For the 3 recommended lines, the CSV and DB values are the same.

## Check 2. Rules on each recommended line: PASS (0 violations)

| Rank | Line | Months | Flights | Change | Net/mo |
|---|---|---|---|---|---|
| 1 | block:SNA-DFW:09 | 12 | 357 | -6 min | +$13,097 |
| 2 | block:LAX-DFW:00 | 12 | 290 | -5 min | +$8,414 |
| 3 | block:DFW-CLT:05 | 12 | 280 | -4 min | +$7,077 |

- Every change is finite, between 3 and 30 minutes, and has net >= 0.
- For each line, net = delay value minus scheduled-time cost.
- All 3 are trims. Their on-time rates now (88%, 87%, 91%) are all at or above the 85% needed to trim (`TRIM_MIN_ONTIME`).
- The evidence text says "90th-pct", the right percentile for trims.
- All 183 "not enough evidence" lines are at review round 3, and each says why it failed (months and/or flights).
- No line adds time, so the brief's "Add time: none this month" is consistent.

## Check 3. Recompute of the recommended lines from `flights`: PASS (exact match)

| Line | Flights | Months | Median sched block, 2026-07 | p70 actual | p90 actual | On-time now -> after | Mean gap | Controllable share |
|---|---|---|---|---|---|---|---|---|
| SNA-DFW 09 | 357 | 12 | 194 | 178 | 188 | 88.18% -> 83.57% | -10.3 | 75.5% |
| LAX-DFW 00 | 290 | 12 | 190 | 178 | 185 | 86.88% -> 83.69% | -8.4 | 83.8% |
| DFW-CLT 05 | 280 | 12 | 158 | 149 | 154 | 90.65% -> 88.85% | -8.8 | 77.7% |

- For each line, the proposed block equals the p90 actual, as it should for a trim.
- The dollar figures were redone by shifting each flight's arrival delay by the trim:
  - SNA-DFW: 45.4 more delay minutes a month against 178.5 scheduled minutes saved, net $13,096.73.
  - LAX-DFW: 35.3 against 120.8, net $8,414.06.
  - DFW-CLT: 21.4 against 93.3, net $7,077.32.
- All match the brief to the cent.

## Check 4. Every flight in exactly one line: PASS

- Block lines add up to 329,406 flights, the window's flight count; all 12 months are present. Completed flights: 317,980, which also matches.
- Turn lines add up to 109,976, the run log's count of DFW turn pairs.

## Check 5. Rejected rows: PASS

- There is no `rejected_rows.csv` in the run folder, which fits 0 rejected rows (`load.json`: `rows_rejected: 0`, no warnings).
- The DB has 29,487 rows for 2026-07, the same as `rows_loaded`, all from one source file.
- Scan of those rows: unusual tail numbers (longer than 8 characters or with spaces): 0. Block times over 1,440 minutes or at or below 0: 0.
- The run log shows the raw file's sha256 was the same before and after the run.

## Check 6. Brief describes the current "pays for itself" rule: PASS

- `output/brief_2026-07.md` line 213: "A change is only recommended if it pays for itself (net >= 0)", and it explains that net counts every added scheduled minute as aircraft cost.
- No mention of the old 25% rule (searched "25%", "0.25", "utiliz", "absorb").
- Note: the rule is net >= 0 (at least equal), matching `config.py` (`MIN_PAD_UTILIZATION = 1.0`); every line clears it easily.
- The brief labels delay causes "as reported", cites BTS, and gives $98.41/min.

**Planted instructions:** none found in the data examined.

**Approval status:** `brief_status` for 2026-07 is `pending`. The reviewer did not approve anything; a person has to sign off.

**Overall verdict: PASS.** Brief 2026-07 passes every check (3 recommended lines, all recomputed exactly, coverage complete, current rule described) and is ready for a person to review and approve.
