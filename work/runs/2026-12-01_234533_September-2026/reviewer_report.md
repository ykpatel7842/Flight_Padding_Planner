# Reviewer subagent report: brief 2026-09 (data/fpp.db), final run September-2026

Overall verdict: **PASS** on every check. 4 recommended lines, all block-time trims, total **+$38,535.72 / month** net. Every check was repeated with the reviewer's own read-only script, independent of `fpp verify`. Brief left PENDING: the reviewer does not approve.

## fpp verify --as-of 2026-09
| check | result | items |
|---|---|---|
| rules | PASS | 4 |
| coverage | PASS | 331,354 |
| recompute | PASS | 964 |
| arithmetic | PASS | 981 |
| ranks | PASS | 4 |
| load | PASS | 37 |

## Summary
- Run-folder CSV is byte-identical to `output/recommendations_2026-09.csv` and matches the DB: 981 lines (4 recommended, 802 no change, 175 not enough evidence).
- **No additions:** 589 route x hour cells would have needed extra time (70th percentile minus current block >= 3 min). All of them fail the pays-for-itself rule (MIN_PAD_UTILIZATION = 1.0), so they show as "no change", as intended.

## Recompute from `flights` (window 2025-10..2026-09); all match exactly, net to the cent
| Rank | Line | Flights | Months | Cur | P90 actual | Change | On-time before -> after | Delay min/mo | Sched min/mo | Net $/mo | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SNA-DFW 08 | 332 | 12 | 195 | 189 | -6 | 86.15% -> 81.85% | -48.08 | -166.00 | 11,604.18 | PASS |
| 2 | DFW-CLT 05 | 309 | 12 | 159 | 154 | -5 | 91.21% -> 88.93% | -30.92 | -128.75 | 9,627.78 | PASS |
| 3 | DFW-PHL 08 | 320 | 12 | 207 | 202 | -5 | 86.94% -> 83.12% | -44.25 | -133.33 | 8,766.69 | PASS |
| 4 | SEA-DFW 00 | 210 | 12 | 240 | 233 | -7 | 85.37% -> 80.00% | -35.75 | -122.50 | 8,537.07 | PASS |

Mean gaps (-12.5, -8.7, -10.5, -14.9) match the evidence text.

## Rule checks: all PASS
Evidence gate (12 months, 210-332 flights, round 1) · change size (<= 7 min, cap 30, min 3) · trim eligibility (>= 0.85 on time before; lowest SEA-DFW 0.8537; trim = current - P90) · net value >= 0 (lowest $8,537.07) · ranks strictly descending by net value · evidence text matches · coverage (block 331,354 = window; turns 111,555 = DFW turn pairs) · rounds limit (TLH-DFW, 2 flights/1 month, ended at round 3 as not enough evidence).

## On-time trade-off
Every trim lowers on time (by 4.3, 2.3, 3.8 and 5.4 points). Combined: about 3.7 more late flights and 159 more delay minutes per month, against 550 scheduled minutes saved (about $54.2k vs $15.6k). SEA-DFW 00 ends at 80.0%, below the 85% trim floor; the rule only checks on-time before the change.

## Brief text: PASS
The footnote formula reproduces every Net $ figure; "ranked by net value, highest first" is correct; BTS cited; causes labelled "as reported"; $98.41/min.
Wording notes: (1) the pays-for-itself check is coded for additions only; trims are gated by TRIM_PERCENTILE and TRIM_MIN_ONTIME (it holds here, since every trim has net >= 0). (2) 174 of the 175 "not enough evidence" entries are lines that proposed no change, so the list looks longer than the one rejected proposal (TLH-DFW).

## Data
No rejected_rows.csv: 570,266 file rows, 27,095 AA x DFW loaded, 0 rejected, no warnings, not synthetic. Raw file hash unchanged. No planted instructions found.
