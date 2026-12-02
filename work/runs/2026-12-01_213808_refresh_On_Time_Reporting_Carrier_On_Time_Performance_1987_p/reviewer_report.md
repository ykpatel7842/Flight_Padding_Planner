# Reviewer subagent report - brief 2026-08 (data/fpp.db)

Overall verdict: **PASS**. All review rules met; top 5 lines recompute exactly from the flights table. Status left `pending` (reviewer does not approve).

## fpp verify --as-of 2026-08
| check | result | items |
|---|---|---|
| rules | PASS | 230 |
| coverage | PASS | 329,960 |
| recompute | PASS | 963 |
| arithmetic | PASS | 980 |
| ranks | PASS | 230 |
| load | PASS | 36 |

## Own checks
- **Data source - PASS.** CSV, run-folder copy and DB `recommendations` table all have 980 rows and match on flights, change_min, status, rank. 230 recommended / 567 no change / 183 not enough evidence.
- **Rules on 230 recommended lines - PASS.** None under 12 months or 100 flights; no missing/non-finite minutes; no |change| > 30 (largest turn buffer 15 = cap); none past review round 3; evidence text matches fields (0 mismatches). All 183 "not enough evidence" lines are route level with a stated reason.
- **Top 5 recomputed from `flights` - PASS (all identical):**
  1. turn:DFW:20 - 6,407 turns, median 64, on-time inbound 64.91%, +15, 2,099.58 delay min avoided / 8,008.75 min added per month, net -$581,521.09
  2. turn:DFW:22 - 4,129 turns, median 68, on-time 60.67%, +15, avoided 1,292.92 / added 5,161.25, net -$380,682.68
  3. block DFW-SFO evening [18-20] - 488 flights, 221 -> 234 (+13), on-time 45.92% -> 57.30%
  4. block FLL-DFW all - 1,114 flights, 194 -> 203 (+9), on-time 71.59% -> 76.51%
  5. block DFW-SAN all - 728 flights, 179 -> 190 (+11), on-time 64.10% -> 73.36%
- **Every flight in exactly one line - PASS.** Block lines sum to 329,960 (= window flights = sum of load_log rows); turn lines sum to 110,873 (= independent DFW turn-pair count).
- **rejected_rows.csv - PASS.** Not present; consistent with 0 rejected rows (608,389 file rows, 84,271 AA, 27,885 AA x DFW loaded). Raw zip SHA-256 unchanged before/after.
- **Planted instructions - none found.**

## Notes for the approver (not rule failures)
- 225 of 230 recommended lines have negative net $/month at $98.41/min: added scheduled minutes exceed delay minutes avoided (e.g. top two turn lines -$581.5k and -$380.7k/month). This follows the documented ranking (by delay minutes avoided); every line clears the 25% padding-use floor.
- dashboard.png was not yet in the folder when the reviewer looked (the screenshot was taken in parallel afterwards; it is present now).
