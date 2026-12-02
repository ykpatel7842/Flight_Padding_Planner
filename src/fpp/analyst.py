"""Analyst agent: scheduled vs. actual block time, delay causes, hub turns.

All grouping is by (origin, dest, bucket) where bucket depends on the level:
  route_hour    -> scheduled departure hour, '00'..'23'
  route_daypart -> early / midday / afternoon / evening
  route         -> 'all'
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, db
from .periods import window

LEVELS = ["route_hour", "route_daypart", "route"]
CAUSES = list(config.CAUSE_COLUMNS)


def _daypart(hour: pd.Series) -> pd.Series:
    out = pd.Series("evening", index=hour.index, dtype="object")
    for name, hours in config.DAYPARTS.items():
        out[hour.isin(list(hours))] = name
    return out


def hhmm_to_min(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    return (s // 100) * 60 + s % 100


def prepare(flights: pd.DataFrame) -> pd.DataFrame:
    """Add derived per-flight columns used by every downstream step."""
    df = flights.copy()
    hour = (pd.to_numeric(df["crs_dep_time"], errors="coerce") // 100).clip(0, 23)
    df["dep_hour"] = hour.astype("Int64")
    df["daypart"] = _daypart(df["dep_hour"])
    df["completed"] = ((df["cancelled"] == 0) & (df["diverted"] == 0)
                       & df["actual_elapsed"].notna() & df["arr_delay"].notna())
    df["block_gap"] = df["actual_elapsed"] - df["crs_elapsed"]
    df["late"] = df["completed"] & (df["arr_delay"] >= config.ON_TIME_THRESHOLD_MIN)
    for c in CAUSES:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    return df


def bucket_for(df: pd.DataFrame, level: str) -> pd.Series:
    if level == "route_hour":
        return df["dep_hour"].map(lambda h: f"{int(h):02d}")
    if level == "route_daypart":
        return df["daypart"]
    if level == "route":
        return pd.Series("all", index=df.index)
    raise ValueError(level)


def _cell(g: pd.DataFrame) -> pd.Series:
    done = g[g["completed"]]
    latest = g["period"].max()
    sched_latest = g.loc[g["period"] == latest, "crs_elapsed"]
    causes = {c: float(done[c].sum()) for c in CAUSES}
    total_cause = sum(causes.values())
    ctrl = sum(causes[c] for c in config.CONTROLLABLE_CAUSES)
    return pd.Series({
        "flights": len(g),
        "completed": len(done),
        "months_covered": g["period"].nunique(),
        "current_sched_block": float(sched_latest.median()),
        "actual_block_median": float(done["actual_elapsed"].median()) if len(done) else np.nan,
        "actual_block_target": (float(done["actual_elapsed"].quantile(config.TARGET_PERCENTILE))
                                if len(done) else np.nan),
        "mean_gap": float(done["block_gap"].mean()) if len(done) else np.nan,
        "ontime_rate": float(1 - done["late"].mean()) if len(done) else np.nan,
        "cancel_rate": float(g["cancelled"].mean()),
        **causes,
        "controllable_share": ctrl / total_cause if total_cause else np.nan,
    })


def cell_stats(flights: pd.DataFrame, level: str) -> pd.DataFrame:
    """One row per (origin, dest, bucket) at the given level."""
    if flights.empty:
        return pd.DataFrame()
    df = flights.assign(bucket=bucket_for(flights, level))
    out = (df.groupby(["origin", "dest", "bucket"], sort=True)
             .apply(_cell, include_groups=False).reset_index())
    out.insert(0, "level", level)
    for c in ("flights", "completed", "months_covered"):
        out[c] = out[c].astype(int)
    return out


def hub_turns(flights: pd.DataFrame, hub: str = config.HUB) -> pd.DataFrame:
    """Pair each inbound-to-hub flight with the same tail's next hub departure.

    Times are local HHMM at the hub for both legs, so no time-zone shift is
    needed. Turns that cross midnight or have a missing tail are dropped.
    """
    # Pair on the full schedule first (incl. cancelled legs), then keep pairs
    # where both legs operated - otherwise a cancellation would pair an inbound
    # with a later, unrelated departure.
    df = flights[flights["tail_number"].notna()].copy()
    df["crs_dep_m"] = hhmm_to_min(df["crs_dep_time"])
    df["crs_arr_m"] = hhmm_to_min(df["crs_arr_time"])
    df = df.sort_values(["tail_number", "flight_date", "crs_dep_m"])
    nxt = df.groupby(["tail_number", "flight_date"]).shift(-1)
    both_flew = ((df["cancelled"] == 0) & (df["diverted"] == 0)
                 & (nxt["cancelled"] == 0) & (nxt["diverted"] == 0))
    pair = pd.DataFrame({
        "period": df["period"],
        "inbound_origin": df["origin"],
        "outbound_dest": nxt["dest"],
        "outbound_dep_hour": nxt["dep_hour"],
        "outbound_daypart": nxt["daypart"],
        "sched_turn": nxt["crs_dep_m"] - df["crs_arr_m"],
        "inbound_arr_delay": df["arr_delay"],
        "outbound_dep_delay": nxt["dep_delay"],
        "outbound_late_aircraft": pd.to_numeric(nxt["late_aircraft_delay"], errors="coerce"),
    })
    ok = ((df["dest"] == hub) & (nxt["origin"] == hub) & both_flew
          & (pair["sched_turn"] > 0) & (pair["sched_turn"] <= config.MAX_TURN_MIN))
    pair = pair[ok.fillna(False)].reset_index(drop=True)
    pair["outbound_late_aircraft"] = pair["outbound_late_aircraft"].fillna(0.0)
    pair["outbound_dep_hour"] = pair["outbound_dep_hour"].astype(int)
    return pair


def turn_stats(turns: pd.DataFrame, level: str) -> pd.DataFrame:
    if turns.empty:
        return pd.DataFrame()
    key = {"route_hour": turns["outbound_dep_hour"].map("{:02d}".format),
           "route_daypart": turns["outbound_daypart"],
           "route": pd.Series("all", index=turns.index)}[level]
    t = turns.assign(bucket=key)
    inbound_late = t["inbound_arr_delay"] >= config.ON_TIME_THRESHOLD_MIN
    t = t.assign(inbound_late=inbound_late,
                 propagated=inbound_late & (t["outbound_late_aircraft"] > 0),
                 tight=t["sched_turn"] < config.SHORT_TURN_MIN)
    g = t.groupby("bucket")
    out = pd.DataFrame({
        "turns": g.size(),
        "months_covered": g["period"].nunique(),
        "median_sched_turn": g["sched_turn"].median(),
        "tight_share": g["tight"].mean(),
        "inbound_late_rate": g["inbound_late"].mean(),
        "propagation_rate": g["propagated"].sum() / g["inbound_late"].sum().replace(0, np.nan),
        "late_aircraft_minutes": g["outbound_late_aircraft"].sum(),
    }).reset_index()
    out.insert(0, "level", level)
    return out


def run(as_of: str, db_path=None) -> dict[str, pd.DataFrame]:
    """Compute and store Analyst tables for the trailing window ending as_of."""
    start, end = window(as_of, config.WINDOW_MONTHS)
    flights = prepare(db.load_flights(start, end, db_path))
    if flights.empty:
        raise ValueError(f"no flights loaded for {start}..{end}")
    cells = pd.concat([cell_stats(flights, lv) for lv in LEVELS], ignore_index=True)
    turns = hub_turns(flights)
    tstats = turn_stats(turns, "route_hour")
    with db.connect(db_path) as con:
        db.replace_rows(con, "cell_stats", "as_of = ?", (as_of,),
                        cells.assign(as_of=as_of))
        db.replace_rows(con, "turn_stats", "as_of = ?", (as_of,),
                        tstats.drop(columns="level").assign(as_of=as_of))
    return {"flights": flights, "cells": cells, "turns": turns, "turn_stats": tstats}
