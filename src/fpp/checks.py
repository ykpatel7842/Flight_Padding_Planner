"""Independent checks of a brief's figures (`python -m fpp verify`).

These deliberately do NOT reuse the Analyst/Planner code paths: flights are
re-read straight from SQLite and the figures recomputed with plain pandas, so a
bug in analyst.prepare() or planner.py would show up here as a mismatch.

Checks:
  rules        every 'recommended' line meets the Reviewer's evidence rules
  coverage     each block flight in the window appears in exactly one block line
  recompute    flights, months, on-time rate and current block for every block
               line, recomputed from the flights table
  arithmetic   proposed = current + change; value = (delay - sched) x $/min
  ranks        recommended lines are ranked 1..n with no gaps, in descending net
               value, and none has a negative net value
  load         load_log rows_loaded matches the flights table for every month
"""

from __future__ import annotations

import math

import pandas as pd

from . import config, db
from .periods import window

TOL_RATE = 0.005      # on-time rates agree to half a percentage point
TOL_MIN = 0.51        # minutes agree to rounding


def _result(name: str, failures: list[str], checked: int) -> dict:
    return {"check": name, "status": "FAIL" if failures else "PASS",
            "checked": checked, "failures": failures[:20],
            "n_failures": len(failures)}


def _flights(as_of: str, db_path) -> pd.DataFrame:
    start, end = window(as_of, config.WINDOW_MONTHS)
    f = db.read_sql(
        "SELECT period, origin, dest, crs_dep_time, crs_elapsed, actual_elapsed, "
        "arr_delay, cancelled, diverted FROM flights WHERE period BETWEEN ? AND ?",
        db_path, (start, end))
    f["hour"] = (f["crs_dep_time"] // 100).clip(0, 23).astype(int).map("{:02d}".format)
    f["done"] = ((f["cancelled"] == 0) & (f["diverted"] == 0)
                 & f["actual_elapsed"].notna() & f["arr_delay"].notna())
    return f


def verify(as_of: str | None = None, db_path=None) -> dict:
    recs_all = db.read_sql("SELECT * FROM recommendations"
                           + (" WHERE as_of = ?" if as_of else ""), db_path,
                           (as_of,) if as_of else ())
    if recs_all.empty:
        raise ValueError(f"no recommendations stored{' for ' + as_of if as_of else ''}")
    as_of = as_of or recs_all["as_of"].max()
    recs = recs_all[recs_all["as_of"] == as_of]
    out = []

    # rules
    fails = []
    ok = recs[recs["status"] == "recommended"]
    for _, r in ok.iterrows():
        why = []
        if r["months_covered"] < config.REVIEW_MIN_MONTHS:
            why.append(f"{r['months_covered']} months")
        if r["flights"] < config.REVIEW_MIN_FLIGHTS:
            why.append(f"{r['flights']} flights")
        if not math.isfinite(r["change_min"]) or abs(r["change_min"]) > config.MAX_ADD_MIN:
            why.append(f"change {r['change_min']}")
        if why:
            fails.append(f"{r['rec_id']}: " + ", ".join(why))
    out.append(_result("rules", fails, len(ok)))

    # coverage + recompute (block lines)
    f = _flights(as_of, db_path)
    block = recs[recs["kind"] == "block"]
    covered = pd.Series(0, index=f.index)
    fails_cov, fails_re = [], []
    by_route = {k: g for k, g in f.groupby(["origin", "dest"])}
    for _, r in block.iterrows():
        g = by_route.get((r["origin"], r["dest"]))
        hrs = str(r["hours"]).split(",") if isinstance(r["hours"], str) and r["hours"] else []
        g = g[g["hour"].isin(hrs)] if g is not None else pd.DataFrame(columns=f.columns)
        covered.loc[g.index] += 1
        done = g[g["done"]]
        latest = g.loc[g["period"] == g["period"].max(), "crs_elapsed"]
        got = {"flights": len(g), "months_covered": g["period"].nunique(),
               "ontime_rate": (1 - (done["arr_delay"] >= config.ON_TIME_THRESHOLD_MIN).mean()
                               if len(done) else float("nan")),
               "current_min": float(latest.median()) if len(latest) else float("nan")}
        diffs = []
        if got["flights"] != r["flights"]:
            diffs.append(f"flights {r['flights']} vs {got['flights']}")
        if got["months_covered"] != r["months_covered"]:
            diffs.append(f"months {r['months_covered']} vs {got['months_covered']}")
        a, b = r["ontime_rate"], got["ontime_rate"]
        if pd.isna(a) != pd.isna(b) or (pd.notna(a) and abs(a - b) > TOL_RATE):
            diffs.append(f"on-time {a:.3f} vs {b:.3f}")
        if pd.notna(r["current_min"]) and abs(r["current_min"] - got["current_min"]) > TOL_MIN:
            diffs.append(f"current block {r['current_min']} vs {got['current_min']}")
        if diffs:
            fails_re.append(f"{r['rec_id']}: " + "; ".join(diffs))
    n_miss, n_dup = int((covered == 0).sum()), int((covered > 1).sum())
    if n_miss:
        fails_cov.append(f"{n_miss} flights in no block line")
    if n_dup:
        fails_cov.append(f"{n_dup} flights in more than one block line")
    out.append(_result("coverage", fails_cov, len(f)))
    out.append(_result("recompute", fails_re, len(block)))

    # arithmetic
    fails = []
    cost = config.COST_PER_MINUTE
    for _, r in recs.iterrows():
        if pd.notna(r["proposed_min"]) and abs(
                r["proposed_min"] - (r["current_min"] + r["change_min"])) > TOL_MIN:
            fails.append(f"{r['rec_id']}: proposed != current + change")
        exp = (r["delay_min_avoided_per_month"] - r["sched_min_added_per_month"]) * cost
        if pd.notna(r["value_per_month_usd"]) and abs(r["value_per_month_usd"] - exp) > 1:
            fails.append(f"{r['rec_id']}: value {r['value_per_month_usd']:.0f} vs {exp:.0f}")
    out.append(_result("arithmetic", fails, len(recs)))

    # ranks
    ranks = sorted(ok["rank"].dropna().astype(int))
    fails = [] if ranks == list(range(1, len(ranks) + 1)) else [f"ranks {ranks[:10]}..."]
    # ranked by net value, highest first, and no recommended line loses money
    by_rank = ok.dropna(subset=["rank"]).sort_values("rank")
    vals = by_rank["value_per_month_usd"].to_numpy(dtype=float)
    if len(vals) > 1 and (vals[1:] > vals[:-1] + 1).any():
        fails.append("ranks are not in descending net value")
    neg = by_rank[by_rank["value_per_month_usd"] < -1]
    fails += [f"{r}: recommended with negative net value" for r in neg["rec_id"].head(10)]
    out.append(_result("ranks", fails, len(ranks)))

    # load_log vs flights table
    ll = db.read_sql("SELECT period, rows_loaded FROM load_log", db_path)
    n = db.read_sql("SELECT period, COUNT(*) n FROM flights GROUP BY period", db_path)
    m = ll.merge(n, on="period", how="outer").fillna(0)
    fails = [f"{r.period}: load_log {int(r.rows_loaded)} vs flights {int(r.n)}"
             for r in m.itertuples() if int(r.rows_loaded) != int(r.n)]
    out.append(_result("load", fails, len(m)))

    return {"as_of": as_of, "status": "FAIL" if any(c["status"] == "FAIL" for c in out)
            else "PASS", "checks": out}
