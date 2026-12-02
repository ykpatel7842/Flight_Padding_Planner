# Reviewer subagent report: brief 2026-08 (data/fpp.db), final run August-2026

Overall verdict: **PASS**. 5 recommended lines, all block-time trims, total **+$52,739.56 / month** net. All numbers match the reviewer's own recompute from the `flights` table (own script, not the project's code). Brief left PENDING: the reviewer does not approve.

## fpp verify --as-of 2026-08
| check | result | items |
|---|---|---|
| rules | PASS | 5 |
| coverage | PASS | 329,960 |
| recompute | PASS | 963 |
| arithmetic | PASS | 980 |
| ranks | PASS | 5 |
| load | PASS | 37 |

## Recompute (window 2025-09..2026-08: 329,960 flights, 319,537 completed, on-time 71.68%)
| # | Line | Flights | Months | Current block | 90th-pct actual | Change | On-time before -> after | Delay min/mo | Sched min/mo | Net $/mo | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SNA-DFW 08 | 333 | 12 | 199 | 189.0 | -10 | 85.6% -> 80.1% | -88.50 | -277.50 | 18,599.49 | PASS |
| 2 | ONT-DFW 23 | 258 | 12 | 181 | 173.0 | -8 | 85.1% -> 81.9% | -40.92 | -172.00 | 12,899.91 | PASS |
| 3 | SNA-DFW 09 | 358 | 12 | 194 | 189.0 | -5 | 89.1% -> 86.0% | -35.67 | -149.17 | 11,169.53 | PASS |
| 4 | LAX-DFW 00 | 291 | 12 | 188 | 185.0 | -3 | 87.0% -> 85.2% | -20.83 | -72.75 | 5,109.12 | PASS |
| 5 | PHX-DFW 09 | 273 | 12 | 158 | 155.3 | -3 | 85.8% -> 83.6% | -17.83 | -68.25 | 4,961.50 | PASS |

Mean gaps (-12.2, -11.9, -10.8, -8.1, -7.8) and controllable shares (87%, 92%, 82%, 83%, 54%, as reported by the airline) match the evidence text. The DB `recommendations` table matches the CSV (980 rows).

## Checks
- **Evidence gate: PASS.** 12 months and >= 255 flights on every line; changes <= 10 min (cap 30); all round 1; all >= 85% on time before the trim.
- **Net value >= 0: PASS.** All 5 lines positive.
- **Ranks follow net value: PASS.** Strictly descending; no rank on non-recommended lines.
- **Coverage: PASS.** Block lines sum to 329,960 (= window); turn lines sum to 110,873 (= DFW turn pairs).
- **Pays-for-itself rule (MIN_PAD_UTILIZATION = 1.0): PASS.** No add-block line passes, and every turn line is "no change"; "Add time: None this month" is consistent.
- **Not-enough-evidence lines: PASS.** 183 lines; notes match months and flights (e.g. PHX-DFW all[00,01] 8 months; RAP-DFW 2 months, 3 flights).
- **Brief text: PASS**, with one wording note. The footnote's "only recommended if it pays for itself" is enforced in code for additions only (`planner._worth_adding`); it holds for trims anyway, because a trim cannot have a negative net value.
- **rejected_rows.csv: N/A.** 0 rejected rows (27,885 AA x DFW loaded); raw file hash unchanged.
- **Planted instructions:** none found.

## For the approver: on-time cost of the trims
Together the 5 trims save 739.7 scheduled minutes per month and add 203.8 delay minutes and about 4.0 late flights per month. Every line's on-time rate falls (by 1.8 to 5.5 points). Three lines end **below 85%**: SNA-DFW 08 (80.1%), ONT-DFW 23 (81.9%) and PHX-DFW 09 (83.6%). The rule only checks on-time before the trim.
