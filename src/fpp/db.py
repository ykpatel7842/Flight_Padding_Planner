"""SQLite storage. One file, free, runs locally, readable from Streamlit.

The hosted dashboard reads a read-only MySQL copy instead (see cloud.py); every write
below is SQLite only."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS flights (
    period              TEXT NOT NULL,      -- 'YYYY-MM'
    flight_date         TEXT NOT NULL,      -- 'YYYY-MM-DD'
    carrier             TEXT NOT NULL,
    flight_number       INTEGER,
    tail_number         TEXT,
    origin              TEXT NOT NULL,
    dest                TEXT NOT NULL,
    crs_dep_time        INTEGER,            -- local HHMM
    dep_time            INTEGER,
    crs_arr_time        INTEGER,
    arr_time            INTEGER,
    dep_delay           REAL,
    arr_delay           REAL,
    taxi_out            REAL,
    taxi_in             REAL,
    crs_elapsed         REAL,               -- scheduled block minutes
    actual_elapsed      REAL,               -- actual block minutes
    air_time            REAL,
    distance            REAL,
    cancelled           INTEGER,
    cancellation_code   TEXT,
    diverted            INTEGER,
    carrier_delay       REAL,
    weather_delay       REAL,
    nas_delay           REAL,
    security_delay      REAL,
    late_aircraft_delay REAL,
    source_file         TEXT
);
CREATE INDEX IF NOT EXISTS ix_flights_period ON flights(period);
CREATE INDEX IF NOT EXISTS ix_flights_route ON flights(origin, dest);

CREATE TABLE IF NOT EXISTS load_log (
    period              TEXT PRIMARY KEY,
    source_file         TEXT,
    rows_in_file        INTEGER,
    rows_carrier        INTEGER,            -- all AA rows (for ATCR cross-check)
    carrier_ontime_pct  REAL,               -- AA system-wide, completed flights
    rows_loaded         INTEGER,            -- AA rows touching the hub
    hub_ontime_pct      REAL,
    synthetic           INTEGER DEFAULT 0,
    warnings            TEXT,
    loaded_at           TEXT
);

CREATE TABLE IF NOT EXISTS cell_stats (       -- Analyst output
    as_of TEXT, level TEXT, origin TEXT, dest TEXT, bucket TEXT,
    flights INTEGER, completed INTEGER, months_covered INTEGER,
    current_sched_block REAL, actual_block_median REAL, actual_block_target REAL,
    mean_gap REAL, ontime_rate REAL, cancel_rate REAL,
    carrier_delay REAL, weather_delay REAL, nas_delay REAL,
    security_delay REAL, late_aircraft_delay REAL, controllable_share REAL
);

CREATE TABLE IF NOT EXISTS turn_stats (       -- Analyst output, hub turns
    as_of TEXT, bucket TEXT, turns INTEGER, months_covered INTEGER,
    median_sched_turn REAL, tight_share REAL, inbound_late_rate REAL,
    propagation_rate REAL, late_aircraft_minutes REAL
);

CREATE TABLE IF NOT EXISTS recommendations (  -- Planner + Reviewer output
    as_of TEXT, rec_id TEXT, kind TEXT, level TEXT,
    origin TEXT, dest TEXT, bucket TEXT,
    hours TEXT,                                 -- departure hours the line covers
    action TEXT, change_min REAL, current_min REAL, proposed_min REAL,
    flights INTEGER, months_covered INTEGER, ontime_rate REAL,
    ontime_rate_after REAL, late_flights_avoided_per_month REAL,
    delay_min_avoided_per_month REAL, sched_min_added_per_month REAL,
    controllable_share REAL, delay_value_usd REAL, sched_cost_usd REAL,
    value_per_month_usd REAL,
    rank INTEGER, status TEXT, review_round INTEGER, review_notes TEXT,
    evidence TEXT
);

CREATE TABLE IF NOT EXISTS run_log (
    as_of TEXT, step TEXT, seconds REAL, detail TEXT, run_at TEXT
);

-- A person signs off each brief before the dashboard shows it by default.
-- status: 'pending' (new figures, not yet seen) | 'approved' | 'rejected'.
-- Briefs built before this table existed have no row ("no sign-off record").
CREATE TABLE IF NOT EXISTS brief_status (
    as_of TEXT PRIMARY KEY, status TEXT NOT NULL, run_id TEXT,
    decided_by TEXT, decided_at TEXT, note TEXT
);
"""

# Columns added after the first release; added in place to existing databases.
MIGRATIONS = {"load_log": {"rows_rejected": "INTEGER DEFAULT 0"}}


def _migrate(con: sqlite3.Connection) -> None:
    for table, cols in MIGRATIONS.items():
        have = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
        for col, decl in cols.items():
            if col not in have:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")


@contextmanager
def connect(db_path: Path | str | None = None):
    path = Path(db_path or config.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    # WAL lets the dashboard keep reading while a monthly run writes, and the
    # timeout waits out short locks instead of failing with "database is locked".
    con = sqlite3.connect(path, timeout=120)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
        _migrate(con)
        yield con
        con.commit()
    finally:
        con.close()


def cloud_mode(db_path=None) -> bool:
    """True when reads go to the class MySQL copy (hosted dashboard, read-only).
    An explicit SQLite path always means SQLite."""
    return config.DB_BACKEND == "mysql" and db_path is None


def available(db_path=None) -> bool:
    return cloud_mode(db_path) or Path(db_path or config.DB_PATH).exists()


def read_sql(sql: str, db_path=None, params=()) -> pd.DataFrame:
    if cloud_mode(db_path):
        from . import cloud
        return cloud.read_sql(sql, params)
    with connect(db_path) as con:
        return pd.read_sql_query(sql, con, params=params)


def replace_rows(con: sqlite3.Connection, table: str, where: str, params: tuple,
                 df: pd.DataFrame) -> None:
    """Delete matching rows, then append df. Makes every step re-runnable."""
    con.execute(f"DELETE FROM {table} WHERE {where}", params)
    if not df.empty:
        df.to_sql(table, con, if_exists="append", index=False)


def loaded_periods(db_path=None) -> list[str]:
    df = read_sql("SELECT period FROM load_log ORDER BY period", db_path)
    return df["period"].tolist()


def set_brief_status(as_of: str, status: str, db_path=None, run_id: str | None = None,
                     decided_by: str | None = None, note: str | None = None) -> None:
    if status not in ("pending", "approved", "rejected"):
        raise ValueError(f"unknown brief status {status!r}")
    from datetime import datetime
    row = pd.DataFrame([{"as_of": as_of, "status": status, "run_id": run_id,
                         "decided_by": decided_by,
                         "decided_at": datetime.now().isoformat(timespec="seconds"),
                         "note": note}])
    with connect(db_path) as con:
        if run_id is None:      # keep the run that built the brief when only deciding
            old = con.execute("SELECT run_id FROM brief_status WHERE as_of = ?",
                              (as_of,)).fetchone()
            row["run_id"] = old[0] if old else None
        replace_rows(con, "brief_status", "as_of = ?", (as_of,), row)


def brief_status(db_path=None) -> pd.DataFrame:
    return read_sql("SELECT * FROM brief_status ORDER BY as_of", db_path)


def load_flights(start: str, end: str, db_path=None) -> pd.DataFrame:
    """Flights with start <= period <= end (periods are 'YYYY-MM')."""
    return read_sql(
        "SELECT * FROM flights WHERE period BETWEEN ? AND ?", db_path, (start, end)
    )
