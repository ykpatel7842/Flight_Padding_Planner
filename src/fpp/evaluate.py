"""Success measures from the proposal: replay accuracy and simulated value.

Both are out-of-sample: recommendations come only from data up to month M and
are scored on later months.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, db
from .analyst import cell_stats, prepare
from .periods import add_months, window
from .planner import rank
from .reviewer import plan_and_review


def _block_recs(as_of: str, db_path=None, value_gate: bool = True) -> pd.DataFrame:
    """Recommended block lines as of a month. value_gate=False switches off the
    'pays for itself' rule (MIN_PAD_UTILIZATION) so replay can score detection:
    which cells the Planner finds running late, whether or not fixing them pays."""
    flights = prepare(db.load_flights(*window(as_of, config.WINDOW_MONTHS), db_path))
    saved = config.MIN_PAD_UTILIZATION
    if not value_gate:
        config.MIN_PAD_UTILIZATION = 0.0
    try:
        recs = rank(plan_and_review(flights, "block"))
    finally:
        config.MIN_PAD_UTILIZATION = saved
    recs = recs[recs["status"] == "recommended"]
    if not value_gate:   # detection: worst cells first
        recs = recs.sort_values("delay_min_avoided_per_month", ascending=False)
    return recs


def _cell_mask(flights: pd.DataFrame, cells: pd.DataFrame) -> pd.Series:
    """Flights covered by any of the given lines: same route and a departure hour
    the line covers. Uses `hours` when present (coarse lines built from
    kicked-back flights cover only some hours), else the bucket."""
    hour = flights["dep_hour"].map(lambda h: f"{int(h):02d}")
    keys = set()
    for _, c in cells.iterrows():
        hrs = c.get("hours")
        if isinstance(hrs, str) and hrs:
            keys |= {(c["origin"], c["dest"], h) for h in hrs.split(",")}
        else:   # baseline cells (route_hour, no hours column)
            keys.add((c["origin"], c["dest"], c["bucket"]))
    return pd.Series([k in keys for k in zip(flights["origin"], flights["dest"], hour)],
                     index=flights.index)


def _check_contiguous(periods: list[str]) -> None:
    from .periods import period_range
    missing = sorted(set(period_range(periods[0], periods[-1])) - set(periods))
    if missing:
        raise ValueError(f"loaded months have gaps: {missing}. Fetch and load them first.")


def _hit_rate(cells: pd.DataFrame, future: pd.DataFrame) -> float:
    """Share of flagged cells whose late rate in `future` beats the hub average."""
    done = future[future["completed"]]
    if done.empty or cells.empty:
        return np.nan
    overall = done["late"].mean()
    hits = []
    for _, c in cells.iterrows():
        f = done[_cell_mask(done, c.to_frame().T)]
        if len(f):
            hits.append(f["late"].mean() > overall)
    return float(np.mean(hits)) if hits else np.nan


def replay(db_path=None, k: int = 10, horizon: int = 3, min_baseline_flights: int = 20,
           delays_only: bool = True) -> pd.DataFrame:
    """For each month M with a full window and `horizon` future months, compare
    our top-k 'add block' cells with a baseline of last month's worst k cells.
    This scores detection (do flagged cells keep running late?), so the
    'pays for itself' value gate is off here; simulated_value() scores money."""
    periods = db.loaded_periods(db_path)
    if len(periods) < config.WINDOW_MONTHS + horizon:
        raise ValueError(f"replay needs at least {config.WINDOW_MONTHS + horizon} months "
                         f"loaded; found {len(periods)}")
    _check_contiguous(periods)
    rows = []
    for m in periods[config.WINDOW_MONTHS - 1: len(periods) - horizon]:
        recs = _block_recs(m, db_path, value_gate=False)
        if delays_only:
            recs = recs[recs["action"] == "add block"]
        ours = recs.head(k)
        future = prepare(db.load_flights(add_months(m, 1), add_months(m, horizon), db_path))

        last = prepare(db.load_flights(m, m, db_path))
        base = cell_stats(last, "route_hour")
        base = base[base["completed"] >= min_baseline_flights]
        base = base.sort_values("ontime_rate").head(k)

        rows.append({"as_of": m, "flagged": len(ours),
                     "model_hit_rate": _hit_rate(ours, future),
                     "baseline_hit_rate": _hit_rate(base, future)})
    return pd.DataFrame(rows)


def simulated_value(db_path=None, test_months: int = 6) -> dict:
    """Apply recommendations made at (last - test_months) to the following months."""
    periods = db.loaded_periods(db_path)
    if not periods:
        raise ValueError("no data loaded")
    _check_contiguous(periods)
    last = periods[-1]
    train_as_of = add_months(last, -test_months)
    if len(periods) < config.WINDOW_MONTHS + test_months:
        raise ValueError(f"simulated value needs {config.WINDOW_MONTHS + test_months} "
                         f"months loaded; found {len(periods)}")
    recs = _block_recs(train_as_of, db_path)
    test = prepare(db.load_flights(add_months(train_as_of, 1), last, db_path))
    done = test[test["completed"]].copy()
    done["change"] = 0.0
    for _, r in recs.iterrows():
        m = _cell_mask(done, r.to_frame().T) & (done["change"] == 0)
        done.loc[m, "change"] = r["change_min"]
    thr, cost = config.ON_TIME_THRESHOLD_MIN, config.COST_PER_MINUTE

    def effect(sub: pd.DataFrame) -> dict:
        d = sub["arr_delay"].to_numpy(float)
        new = d - sub["change"].to_numpy(float)
        delay_change = np.clip(new, 0, None).sum() - np.clip(d, 0, None).sum()
        return {"flights": len(sub), "late_before": int((d >= thr).sum()),
                "late_after": int((new >= thr).sum()),
                "delay_min_change": round(float(delay_change)),
                "sched_min_change": round(float(sub["change"].sum()))}

    adds = effect(done[done["change"] > 0])
    trims = effect(done[done["change"] < 0])
    total = effect(done)
    return {
        "recs_from": train_as_of,
        "test_months": f"{add_months(train_as_of, 1)}..{last}",
        "recommendations_applied": len(recs),
        "flights_tested": len(done),
        "all_flights": total,
        "adds": {**adds,
                 "delay_value_usd": round(-adds["delay_min_change"] * cost),
                 "sched_cost_usd": round(adds["sched_min_change"] * cost)},
        "trims": {**trims,
                  "sched_value_usd": round(-trims["sched_min_change"] * cost),
                  "delay_cost_usd": round(trims["delay_min_change"] * cost)},
        "net_value_usd": round(-(total["delay_min_change"] + total["sched_min_change"]) * cost),
        "note": "net counts every scheduled minute as aircraft cost; adds look "
                "worse under this view than they are if padded time is absorbed",
    }
