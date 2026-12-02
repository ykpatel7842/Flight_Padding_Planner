"""Export: tidy, analysis-ready tables for use outside the dashboard.

`python -m fpp export` writes one folder per brief month with plain CSVs (and an
Excel workbook with one sheet per table) plus a data dictionary, so the numbers
can go straight into a spreadsheet, a notebook or a report. Every file carries
the BTS source line.

`route_month_summary` is also used by the dashboard's trend and explorer views.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config, db

SOURCE = ("Source: U.S. Bureau of Transportation Statistics, Reporting Carrier On-Time "
          "Performance (TranStats). Delay causes are as reported by the airline. Cost per "
          f"minute ${config.COST_PER_MINUTE} (A4A 2025, from DOT Form 41). Class project; "
          "not affiliated with American Airlines.")

LATE = config.ON_TIME_THRESHOLD_MIN

# SQL for one row per month x route. Completed = not cancelled, not diverted and
# with an arrival delay, the same rule as analyst.prepare().
_COMPLETED = "(cancelled = 0 AND diverted = 0 AND arr_delay IS NOT NULL AND actual_elapsed IS NOT NULL)"
ROUTE_MONTH_SQL = f"""
SELECT period, origin, dest,
       COUNT(*)                                                       AS flights,
       SUM(CASE WHEN {_COMPLETED} THEN 1 ELSE 0 END)                  AS completed,
       SUM(cancelled)                                                 AS cancelled,
       SUM(diverted)                                                  AS diverted,
       SUM(CASE WHEN {_COMPLETED} AND arr_delay >= {LATE} THEN 1 ELSE 0 END) AS late,
       AVG(CASE WHEN {_COMPLETED} THEN arr_delay END)                 AS mean_arr_delay,
       AVG(CASE WHEN {_COMPLETED} THEN actual_elapsed - crs_elapsed END) AS mean_block_gap,
       AVG(crs_elapsed)                                               AS mean_sched_block,
       SUM(COALESCE(carrier_delay, 0))                                AS carrier_delay,
       SUM(COALESCE(weather_delay, 0))                                AS weather_delay,
       SUM(COALESCE(nas_delay, 0))                                    AS nas_delay,
       SUM(COALESCE(security_delay, 0))                               AS security_delay,
       SUM(COALESCE(late_aircraft_delay, 0))                          AS late_aircraft_delay
FROM flights {{where}}
GROUP BY period, origin, dest
ORDER BY period, origin, dest
"""

# Plain-English description of every exported column.
DICTIONARY = {
    # identifiers
    "as_of": "Brief month (YYYY-MM). Each brief uses the trailing "
             f"{config.WINDOW_MONTHS} months ending here.",
    "period": "Calendar month of the flights (YYYY-MM).",
    "origin": "Departure airport (IATA code).",
    "dest": "Arrival airport (IATA code).",
    "route": "origin-dest.",
    "level": "Grouping: route_hour (route x scheduled departure hour), route_daypart, or route.",
    "bucket": "Departure hour '00'-'23', a daypart name, or 'all', depending on level.",
    "hours": "Departure hours the line covers (comma-separated).",
    # flight counts and rates
    "flights": "Flights, including cancelled and diverted ones.",
    "completed": "Flights that operated and arrived (not cancelled or diverted).",
    "cancelled": "Cancelled flights.",
    "diverted": "Diverted flights.",
    "late": f"Completed flights arriving {LATE}+ minutes late.",
    "ontime_rate": f"Share of completed flights arriving less than {LATE} min late (DOT rule).",
    "late_rate": f"Share of completed flights arriving {LATE}+ min late.",
    "cancel_rate": "Share of flights cancelled.",
    "months_covered": "Months in the window with at least one flight.",
    # block time
    "mean_arr_delay": "Average arrival delay in minutes (negative = early).",
    "mean_block_gap": "Average actual minus scheduled block minutes.",
    "mean_gap": "Average actual minus scheduled block minutes.",
    "mean_sched_block": "Average scheduled gate-to-gate minutes.",
    "current_sched_block": "Median scheduled block minutes in the latest month.",
    "actual_block_median": "Median actual gate-to-gate minutes.",
    "actual_block_target": f"{int(config.TARGET_PERCENTILE * 100)}th-percentile actual block "
                           "minutes (the Planner's target).",
    # causes
    "carrier_delay": "Reported delay minutes: air carrier (as reported by the airline).",
    "weather_delay": "Reported delay minutes: extreme weather (as reported).",
    "nas_delay": "Reported delay minutes: National Aviation System (as reported).",
    "security_delay": "Reported delay minutes: security (as reported).",
    "late_aircraft_delay": "Reported delay minutes: late-arriving aircraft (as reported).",
    "controllable_share": "Share of reported delay minutes coded air carrier or late aircraft.",
    # recommendations
    "rec_id": "Stable id: kind:route:bucket.",
    "kind": "block (flight time) or turn (ground time at the hub).",
    "action": "add block, trim block, add turn buffer, or no change.",
    "change_min": "Minutes to add (+) or remove (-).",
    "current_min": "Scheduled minutes today.",
    "proposed_min": "Scheduled minutes after the change.",
    "ontime_rate_after": "Simulated on-time share with the change in place.",
    "late_flights_avoided_per_month": "Flights per month flipping from late to on time.",
    "delay_min_avoided_per_month": "Arrival delay minutes removed per month.",
    "sched_min_added_per_month": "Scheduled aircraft minutes added per month (negative for trims).",
    "delay_value_usd": f"Delay minutes avoided x ${config.COST_PER_MINUTE}.",
    "sched_cost_usd": f"Scheduled minutes added x ${config.COST_PER_MINUTE}.",
    "value_per_month_usd": "delay_value_usd - sched_cost_usd.",
    "rank": "Priority, 1 = first. Blank for unchanged or held-back lines.",
    "status": "recommended, no change, or not enough evidence.",
    "review_round": "Reviewer rounds used.",
    "review_notes": "Why the Reviewer held the line back, if it did.",
    "evidence": "The numbers behind the line, in one sentence.",
    # turns
    "turns": f"Aircraft turning at {config.HUB} within {config.MAX_TURN_MIN} min.",
    "median_sched_turn": "Median scheduled ground minutes.",
    "tight_share": f"Share of turns scheduled under {config.SHORT_TURN_MIN} min.",
    "inbound_late_rate": f"Share of inbound aircraft arriving {LATE}+ min late.",
    "propagation_rate": "Of late inbounds, share whose next departure had late-aircraft delay.",
    "late_aircraft_minutes": "Late-aircraft delay minutes on the outbound flights.",
    # load log
    "source_file": "BTS file the month was loaded from.",
    "rows_in_file": "All rows in the BTS file (all carriers).",
    "rows_carrier": f"{config.CARRIER} rows system-wide.",
    "carrier_ontime_pct": f"{config.CARRIER} on-time %, system-wide (compare with DOT ATCR).",
    "rows_loaded": f"{config.CARRIER} rows touching {config.HUB} (kept for analysis).",
    "rows_rejected": f"{config.CARRIER} x {config.HUB} rows dropped by the Loader's value checks "
                     "(blank or impossible values); saved with reasons in the run folder.",
    "hub_ontime_pct": f"On-time % for the {config.HUB} flights.",
    "synthetic": "1 if the month is synthetic test data.",
    "warnings": "Loader warnings, if any.",
    "loaded_at": "When the month was loaded.",
}


def route_month_summary(db_path=None, start: str | None = None,
                        end: str | None = None) -> pd.DataFrame:
    """One row per month x route with counts, on-time and reported causes."""
    clauses, params = [], []
    if start:
        clauses.append("period >= ?")
        params.append(start)
    if end:
        clauses.append("period <= ?")
        params.append(end)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    df = db.read_sql(ROUTE_MONTH_SQL.format(where=where), db_path, tuple(params))
    df.insert(3, "route", df["origin"] + "-" + df["dest"])
    df["ontime_rate"] = 1 - df["late"] / df["completed"].where(df["completed"] > 0)
    df["late_rate"] = 1 - df["ontime_rate"]
    df["cancel_rate"] = df["cancelled"] / df["flights"]
    return df


def tables_for(as_of: str, db_path=None) -> dict[str, pd.DataFrame]:
    """Every analysis table for one brief month, ready to save."""
    def q(sql, params=()):
        return db.read_sql(sql, db_path, params)

    recs = q("SELECT * FROM recommendations WHERE as_of = ? ORDER BY rank IS NULL, rank", (as_of,))
    if recs.empty:
        raise ValueError(f"no brief for {as_of}; run `python -m fpp run --as-of {as_of}` first")
    cells = q("SELECT * FROM cell_stats WHERE as_of = ?", (as_of,))
    from .periods import window
    start, end = window(as_of, config.WINDOW_MONTHS)
    return {
        "recommendations": recs[recs["status"] == "recommended"],
        "all_lines": recs,
        "route_hour": cells[cells["level"] == "route_hour"].drop(columns="level"),
        "route": cells[cells["level"] == "route"].drop(columns=["level", "bucket"]),
        "hub_turns": q("SELECT * FROM turn_stats WHERE as_of = ?", (as_of,)),
        "route_by_month": route_month_summary(db_path, start, end),
        "data_loads": q("SELECT * FROM load_log ORDER BY period"),
    }


def dictionary_for(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, df in tables.items():
        for c in df.columns:
            rows.append({"table": name, "column": c,
                         "description": DICTIONARY.get(c, "")})
    return pd.DataFrame(rows)


def export(as_of: str | None = None, db_path=None, out_dir: Path | None = None,
           excel: bool = True) -> Path:
    """Write CSVs (+ optional Excel workbook) and a data dictionary. Returns the folder."""
    if as_of is None:
        got = db.read_sql("SELECT MAX(as_of) a FROM recommendations", db_path)["a"].iloc[0]
        if got is None:
            raise ValueError("no brief has been run yet; run `python -m fpp run` first")
        as_of = got
    tables = tables_for(as_of, db_path)
    synth = bool(db.read_sql("SELECT MAX(synthetic) s FROM load_log", db_path)["s"].iloc[0])
    folder = Path(out_dir or config.output_dir_for(db_path)) / f"export_{as_of}"
    folder.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(folder / f"{name}.csv", index=False)
    dic = dictionary_for(tables)
    dic.to_csv(folder / "data_dictionary.csv", index=False)
    readme = [f"Schedule padding planner export - {config.CARRIER} at {config.HUB}, as of {as_of}",
              "", *(f"{n}.csv: {len(df):,} rows" for n, df in tables.items()),
              "data_dictionary.csv: what every column means", "", SOURCE]
    if synth:
        readme.insert(1, "SYNTHETIC DATA - for testing the pipeline only.")
    (folder / "README.txt").write_text("\n".join(readme) + "\n", encoding="utf-8")
    if excel:
        write_workbook(tables, dic, folder / f"padding_planner_{as_of}.xlsx", synth)
    return folder


def write_workbook(tables: dict[str, pd.DataFrame], dic: pd.DataFrame, path,
                   synthetic: bool = False) -> None:
    """One sheet per table plus 'About' and 'Dictionary'. Accepts a path or a buffer."""
    about = pd.DataFrame({"About": [
        f"Schedule padding planner - {config.CARRIER} at {config.HUB}",
        "SYNTHETIC DATA - testing only." if synthetic else "Real BTS data.",
        SOURCE]})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        about.to_excel(xw, sheet_name="About", index=False)
        for name, df in tables.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)
        dic.to_excel(xw, sheet_name="Dictionary", index=False)
        for ws in xw.book.worksheets:          # readable column widths, frozen header
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = max(len(str(c.value or "")) for c in list(col)[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 8), 60)
