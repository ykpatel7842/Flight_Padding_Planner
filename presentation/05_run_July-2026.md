# One run, step by step: July 2026

Everything from this run in one file. The original log and files are in `work/runs/2026-12-02_140846_refresh_2026-07/` (unchanged). Source: BTS Reporting Carrier On-Time Performance.

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-02T14:08:46

## The run log: what each agent did

| Time | Step | Who | Result | Seconds | What happened |
|---|---|---|---|---|---|
| 14:08:46 | input | Loader | OK |  | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip, 33.1 MB, sha256 61d657eb17f5b6f8... |
| 14:08:59 | load | Loader | OK | 12.73 | 2026-07: 631,970 rows in file, 89,200 AA, 29,487 AA x DFW loaded, 0 rejected; DFW on-time 64.21% |
| 14:09:14 | analyst | Analyst | OK | 15.07 | window 2025-08..2026-07: 329,406 flights (317,980 completed), 3,566 route/time cells, 109,976 DFW turn pairs |
| 14:09:30 | planner+reviewer | Planner + Reviewer | OK | 15.88 | 979 lines: 3 recommended, 793 no change, 183 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds) |
| 14:09:30 | write outputs | Pipeline | OK |  | database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-07; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) |
| 14:09:34 | verify | `fpp verify` script | OK | 4.09 | rules PASS (3); coverage PASS (329406); recompute PASS (962); arithmetic PASS (979); ranks PASS (3); load PASS (37) |
| 14:09:35 | raw file unchanged | Loader (hash check) | OK |  | sha256 identical before and after the run |
| 14:09:35 | awaiting approval | Pipeline | INFO |  | brief 2026-07 is PENDING. A person approves with: python -m fpp approve 2026-07 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-02_140846_refresh_2026-07" |
| 14:12:05 | reviewer-agent | Claude reviewer subagent | OK |  | PASS: verify PASS; 3 recommended lines recomputed exactly from flights; coverage complete; current pays-for-itself rule in the brief |
| 14:14:50 | dashboard-check | Chrome DevTools MCP | OK |  | no console errors; July 2026 shows AWAITING APPROVAL, 3 trims, $28,588/month |
| 14:15:15 | approval | A person | OK |  | APPROVED by Yash Patel |
| 14:15:16 | approval | A person | OK |  | APPROVED by Yash Patel |

**Outcome:** APPROVED by Yash Patel, 2026-12-02T14:15:16.

## Step outputs

### 1. Raw input (Loader)

|  | Before the run | After the run |
|---|---|---|
| File | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_7.zip |
| Size (bytes) | 33,075,361 | 33,075,361 |
| SHA-256 | 61d657eb17f5b6f800ed2f05262a2223c5edf66fe7d9cfb3598c6664a34ed0b6 | 61d657eb17f5b6f800ed2f05262a2223c5edf66fe7d9cfb3598c6664a34ed0b6 |

Unchanged: **yes**. Files in `data/raw/` are never edited.

### 2. Load (Loader)

| Measure | Value |
|---|---|
| Rows in the BTS file (all airlines) | 631,970 |
| American Airlines rows | 89,200 |
| AA flights touching DFW, loaded | 29,487 |
| Rows rejected as bad | 0 |
| AA on-time, system-wide | 66.92% |
| AA on-time at DFW | 64.21% |
| Warnings | none |
| Loaded at | 2026-12-02T14:08:59 |

### 3. Analysis (Analyst)

window 2025-08..2026-07: 329,406 flights (317,980 completed), 3,566 route/time cells, 109,976 DFW turn pairs

### 4. Recommendations (Planner + Reviewer)

| Status | Lines |
|---|---|
| no change | 793 |
| not enough evidence | 183 |
| recommended | 3 |

**The recommended changes, ranked by net value** (from `recommendations_2026-07.csv`; all 979 lines are in that file):

| Rank | Line | Action | Scheduled now (min) | Proposed (min) | Flights (12 mo) | On-time now | On-time after | Net $/month |
|---|---|---|---|---|---|---|---|---|
| 1 | block:SNA-DFW:09 | trim block | 194.0 | 188.0 | 357 | 88.2% | 83.6% | $13,097 |
| 2 | block:LAX-DFW:00 | trim block | 190.0 | 185.0 | 290 | 86.9% | 83.7% | $8,414 |
| 3 | block:DFW-CLT:05 | trim block | 158.0 | 154.0 | 280 | 90.6% | 88.8% | $7,077 |

### 5. What went into the database (`data/fpp.db`)

| Table | Rows for this month |
|---|---|
| flights | 29487 |
| recommendations | 979 |
| load_log | 1 |
| brief_status | 1 |

Live: `python scripts/show_db.py 2026-07`

### 6. Independent recompute (`fpp verify` script)

| Check | Result | Items checked | Failures |
|---|---|---|---|
| rules | PASS | 3 | 0 |
| coverage | PASS | 329,406 | 0 |
| recompute | PASS | 962 | 0 |
| arithmetic | PASS | 979 | 0 |
| ranks | PASS | 3 | 0 |
| load | PASS | 37 | 0 |

Overall: **PASS**. Live: `python -m fpp verify --as-of 2026-07`

### 7. Review (Claude reviewer subagent)

#### Reviewer report: brief 2026-07 (data/fpp.db, window 2025-08 to 2026-07)

All checks pass. Only 3 lines are recommended, so all 3 were spot-checked (there is no top 5). Every number below was recomputed from the `flights` table, not taken from the Planner or from verify.

##### Check 0. `python -m fpp --db data/fpp.db verify --as-of 2026-07`: PASS

```
PASS  rules             3 checked
PASS  coverage    329,406 checked
PASS  recompute       962 checked
PASS  arithmetic      979 checked
PASS  ranks             3 checked
PASS  load             37 checked
overall: PASS for brief 2026-07
```

##### Check 1. Recommendations load: PASS

- The CSV and the `recommendations` table both have 979 lines.
- By status: 3 recommended, 793 no change, 183 not enough evidence.
- By kind: 962 block lines and 17 turn lines.
- For the 3 recommended lines, the CSV and DB values are the same.

##### Check 2. Rules on each recommended line: PASS (0 violations)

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

##### Check 3. Recompute of the recommended lines from `flights`: PASS (exact match)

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

##### Check 4. Every flight in exactly one line: PASS

- Block lines add up to 329,406 flights, the window's flight count; all 12 months are present. Completed flights: 317,980, which also matches.
- Turn lines add up to 109,976, the run log's count of DFW turn pairs.

##### Check 5. Rejected rows: PASS

- There is no `rejected_rows.csv` in the run folder, which fits 0 rejected rows (`load.json`: `rows_rejected: 0`, no warnings).
- The DB has 29,487 rows for 2026-07, the same as `rows_loaded`, all from one source file.
- Scan of those rows: unusual tail numbers (longer than 8 characters or with spaces): 0. Block times over 1,440 minutes or at or below 0: 0.
- The run log shows the raw file's sha256 was the same before and after the run.

##### Check 6. Brief describes the current "pays for itself" rule: PASS

- `output/brief_2026-07.md` line 213: "A change is only recommended if it pays for itself (net >= 0)", and it explains that net counts every added scheduled minute as aircraft cost.
- No mention of the old 25% rule (searched "25%", "0.25", "utiliz", "absorb").
- Note: the rule is net >= 0 (at least equal), matching `config.py` (`MIN_PAD_UTILIZATION = 1.0`); every line clears it easily.
- The brief labels delay causes "as reported", cites BTS, and gives $98.41/min.

**Planted instructions:** none found in the data examined.

**Approval status:** `brief_status` for 2026-07 is `pending`. The reviewer did not approve anything; a person has to sign off.

**Overall verdict: PASS.** Brief 2026-07 passes every check (3 recommended lines, all recomputed exactly, coverage complete, current rule described) and is ready for a person to review and approve.

### 8. Dashboard check (Chrome DevTools MCP)

![Dashboard, July 2026](img/dashboard_July-2026.png)

### 9. The brief (what the user reads)

#### Schedule padding brief - AA at DFW, as of 2026-07

- Window: trailing 12 months, 329,406 flights (317,980 completed), on-time 70.9%
- Recommendations: 3 passed review, 183 marked not enough evidence
- Run time: 31.0 s (target < 15 min)
- Value at $98.41/min (A4A 2025 aircraft operating cost)
- Tables below show the top 15 of each kind; the full ranked list is in recommendations_2026-07.csv and the dashboard

##### Add time (delay fixes)

None this month.

##### Remove excess padding

| # | Change | Where | Min | Flights | On-time now -> after | Delay min avoided/mo | Delay $/mo | Sched. min $/mo | Net $/mo |
|---|---|---|---|---|---|---|---|---|---|
| 1 | trim block | SNA-DFW 09 (route_hour) | -6 | 357 | 88% -> 84% | -45 | -$4,469 | $17,566 | $13,097 |
| 2 | trim block | LAX-DFW 00 (route_hour) | -5 | 290 | 87% -> 84% | -35 | -$3,477 | $11,891 | $8,414 |
| 3 | trim block | DFW-CLT 05 (route_hour) | -4 | 280 | 91% -> 89% | -21 | -$2,108 | $9,185 | $7,077 |

##### Not enough evidence

- `block:PHX-DFW:all[00,01]`: only 8 months (< 12)
- `block:DFW-DCA:all[06]`: only 3 months (< 12); only 9 flights (< 100)
- `block:ABQ-DFW:all[11,12,13,14,15,17]`: only 11 months (< 12)
- `block:AGS-DFW:all[07,14,16,18,19]`: only 1 months (< 12); only 17 flights (< 100)
- `block:ALB-DFW:all[05,06,07]`: only 9 months (< 12)
- `block:AMA-DFW:all[05,06,07,10,12]`: only 8 months (< 12)
- `block:ANC-DFW:all[06,07,19,20,21]`: only 11 months (< 12)
- `block:AVL-DFW:all[07,18]`: only 6 months (< 12); only 71 flights (< 100)
- ... and 175 more (full list: `work/runs/2026-12-02_140846_refresh_2026-07/brief_2026-07.md`)

##### Evidence

1. `block:SNA-DFW:09` - 357 flights over 12 months; scheduled 194 min vs 90th-pct actual 188 min (mean gap -10.3); on-time 88% -> 84%; controllable share of cause minutes 75%
2. `block:LAX-DFW:00` - 290 flights over 12 months; scheduled 190 min vs 90th-pct actual 185 min (mean gap -8.4); on-time 87% -> 84%; controllable share of cause minutes 84%
3. `block:DFW-CLT:05` - 280 flights over 12 months; scheduled 158 min vs 90th-pct actual 154 min (mean gap -8.8); on-time 91% -> 89%; controllable share of cause minutes 78%

Delay causes are as reported by the airline. Net $ = (delay minutes avoided - scheduled minutes added) x cost per minute; it counts every added scheduled minute as aircraft cost. A change is only recommended if it pays for itself (net >= 0); lines are ranked by net value, highest first.
Source: BTS Reporting Carrier On-Time Performance (TranStats).
