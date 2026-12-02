"""Planner agent: turn Analyst cells into ranked schedule and turnaround changes.

Block time (per route x time bucket):
  proposed block = TARGET_PERCENTILE of actual block time (completed flights)
  add  if proposed - current scheduled block >= MIN_ADJUSTMENT_MIN
  trim if current - TRIM_PERCENTILE actual >= MIN_ADJUSTMENT_MIN and the cell
       is already on time >= TRIM_MIN_ONTIME
Impact is simulated on the same window: adding X minutes to the scheduled
arrival lowers each flight's arrival delay by X (trims raise it by X).

Turnarounds (hub, by outbound departure hour):
  buffer = TURN_BUFFER_PERCENTILE of late-aircraft minutes on turns where the
  late inbound made the outbound late, when that happens often enough.

Value (per month, every kind): (delay minutes avoided - scheduled minutes
added) x COST_PER_MINUTE, with the two parts also stored separately
(delay_value_usd, sched_cost_usd). For trims both parts are negative.
An addition is only proposed if it pays for itself: delay avoided >=
MIN_PAD_UTILIZATION x scheduled minutes added (1.0 since 1 Dec 2026).
Ranking: see rank(). The controllable share (carrier + late-aircraft share of
cause minutes) is reported as evidence, not used to rank.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import config
from .analyst import LEVELS, bucket_for, cell_stats, turn_stats


def simulate_block_change(flights: pd.DataFrame, change: float) -> dict:
    """Apply a signed change (minutes) to scheduled arrival for completed flights."""
    done = flights[flights["completed"]]
    months = max(flights["period"].nunique(), 1)
    d = done["arr_delay"].to_numpy(dtype=float)
    new = d - change
    thr = config.ON_TIME_THRESHOLD_MIN
    late_before, late_after = (d >= thr).sum(), (new >= thr).sum()
    delay_before = np.clip(d, 0, None).sum()
    delay_after = np.clip(new, 0, None).sum()
    return {
        "ontime_rate_after": 1 - late_after / len(d) if len(d) else np.nan,
        "late_flights_avoided_per_month": (late_before - late_after) / months,
        "delay_min_avoided_per_month": (delay_before - delay_after) / months,
        "sched_min_added_per_month": change * len(flights) / months,
    }


def _proposed_change(row: pd.Series, cell_flights: pd.DataFrame) -> tuple[str, float]:
    cur = row["current_sched_block"]
    if not math.isfinite(cur) or not math.isfinite(row["actual_block_target"]):
        return "no change", 0.0
    add = round(row["actual_block_target"] - cur)
    if add >= config.MIN_ADJUSTMENT_MIN:
        return "add block", float(min(add, config.MAX_ADD_MIN))
    done = cell_flights.loc[cell_flights["completed"], "actual_elapsed"]
    trim = round(cur - done.quantile(config.TRIM_PERCENTILE)) if len(done) else 0
    if trim >= config.MIN_ADJUSTMENT_MIN and row["ontime_rate"] >= config.TRIM_MIN_ONTIME:
        return "trim block", -float(min(trim, config.MAX_ADD_MIN))
    return "no change", 0.0


def _hours(s: pd.Series) -> str:
    """Departure hours a line covers, e.g. '14,15,16'. Lines built from kicked-back
    flights cover only the hours that failed review, not the whole daypart/route."""
    return ",".join(f"{int(h):02d}" for h in sorted(pd.unique(s.dropna())))


def _rec_id(kind: str, where: str, bucket: str, level: str, hours: str) -> str:
    rid = f"{kind}:{where}:{bucket}"
    return rid if level == "route_hour" else f"{rid}[{hours}]"


def _worth_adding(delay_avoided: float, sched_added: float) -> bool:
    return sched_added > 0 and delay_avoided >= config.MIN_PAD_UTILIZATION * sched_added


def _value(delay_avoided: float, sched_added: float) -> dict:
    """Same formula for every kind: delay minutes saved minus scheduled minutes
    added (trims have negative values for both), at COST_PER_MINUTE."""
    cost = config.COST_PER_MINUTE
    return {"delay_value_usd": delay_avoided * cost,
            "sched_cost_usd": sched_added * cost,
            "value_per_month_usd": (delay_avoided - sched_added) * cost}


def _evidence_block(r: dict) -> str:
    return (f"{r['flights']:,} flights over {r['months_covered']} months; "
            f"scheduled {r['current_min']:.0f} min vs "
            f"{round(r.get('target_pct', config.TARGET_PERCENTILE) * 100)}th-pct "
            f"actual {r['target']:.0f} min (mean gap {r['mean_gap']:+.1f}); "
            f"on-time {r['ontime_rate']:.0%} -> {r['ontime_rate_after']:.0%}; "
            f"controllable share of cause minutes "
            f"{'n/a' if pd.isna(r['controllable_share']) else format(r['controllable_share'], '.0%')}")


def block_candidates(flights: pd.DataFrame, level: str) -> pd.DataFrame:
    """One candidate per cell at `level`, with proposed change and simulated impact."""
    if flights.empty:
        return pd.DataFrame()
    cells = cell_stats(flights, level)
    keyed = flights.assign(bucket=bucket_for(flights, level))
    groups = dict(tuple(keyed.groupby(["origin", "dest", "bucket"])))
    latest = flights["period"].max()
    rows = []
    for _, c in cells.iterrows():
        g = groups[(c["origin"], c["dest"], c["bucket"])]
        hours = _hours(g["dep_hour"])
        if g["period"].max() < latest:      # not in the current schedule
            action, change = "no change", 0.0
        else:
            action, change = _proposed_change(c, g)
        sim = simulate_block_change(g, change)
        if change > 0 and not _worth_adding(sim["delay_min_avoided_per_month"],
                                            sim["sched_min_added_per_month"]):
            action, change = "no change", 0.0
            sim = simulate_block_change(g, 0.0)
        r = {
            "rec_id": _rec_id("block", f"{c['origin']}-{c['dest']}", c["bucket"], level, hours),
            "kind": "block", "level": level,
            "origin": c["origin"], "dest": c["dest"], "bucket": c["bucket"], "hours": hours,
            "action": action, "change_min": change,
            "current_min": c["current_sched_block"],
            "proposed_min": c["current_sched_block"] + change,
            "flights": int(c["flights"]), "months_covered": int(c["months_covered"]),
            "ontime_rate": c["ontime_rate"], "controllable_share": c["controllable_share"],
            **sim,
            "target": c["actual_block_target"], "mean_gap": c["mean_gap"],
        }
        if action == "trim block":   # trims are sized from TRIM_PERCENTILE, so quote that
            done = g.loc[g["completed"], "actual_elapsed"]
            r["target"] = float(done.quantile(config.TRIM_PERCENTILE))
            r["target_pct"] = config.TRIM_PERCENTILE
        r.update(_value(sim["delay_min_avoided_per_month"], sim["sched_min_added_per_month"]))
        r["evidence"] = _evidence_block(r)
        rows.append(r)
    return pd.DataFrame(rows).drop(columns=["target", "mean_gap", "target_pct"],
                                   errors="ignore")


def turn_candidates(turns: pd.DataFrame, level: str) -> pd.DataFrame:
    if turns.empty:
        return pd.DataFrame()
    stats = turn_stats(turns, level)
    key = {"route_hour": turns["outbound_dep_hour"].map("{:02d}".format),
           "route_daypart": turns["outbound_daypart"],
           "route": pd.Series("all", index=turns.index)}[level]
    t = turns.assign(bucket=key)
    rows = []
    for _, s in stats.iterrows():
        g = t[t["bucket"] == s["bucket"]]
        months = max(g["period"].nunique(), 1)
        prop = g[(g["inbound_arr_delay"] >= config.ON_TIME_THRESHOLD_MIN)
                 & (g["outbound_late_aircraft"] > 0)]
        buffer = 0.0
        if len(prop) and (s["propagation_rate"] or 0) >= config.TURN_MIN_PROPAGATION:
            buffer = float(min(round(prop["outbound_late_aircraft"].quantile(
                config.TURN_BUFFER_PERCENTILE)), config.TURN_MAX_BUFFER))
        if buffer < config.MIN_ADJUSTMENT_MIN:
            buffer = 0.0
        avoided = np.minimum(g["outbound_late_aircraft"], buffer).sum() / months
        added = buffer * len(g) / months
        if buffer and not _worth_adding(avoided, added):
            buffer, avoided, added = 0.0, 0.0, 0.0
        hours = _hours(g["outbound_dep_hour"])
        rows.append({
            "rec_id": _rec_id("turn", config.HUB, s["bucket"], level, hours),
            "kind": "turn", "level": level,
            "origin": config.HUB, "dest": config.HUB, "bucket": s["bucket"], "hours": hours,
            "action": "add turn buffer" if buffer else "no change",
            "change_min": buffer,
            "current_min": s["median_sched_turn"],
            "proposed_min": s["median_sched_turn"] + buffer,
            "flights": int(s["turns"]), "months_covered": int(s["months_covered"]),
            "ontime_rate": 1 - s["inbound_late_rate"],
            "ontime_rate_after": np.nan,
            "late_flights_avoided_per_month": np.nan,
            "delay_min_avoided_per_month": avoided,
            "sched_min_added_per_month": added,
            "controllable_share": 1.0,   # late-aircraft minutes are controllable
            **_value(avoided, added),
            "evidence": (f"{int(s['turns']):,} hub turns over {int(s['months_covered'])} months; "
                         f"median scheduled turn {s['median_sched_turn']:.0f} min, "
                         f"{s['tight_share']:.0%} under {config.SHORT_TURN_MIN} min; "
                         f"{0 if pd.isna(s['propagation_rate']) else s['propagation_rate']:.0%} "
                         f"of late inbounds made the outbound late"),
        })
    return pd.DataFrame(rows)


def pool_for(df: pd.DataFrame, failed: pd.DataFrame, level: str, kind: str) -> pd.DataFrame:
    """Rows of df belonging to the failed cells, to be regrouped one level up."""
    if failed.empty:
        return df.iloc[0:0]
    if kind == "block":
        keys = set(zip(failed["origin"], failed["dest"], failed["bucket"]))
        b = bucket_for(df, level)
        mask = [k in keys for k in zip(df["origin"], df["dest"], b)]
    else:
        key = {"route_hour": df["outbound_dep_hour"].map("{:02d}".format),
               "route_daypart": df["outbound_daypart"],
               "route": pd.Series("all", index=df.index)}[level]
        mask = key.isin(set(failed["bucket"]))
    return df[np.asarray(mask, dtype=bool)]


def rank(recs: pd.DataFrame) -> pd.DataFrame:
    """Every recommended line (add block, turn buffer, trim) in one list, ranked
    by net value per month, highest first; ties broken by delay minutes avoided.

    With MIN_PAD_UTILIZATION = 1.0 an addition is only recommended if it pays for
    itself, so every ranked line has a net value >= 0 (decisions.md, 1 Dec 2026;
    before that, fixes were ranked by delay avoided and ~98% lost money).
    The ranking does not weight by delay cause: causes are airline-reported
    judgement calls (proposal, Risks), so they are evidence only."""
    recs = recs.copy()
    ok = recs["status"] == "recommended"
    recs["_group"] = np.where(ok, 0, 1)
    recs = (recs.sort_values(["_group", "value_per_month_usd", "delay_min_avoided_per_month"],
                             ascending=[True, False, False], na_position="last")
                .drop(columns=["_group"]))
    recs["rank"] = pd.NA
    ok = recs["status"] == "recommended"
    recs.loc[ok, "rank"] = range(1, ok.sum() + 1)
    return recs.reset_index(drop=True)


__all__ = ["LEVELS", "block_candidates", "turn_candidates", "pool_for",
           "simulate_block_change", "rank"]
