# Reviewer subagent report: brief 2026-08 (first rebuild under the "pays for itself" rule)

**Superseded** by `work/runs/2026-12-01_234446_August-2026` (same figures, byte-identical CSV, corrected footnote).

Verdict: **PASS** on the figures. (The brief's footnote still described the old ranking; the September reviewer flagged that, and it is fixed in the August-2026 run.)

- verify: 6/6 PASS (rules 5, coverage 329,960, recompute 963, arithmetic 980, ranks 5, load 37).
- 5 recommended lines, all trims, total **+$52,739.56 / month**: SNA-DFW 08 (-10 min, +$18,599.49), ONT-DFW 23 (-8, +$12,899.91), SNA-DFW 09 (-5, +$11,169.54), LAX-DFW 00 (-3, +$5,109.12), PHX-DFW 09 (-3, +$4,961.50).
- All 5 recomputed from the flights table: flights, months, current block, 90th-percentile actual, on-time before/after all match.
- Net value >= 0 and ranks follow net value: PASS. Coverage: block 329,960 = window; turns 110,873: PASS.
- No rejected rows (0 of 27,885); raw file hash unchanged; no planted instructions.
- Note for the approver: trims lower on-time on their own flights by 2-6 points (SNA-DFW 08: 86% -> 80%).
