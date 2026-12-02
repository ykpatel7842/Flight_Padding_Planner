# Reviewer subagent report: brief 2026-09 (first rebuild under the "pays for itself" rule)

**Superseded** by `work/runs/2026-12-01_234533_September-2026` (same figures, byte-identical CSV, corrected footnote).

Verdict: numbers **PASS**; brief text **FAIL** (wording only).

- verify: 6/6 PASS (rules 4, coverage 331,354, recompute 964, arithmetic 981, ranks 4, load 37).
- 4 recommended lines, all trims, total **+$38,535.72 / month**. No addition passes the pays-for-itself rule.
- All 4 recomputed from the flights table and matched exactly:
  SNA-DFW 08 (-6 min, 86.2% -> 81.9% on time, +$11,604.18), DFW-CLT 05 (-5, 91.2% -> 88.9%, +$9,627.78),
  DFW-PHL 08 (-5, 86.9% -> 83.1%, +$8,766.69), SEA-DFW 00 (-7, 85.4% -> 80.0%, +$8,537.07).
- Net value >= 0 and ranks in descending net value: PASS. Coverage: block 331,354 = window; turns 111,555: PASS.
- No rejected rows (0 of 27,095); raw file hash unchanged; no planted instructions.
- **FAIL: the brief's footnote still said fixes "are ranked by delay minutes avoided instead".** Cause: `pipeline.py`'s footnote text was updated at 23:34:59, after this brief was written at 23:31:56. Fix: regenerate the brief. Done in the September-2026 run.
