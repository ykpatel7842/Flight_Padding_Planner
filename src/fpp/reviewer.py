"""Reviewer agent: evidence gate and Planner <-> Reviewer loop.

Rules (config.py): a line needs >= REVIEW_MIN_MONTHS months of data and
>= REVIEW_MIN_FLIGHTS flights, plus sane numbers. Lines that fail are kicked
back to the Planner, which regroups their flights one level coarser
(route x hour -> route x daypart -> route). After REVIEW_MAX_ROUNDS rounds,
anything still failing is marked "not enough evidence".
"""

from __future__ import annotations

import math

import pandas as pd

from . import config
from .analyst import LEVELS
from .planner import block_candidates, pool_for, rank, turn_candidates


def check(row: pd.Series) -> list[str]:
    """Return the list of problems with one candidate line (empty = pass)."""
    problems = []
    if row["months_covered"] < config.REVIEW_MIN_MONTHS:
        problems.append(f"only {row['months_covered']} months (< {config.REVIEW_MIN_MONTHS})")
    if row["flights"] < config.REVIEW_MIN_FLIGHTS:
        problems.append(f"only {row['flights']} flights (< {config.REVIEW_MIN_FLIGHTS})")
    for col in ("change_min", "current_min"):
        v = row[col]
        if v is None or (isinstance(v, float) and not math.isfinite(v)):
            problems.append(f"{col} missing")
    if abs(row["change_min"] or 0) > config.MAX_ADD_MIN:
        problems.append(f"change {row['change_min']} exceeds cap {config.MAX_ADD_MIN}")
    return problems


def review(cands: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split candidates into (passed, failed), with review_notes filled in."""
    if cands.empty:
        return cands, cands
    notes = cands.apply(check, axis=1)
    cands = cands.assign(review_notes=notes.map("; ".join))
    passed = notes.map(len) == 0
    return cands[passed], cands[~passed]


def plan_and_review(df: pd.DataFrame, kind: str,
                    max_rounds: int = config.REVIEW_MAX_ROUNDS) -> pd.DataFrame:
    """Run the Planner/Reviewer loop for 'block' (flights) or 'turn' (turn pairs)."""
    build = block_candidates if kind == "block" else turn_candidates
    pool, results, failed, level = df, [], pd.DataFrame(), LEVELS[0]
    for rnd in range(1, max_rounds + 1):
        level = LEVELS[min(rnd - 1, len(LEVELS) - 1)]
        cands = build(pool, level)
        if cands.empty:
            failed = cands
            break
        passed, failed = review(cands)
        passed = passed.assign(
            review_round=rnd,
            status=passed["action"].map(lambda a: "no change" if a == "no change"
                                        else "recommended"))
        results.append(passed)
        if failed.empty or rnd == max_rounds or level == LEVELS[-1]:
            break
        pool = pool_for(pool, failed, level, kind)
    if not failed.empty:
        results.append(failed.assign(review_round=rnd, status="not enough evidence"))
    out = pd.concat(results, ignore_index=True) if results else pd.DataFrame()
    return out
