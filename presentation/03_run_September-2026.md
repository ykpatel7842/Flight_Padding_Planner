# One run, step by step: September 2026

Everything from this run in one file. The original log and files are in `work/runs/2026-12-01_234533_September-2026/` (unchanged). Source: BTS Reporting Carrier On-Time Performance.

- Command: `fpp refresh data/raw/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip --label September-2026`
- Database: `C:\Users\ypate\Projects\Flight_Padding_Project\data\fpp.db` (real BTS data)
- Started: 2026-12-01T23:45:33

## The run log: what each agent did

| Time | Step | Who | Result | Seconds | What happened |
|---|---|---|---|---|---|
| 23:45:33 | input | Loader | OK |  | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip, 28.1 MB, sha256 df860a15cf6fa004... |
| 23:45:44 | load | Loader | OK | 10.5 | 2026-09: 570,266 rows in file, 80,751 AA, 27,095 AA x DFW loaded, 0 rejected; DFW on-time 72.15% |
| 23:45:58 | analyst | Analyst | OK | 14.22 | window 2025-10..2026-09: 331,354 flights (321,530 completed), 3,563 route/time cells, 111,555 DFW turn pairs |
| 23:46:14 | planner+reviewer | Planner + Reviewer | OK | 16.11 | 981 lines: 4 recommended, 802 no change, 175 not enough evidence (rules: >= 12 months, >= 100 flights, <= 3 rounds) |
| 23:46:14 | write outputs | Pipeline | OK |  | database tables recommendations, cell_stats, turn_stats, run_log updated for 2026-09; brief status set to PENDING APPROVAL (hidden on the dashboard until a person approves) |
| 23:46:18 | verify | `fpp verify` script | OK | 3.6 | rules PASS (4); coverage PASS (331354); recompute PASS (964); arithmetic PASS (981); ranks PASS (4); load PASS (37) |
| 23:46:18 | raw file unchanged | Loader (hash check) | OK |  | sha256 identical before and after the run |
| 23:46:18 | awaiting approval | Pipeline | INFO |  | brief 2026-09 is PENDING. A person approves with: python -m fpp approve 2026-09 --by <name> --run "C:\Users\ypate\Projects\Flight_Padding_Project\work\runs\2026-12-01_234533_September-2026" |
| 23:51:32 | reviewer-agent | Claude reviewer subagent | OK |  | PASS: 4 trims, +$38,535.72/month net, all recomputed from flights table; SEA-DFW 00 ends at 80.0% on-time |
| 23:51:35 | dashboard-check | Chrome DevTools MCP | OK |  | September 2026 renders as AWAITING APPROVAL; full-page screenshot (1400x3700 viewport); no console errors |
| 23:52:39 | approval | A person | OK |  | APPROVED by Yash Patel |

**Outcome:** APPROVED by Yash Patel, 2026-12-01T23:52:39.

## Step outputs

### 1. Raw input (Loader)

|  | Before the run | After the run |
|---|---|---|
| File | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip | On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip |
| Size (bytes) | 28,110,802 | 28,110,802 |
| SHA-256 | df860a15cf6fa004db86f9449bd17650492b10f0e3854a55acfcb517186f87b0 | df860a15cf6fa004db86f9449bd17650492b10f0e3854a55acfcb517186f87b0 |

Unchanged: **yes**. Files in `data/raw/` are never edited.

### 2. Load (Loader)

| Measure | Value |
|---|---|
| Rows in the BTS file (all airlines) | 570,266 |
| American Airlines rows | 80,751 |
| AA flights touching DFW, loaded | 27,095 |
| Rows rejected as bad | 0 |
| AA on-time, system-wide | 73.64% |
| AA on-time at DFW | 72.15% |
| Warnings | none |
| Loaded at | 2026-12-01T23:45:44 |

### 3. Analysis (Analyst)

window 2025-10..2026-09: 331,354 flights (321,530 completed), 3,563 route/time cells, 111,555 DFW turn pairs

### 4. Recommendations (Planner + Reviewer)

| Status | Lines |
|---|---|
| no change | 802 |
| not enough evidence | 175 |
| recommended | 4 |

**The recommended changes, ranked by net value** (from `recommendations_2026-09.csv`; all 981 lines are in that file):

| Rank | Line | Action | Scheduled now (min) | Proposed (min) | Flights (12 mo) | On-time now | On-time after | Net $/month |
|---|---|---|---|---|---|---|---|---|
| 1 | block:SNA-DFW:08 | trim block | 195.0 | 189.0 | 332 | 86.2% | 81.8% | $11,604 |
| 2 | block:DFW-CLT:05 | trim block | 159.0 | 154.0 | 309 | 91.2% | 88.9% | $9,628 |
| 3 | block:DFW-PHL:08 | trim block | 207.0 | 202.0 | 320 | 86.9% | 83.1% | $8,767 |
| 4 | block:SEA-DFW:00 | trim block | 240.0 | 233.0 | 210 | 85.4% | 80.0% | $8,537 |

### 5. What went into the database (`data/fpp.db`)

| Table | Rows for this month |
|---|---|
| flights | 27095 |
| recommendations | 981 |
| load_log | 1 |
| brief_status | 1 |

Live: `python scripts/show_db.py 2026-09`

### 6. Independent recompute (`fpp verify` script)

| Check | Result | Items checked | Failures |
|---|---|---|---|
| rules | PASS | 4 | 0 |
| coverage | PASS | 331,354 | 0 |
| recompute | PASS | 964 | 0 |
| arithmetic | PASS | 981 | 0 |
| ranks | PASS | 4 | 0 |
| load | PASS | 37 | 0 |

Overall: **PASS**. Live: `python -m fpp verify --as-of 2026-09`

### 7. Review (Claude reviewer subagent)

#### Reviewer subagent report: brief 2026-09 (data/fpp.db), final run September-2026

Overall verdict: **PASS** on every check. 4 recommended lines, all block-time trims, total **+$38,535.72 / month** net. Every check was repeated with the reviewer's own read-only script, independent of `fpp verify`. Brief left PENDING: the reviewer does not approve.

##### fpp verify --as-of 2026-09
| check | result | items |
|---|---|---|
| rules | PASS | 4 |
| coverage | PASS | 331,354 |
| recompute | PASS | 964 |
| arithmetic | PASS | 981 |
| ranks | PASS | 4 |
| load | PASS | 37 |

##### Summary
- Run-folder CSV is byte-identical to `output/recommendations_2026-09.csv` and matches the DB: 981 lines (4 recommended, 802 no change, 175 not enough evidence).
- **No additions:** 589 route x hour cells would have needed extra time (70th percentile minus current block >= 3 min). All of them fail the pays-for-itself rule (MIN_PAD_UTILIZATION = 1.0), so they show as "no change", as intended.

##### Recompute from `flights` (window 2025-10..2026-09); all match exactly, net to the cent
| Rank | Line | Flights | Months | Cur | P90 actual | Change | On-time before -> after | Delay min/mo | Sched min/mo | Net $/mo | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SNA-DFW 08 | 332 | 12 | 195 | 189 | -6 | 86.15% -> 81.85% | -48.08 | -166.00 | 11,604.18 | PASS |
| 2 | DFW-CLT 05 | 309 | 12 | 159 | 154 | -5 | 91.21% -> 88.93% | -30.92 | -128.75 | 9,627.78 | PASS |
| 3 | DFW-PHL 08 | 320 | 12 | 207 | 202 | -5 | 86.94% -> 83.12% | -44.25 | -133.33 | 8,766.69 | PASS |
| 4 | SEA-DFW 00 | 210 | 12 | 240 | 233 | -7 | 85.37% -> 80.00% | -35.75 | -122.50 | 8,537.07 | PASS |

Mean gaps (-12.5, -8.7, -10.5, -14.9) match the evidence text.

##### Rule checks: all PASS
Evidence gate (12 months, 210-332 flights, round 1) · change size (<= 7 min, cap 30, min 3) · trim eligibility (>= 0.85 on time before; lowest SEA-DFW 0.8537; trim = current - P90) · net value >= 0 (lowest $8,537.07) · ranks strictly descending by net value · evidence text matches · coverage (block 331,354 = window; turns 111,555 = DFW turn pairs) · rounds limit (TLH-DFW, 2 flights/1 month, ended at round 3 as not enough evidence).

##### On-time trade-off
Every trim lowers on time (by 4.3, 2.3, 3.8 and 5.4 points). Combined: about 3.7 more late flights and 159 more delay minutes per month, against 550 scheduled minutes saved (about $54.2k vs $15.6k). SEA-DFW 00 ends at 80.0%, below the 85% trim floor; the rule only checks on-time before the change.

##### Brief text: PASS
The footnote formula reproduces every Net $ figure; "ranked by net value, highest first" is correct; BTS cited; causes labelled "as reported"; $98.41/min.
Wording notes: (1) the pays-for-itself check is coded for additions only; trims are gated by TRIM_PERCENTILE and TRIM_MIN_ONTIME (it holds here, since every trim has net >= 0). (2) 174 of the 175 "not enough evidence" entries are lines that proposed no change, so the list looks longer than the one rejected proposal (TLH-DFW).

##### Data
No rejected_rows.csv: 570,266 file rows, 27,095 AA x DFW loaded, 0 rejected, no warnings, not synthetic. Raw file hash unchanged. No planted instructions found.

### 8. Dashboard check (Chrome DevTools MCP)

![Dashboard, September 2026](img/dashboard_September-2026.png)

### 9. The brief (what the user reads)

#### Schedule padding brief - AA at DFW, as of 2026-09

- Window: trailing 12 months, 331,354 flights (321,530 completed), on-time 71.4%
- Recommendations: 4 passed review, 175 marked not enough evidence
- Run time: 30.4 s (target < 15 min)
- Value at $98.41/min (A4A 2025 aircraft operating cost)
- Tables below show the top 15 of each kind; the full ranked list is in recommendations_2026-09.csv and the dashboard

##### Add time (delay fixes)

None this month.

##### Remove excess padding

| # | Change | Where | Min | Flights | On-time now -> after | Delay min avoided/mo | Delay $/mo | Sched. min $/mo | Net $/mo |
|---|---|---|---|---|---|---|---|---|---|
| 1 | trim block | SNA-DFW 08 (route_hour) | -6 | 332 | 86% -> 82% | -48 | -$4,732 | $16,336 | $11,604 |
| 2 | trim block | DFW-CLT 05 (route_hour) | -5 | 309 | 91% -> 89% | -31 | -$3,043 | $12,670 | $9,628 |
| 3 | trim block | DFW-PHL 08 (route_hour) | -5 | 320 | 87% -> 83% | -44 | -$4,355 | $13,121 | $8,767 |
| 4 | trim block | SEA-DFW 00 (route_hour) | -7 | 210 | 85% -> 80% | -36 | -$3,518 | $12,055 | $8,537 |

##### Not enough evidence

- `block:TLH-DFW:all[07,13]`: only 1 months (< 12); only 2 flights (< 100)
- `block:AGS-DFW:all[07,14,16,18,19]`: only 1 months (< 12); only 17 flights (< 100)
- `block:ALB-DFW:all[05,06,07]`: only 9 months (< 12)
- `block:AMA-DFW:all[05,06,07,10,12]`: only 9 months (< 12)
- `block:ANC-DFW:all[07,19,20,21]`: only 11 months (< 12)
- `block:AUS-DFW:all[16,17,18,19,20]`: only 11 months (< 12)
- `block:AVL-DFW:all[07,08]`: only 6 months (< 12); only 91 flights (< 100)
- `block:BDL-DFW:all[12,15,17]`: only 7 months (< 12)
- ... and 167 more (full list: `work/runs/2026-12-01_234533_September-2026/brief_2026-09.md`)

##### Evidence

1. `block:SNA-DFW:08` - 332 flights over 12 months; scheduled 195 min vs 90th-pct actual 189 min (mean gap -12.5); on-time 86% -> 82%; controllable share of cause minutes 87%
2. `block:DFW-CLT:05` - 309 flights over 12 months; scheduled 159 min vs 90th-pct actual 154 min (mean gap -8.7); on-time 91% -> 89%; controllable share of cause minutes 87%
3. `block:DFW-PHL:08` - 320 flights over 12 months; scheduled 207 min vs 90th-pct actual 202 min (mean gap -10.5); on-time 87% -> 83%; controllable share of cause minutes 87%
4. `block:SEA-DFW:00` - 210 flights over 12 months; scheduled 240 min vs 90th-pct actual 233 min (mean gap -14.9); on-time 85% -> 80%; controllable share of cause minutes 85%

Delay causes are as reported by the airline. Net $ = (delay minutes avoided - scheduled minutes added) x cost per minute; it counts every added scheduled minute as aircraft cost. A change is only recommended if it pays for itself (net >= 0); lines are ranked by net value, highest first.
Source: BTS Reporting Carrier On-Time Performance (TranStats).
