# Reviewer subagent report - brief 2026-09 (data/fpp.db, window 2025-10 to 2026-09)

Overall verdict: **PASS**. All review rules met; top 5 lines recompute exactly from the flights table. Status left `pending` (reviewer does not approve).

## fpp verify --as-of 2026-09
| check | result | items |
|---|---|---|
| rules | PASS | 223 |
| coverage | PASS | 331,354 |
| recompute | PASS | 964 |
| arithmetic | PASS | 981 |
| ranks | PASS | 223 |
| load | PASS | 37 |

## Own checks
- **Inputs - PASS.** CSV and DB `recommendations` table both 981 rows (964 block, 17 turn); CSV byte-identical to run-folder copy. 223 recommended / 583 no change / 175 not enough evidence. 12 months, 331,354 flights, none synthetic, no load warnings.
- **Rules on 223 recommended lines - PASS (0 violations).** All >= 12 months and >= 100 flights; changes finite, >= 3 min, within caps (30 block / 15 turn); proposed = current + change; review_round <= 3; evidence text matches; ranks 1-223 with no gaps; 219 additions ranked by delay minutes avoided, then 4 trims. No instruction-like text in the data.
- **Top 5 recomputed from `flights` - PASS (all match):**
  1. turn:DFW:20 - 6,711 turns, median 64, +15 (capped); 28% turns < 60 min, 64% propagation
  2. turn:DFW:22 - 4,142 turns, median 68, +15 (capped); 21% / 62%
  3. block LGA-DFW midday [09-11] - 653 flights, 225 -> 247 (+22), on-time 74.64%, 327.0 min avoided/mo, -$85,633.10
  4. block LGA-DFW afternoon [14,15] - 414 flights, 232 -> 253 (+21), 299.33 min/mo, -$41,840.65
  5. block LGA-DFW 17 - 525 flights, 236 -> 253 (+17), 299.25 min/mo, -$43,743.24 vs -$43,743.25 (rounding)
- **Coverage - PASS.** Block lines sum to 331,354 (= window flights); turn lines sum to 111,555 (= independent DFW turn-pair count).
- **Rejected rows - PASS.** No rejected_rows.csv; consistent with 570,266 file rows, 80,751 AA, 27,095 AA x DFW loaded, 0 rejected. flights table has exactly 27,095 rows for 2026-09.

## Notes for the approver (not rule failures)
- 219 of 223 recommended lines have negative net $/month at $98.41/min; top two turn buffers about -$613k and -$382k/month. Reliability, not cost, is the case for these lines.
- Block "scheduled minutes added" counts cancelled flights too, which slightly overstates cost.
