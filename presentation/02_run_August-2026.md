# One run, step by step: August 2026

Everything from this run in one file. The original log and files are in `work/runs/2026-12-01_234446_August-2026/` (unchanged). Source: BTS Reporting Carrier On-Time Performance.

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip --label August-2026`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T23:44:46

## The run log: what each agent did

| Time | Step | Who | Result | Seconds | What happened |
|---|---|---|---|---|---|
| 23:44:46 | input | Loader | OK |  | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip, 32.0 MB, sha256 203509350f574f81... |
| 23:44:58 | load | Loader | OK | 12.11 | 2026-08: 608,389 rows in file, 84,271 AA, 27,885 AA x DFW loaded, 0 rejected; DFW on-time 71.73% |
| 23:45:13 | analyst | Analyst | OK | 14.51 | window 2025-09..2026-08: 329,960 flights (319,537 completed), 3,534 route/time cells, 110,873 DFW turn pairs |
| 23:45:28 | planner+reviewer | Planner + Reviewer | OK | 15.15 | 980 lines: 5 recommended, 792 no change, 183 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds) |
| 23:45:28 | write outputs | Pipeline | OK |  | database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-08; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) |
| 23:45:32 | verify | `fpp verify` script | OK | 3.51 | rules PASS (5); coverage PASS (329960); recompute PASS (963); arithmetic PASS (980); ranks PASS (5); load PASS (37) |
| 23:45:32 | raw file unchanged | Loader (hash check) | OK |  | sha256 identical before and after the run |
| 23:45:32 | awaiting approval | Pipeline | INFO |  | brief 2026-08 is PENDING. A person approves with: python -m fpp approve 2026-08 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_234446_August-2026" |
| 23:51:30 | reviewer-agent | Claude reviewer subagent | OK |  | PASS: 5 trims, +$52,739.56/month net, all recomputed from flights table; 3 lines end below 85% on-time |
| 23:51:33 | dashboard-check | Chrome DevTools MCP | OK |  | August 2026 renders as AWAITING APPROVAL; full-page screenshot (1400x3700 viewport); no console errors |
| 23:52:38 | approval | A person | OK |  | APPROVED by Yash Patel |

**Outcome:** APPROVED by Yash Patel, 2026-12-01T23:52:38.

## Step outputs

### 1. Raw input (Loader)

|  | Before the run | After the run |
|---|---|---|
| File | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_8.zip |
| Size (bytes) | 32,030,583 | 32,030,583 |
| SHA-256 | 203509350f574f81728ca51175a17360d0413aa990512f8e0c8f1342f5baf23a | 203509350f574f81728ca51175a17360d0413aa990512f8e0c8f1342f5baf23a |

Unchanged: **yes**. Files in `data/raw/` are never edited.

### 2. Load (Loader)

| Measure | Value |
|---|---|
| Rows in the BTS file (all airlines) | 608,389 |
| American Airlines rows | 84,271 |
| AA flights touching DFW, loaded | 27,885 |
| Rows rejected as bad | 0 |
| AA on-time, system-wide | 71.54% |
| AA on-time at DFW | 71.73% |
| Warnings | none |
| Loaded at | 2026-12-01T23:44:58 |

### 3. Analysis (Analyst)

window 2025-09..2026-08: 329,960 flights (319,537 completed), 3,534 route/time cells, 110,873 DFW turn pairs

### 4. Recommendations (Planner + Reviewer)

| Status | Lines |
|---|---|
| no change | 792 |
| not enough evidence | 183 |
| recommended | 5 |

**The recommended changes, ranked by net value** (from `recommendations_2026-08.csv`; all 980 lines are in that file):

| Rank | Line | Action | Scheduled now (min) | Proposed (min) | Flights (12 mo) | On-time now | On-time after | Net $/month |
|---|---|---|---|---|---|---|---|---|
| 1 | block:SNA-DFW:08 | trim block | 199.0 | 189.0 | 333 | 85.6% | 80.1% | $18,599 |
| 2 | block:ONT-DFW:23 | trim block | 181.0 | 173.0 | 258 | 85.1% | 81.9% | $12,900 |
| 3 | block:SNA-DFW:09 | trim block | 194.0 | 189.0 | 358 | 89.1% | 86.0% | $11,170 |
| 4 | block:LAX-DFW:00 | trim block | 188.0 | 185.0 | 291 | 87.0% | 85.2% | $5,109 |
| 5 | block:PHX-DFW:09 | trim block | 158.0 | 155.0 | 273 | 85.8% | 83.6% | $4,962 |

### 5. What went into the database (`data/fpp.db`)

| Table | Rows for this month |
|---|---|
| flights | 27885 |
| recommendations | 980 |
| load_log | 1 |
| brief_status | 1 |

Live: `python scripts/show_db.py 2026-08`

### 6. Independent recompute (`fpp verify` script)

| Check | Result | Items checked | Failures |
|---|---|---|---|
| rules | PASS | 5 | 0 |
| coverage | PASS | 329,960 | 0 |
| recompute | PASS | 963 | 0 |
| arithmetic | PASS | 980 | 0 |
| ranks | PASS | 5 | 0 |
| load | PASS | 37 | 0 |

Overall: **PASS**. Live: `python -m fpp verify --as-of 2026-08`

### 7. Review (Claude reviewer subagent)

#### Reviewer subagent report: brief 2026-08 (data/fpp.db), final run August-2026

Overall verdict: **PASS**. 5 recommended lines, all block-time trims, total **+$52,739.56 / month** net. All numbers match the reviewer's own recompute from the `flights` table (own script, not the project's code). Brief left PENDING: the reviewer does not approve.

##### fpp verify --as-of 2026-08
| check | result | items |
|---|---|---|
| rules | PASS | 5 |
| coverage | PASS | 329,960 |
| recompute | PASS | 963 |
| arithmetic | PASS | 980 |
| ranks | PASS | 5 |
| load | PASS | 37 |

##### Recompute (window 2025-09..2026-08: 329,960 flights, 319,537 completed, on-time 71.68%)
| # | Line | Flights | Months | Current block | 90th-pct actual | Change | On-time before -> after | Delay min/mo | Sched min/mo | Net $/mo | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SNA-DFW 08 | 333 | 12 | 199 | 189.0 | -10 | 85.6% -> 80.1% | -88.50 | -277.50 | 18,599.49 | PASS |
| 2 | ONT-DFW 23 | 258 | 12 | 181 | 173.0 | -8 | 85.1% -> 81.9% | -40.92 | -172.00 | 12,899.91 | PASS |
| 3 | SNA-DFW 09 | 358 | 12 | 194 | 189.0 | -5 | 89.1% -> 86.0% | -35.67 | -149.17 | 11,169.53 | PASS |
| 4 | LAX-DFW 00 | 291 | 12 | 188 | 185.0 | -3 | 87.0% -> 85.2% | -20.83 | -72.75 | 5,109.12 | PASS |
| 5 | PHX-DFW 09 | 273 | 12 | 158 | 155.3 | -3 | 85.8% -> 83.6% | -17.83 | -68.25 | 4,961.50 | PASS |

Mean gaps (-12.2, -11.9, -10.8, -8.1, -7.8) and controllable shares (87%, 92%, 82%, 83%, 54%, as reported by the airline) match the evidence text. The DB `recommendations` table matches the CSV (980 rows).

##### Checks
- **Evidence gate: PASS.** 12 months and >= 255 flights on every line; changes <= 10 min (cap 30); all round 1; all >= 85% on time before the trim.
- **Net value >= 0: PASS.** All 5 lines positive.
- **Ranks follow net value: PASS.** Strictly descending; no rank on non-recommended lines.
- **Coverage: PASS.** Block lines sum to 329,960 (= window); turn lines sum to 110,873 (= DFW turn pairs).
- **Pays-for-itself rule (MIN_PAD_UTILIZATION = 1.0): PASS.** No add-block line passes, and every turn line is "no change"; "Add time: None this month" is consistent.
- **Not-enough-evidence lines: PASS.** 183 lines; notes match months and flights (e.g. PHX-DFW all[00,01] 8 months; RAP-DFW 2 months, 3 flights).
- **Brief text: PASS**, with one wording note. The footnote's "only recommended if it pays for itself" is enforced in code for additions only (`planner._worth_adding`); it holds for trims anyway, because a trim cannot have a negative net value.
- **rejected_rows.csv: N/A.** 0 rejected rows (27,885 AA x DFW loaded); raw file hash unchanged.
- **Planted instructions:** none found.

##### For the approver: on-time cost of the trims
Together the 5 trims save 739.7 scheduled minutes per month and add 203.8 delay minutes and about 4.0 late flights per month. Every line's on-time rate falls (by 1.8 to 5.5 points). Three lines end **below 85%**: SNA-DFW 08 (80.1%), ONT-DFW 23 (81.9%) and PHX-DFW 09 (83.6%). The rule only checks on-time before the trim.

### 8. Dashboard check (Chrome DevTools MCP)

![Dashboard, August 2026](img/dashboard_August-2026.png)

### 9. The brief (what the user reads)

#### Schedule padding brief - AA at DFW, as of 2026-08

- Window: trailing 12 months, 329,960 flights (319,537 completed), on-time 71.7%
- Recommendations: 5 passed review, 183 marked not enough evidence
- Run time: 29.7 s (target < 15 min)
- Value at $98.41/min (A4A 2025 aircraft operating cost)
- Tables below show the top 15 of each kind; the full ranked list is in recommendations_2026-08.csv and the dashboard

##### Add time (delay fixes)

None this month.

##### Remove excess padding

| # | Change | Where | Min | Flights | On-time now -> after | Delay min avoided/mo | Delay $/mo | Sched. min $/mo | Net $/mo |
|---|---|---|---|---|---|---|---|---|---|
| 1 | trim block | SNA-DFW 08 (route_hour) | -10 | 333 | 86% -> 80% | -88 | -$8,709 | $27,309 | $18,599 |
| 2 | trim block | ONT-DFW 23 (route_hour) | -8 | 258 | 85% -> 82% | -41 | -$4,027 | $16,927 | $12,900 |
| 3 | trim block | SNA-DFW 09 (route_hour) | -5 | 358 | 89% -> 86% | -36 | -$3,510 | $14,679 | $11,170 |
| 4 | trim block | LAX-DFW 00 (route_hour) | -3 | 291 | 87% -> 85% | -21 | -$2,050 | $7,159 | $5,109 |
| 5 | trim block | PHX-DFW 09 (route_hour) | -3 | 273 | 86% -> 84% | -18 | -$1,755 | $6,716 | $4,962 |

##### Not enough evidence

- `block:PHX-DFW:all[00,01]`: only 8 months (< 12)
- `block:RAP-DFW:all[10,14,17]`: only 2 months (< 12); only 3 flights (< 100)
- `block:ABQ-DFW:all[11,12,13,14,15,17]`: only 11 months (< 12)
- `block:AGS-DFW:all[07,14,16,18,19]`: only 1 months (< 12); only 17 flights (< 100)
- `block:ALB-DFW:all[05,06,07]`: only 9 months (< 12)
- `block:AMA-DFW:all[06,07,10,12]`: only 8 months (< 12)
- `block:ANC-DFW:all[06,07,19,20,21]`: only 11 months (< 12)
- `block:AVL-DFW:all[07]`: only 5 months (< 12); only 70 flights (< 100)
- ... and 175 more (full list: `work/runs/2026-12-01_234446_August-2026/brief_2026-08.md`)

##### Evidence

1. `block:SNA-DFW:08` - 333 flights over 12 months; scheduled 199 min vs 90th-pct actual 189 min (mean gap -12.2); on-time 86% -> 80%; controllable share of cause minutes 87%
2. `block:ONT-DFW:23` - 258 flights over 12 months; scheduled 181 min vs 90th-pct actual 173 min (mean gap -11.9); on-time 85% -> 82%; controllable share of cause minutes 92%
3. `block:SNA-DFW:09` - 358 flights over 12 months; scheduled 194 min vs 90th-pct actual 189 min (mean gap -10.8); on-time 89% -> 86%; controllable share of cause minutes 82%
4. `block:LAX-DFW:00` - 291 flights over 12 months; scheduled 188 min vs 90th-pct actual 185 min (mean gap -8.1); on-time 87% -> 85%; controllable share of cause minutes 83%
5. `block:PHX-DFW:09` - 273 flights over 12 months; scheduled 158 min vs 90th-pct actual 155 min (mean gap -7.8); on-time 86% -> 84%; controllable share of cause minutes 54%

Delay causes are as reported by the airline. Net $ = (delay minutes avoided - scheduled minutes added) x cost per minute; it counts every added scheduled minute as aircraft cost. A change is only recommended if it pays for itself (net >= 0); lines are ranked by net value, highest first.
Source: BTS Reporting Carrier On-Time Performance (TranStats).
