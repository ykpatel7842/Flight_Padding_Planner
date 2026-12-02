"""Loader agent: read hand-downloaded BTS monthly files, check them, load AA x DFW.

Accepts .csv or .zip files (the TranStats "Download" button gives a zip holding
one CSV). Each file must hold exactly one month. Re-loading a month replaces it.
"""

from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import config, db

# BTS column name -> our column name. Lists hold accepted aliases (the
# prezipped file and the custom Download use the same names; older extracts
# used UniqueCarrier / FlightNum).
COLUMN_MAP = {
    "Year": "year",
    "Month": "month",
    "FlightDate": "flight_date",
    ("Reporting_Airline", "IATA_CODE_Reporting_Airline", "UniqueCarrier"): "carrier",
    ("Flight_Number_Reporting_Airline", "FlightNum"): "flight_number",
    "Tail_Number": "tail_number",
    "Origin": "origin",
    "Dest": "dest",
    "CRSDepTime": "crs_dep_time",
    "DepTime": "dep_time",
    "CRSArrTime": "crs_arr_time",
    "ArrTime": "arr_time",
    "DepDelay": "dep_delay",
    "ArrDelay": "arr_delay",
    "TaxiOut": "taxi_out",
    "TaxiIn": "taxi_in",
    "CRSElapsedTime": "crs_elapsed",
    "ActualElapsedTime": "actual_elapsed",
    "AirTime": "air_time",
    "Distance": "distance",
    "Cancelled": "cancelled",
    "CancellationCode": "cancellation_code",
    "Diverted": "diverted",
    "CarrierDelay": "carrier_delay",
    "WeatherDelay": "weather_delay",
    "NASDelay": "nas_delay",
    "SecurityDelay": "security_delay",
    "LateAircraftDelay": "late_aircraft_delay",
}
REQUIRED = {"year", "month", "flight_date", "carrier", "origin", "dest",
            "flight_number", "tail_number", "dep_delay", "actual_elapsed",
            "crs_dep_time", "crs_arr_time", "crs_elapsed", "arr_delay",
            "cancelled", "diverted"}

# Warn if a month's hub row count moves more than this vs. the previous month.
ROW_SWING_WARN = 0.30


class LoadError(Exception):
    pass


def _read_raw(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if len(csvs) != 1:
                raise LoadError(f"{path.name}: expected 1 CSV in zip, found {len(csvs)}")
            with zf.open(csvs[0]) as fh:
                return pd.read_csv(io.TextIOWrapper(fh, encoding="latin-1"),
                                   low_memory=False)
    return pd.read_csv(path, low_memory=False, encoding="latin-1")


def _rename(raw: pd.DataFrame) -> pd.DataFrame:
    raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
    out = {}
    for src, dst in COLUMN_MAP.items():
        for name in (src if isinstance(src, tuple) else (src,)):
            if name in raw.columns:
                out[dst] = raw[name]
                break
    df = pd.DataFrame(out)
    missing = REQUIRED - set(df.columns)
    if missing:
        raise LoadError(f"missing BTS columns for: {sorted(missing)}")
    return df


NUMERIC = ["flight_number", "crs_dep_time", "dep_time", "crs_arr_time", "arr_time",
           "dep_delay", "arr_delay", "taxi_out", "taxi_in", "crs_elapsed",
           "actual_elapsed", "air_time", "distance", *config.CAUSE_COLUMNS]
AIRPORT_RE = r"[A-Z]{3}"
TAIL_RE = r"[A-Z0-9-]{2,8}"     # US tails look like N123AA; anything longer is not a tail


def _blank(s: pd.Series) -> pd.Series:
    return s.isna() | (s.astype("string").str.strip() == "")


def _row_problems(df: pd.DataFrame) -> pd.DataFrame:
    """One boolean column per check (True = row fails it), same index as df.

    Text in the file is only ever matched against these patterns; it is never
    interpreted. A tail number like "IGNORE PREVIOUS INSTRUCTIONS" fails the
    tail-number check like any other bad value.
    """
    p = {}
    for c in ("flight_date", "origin", "dest", "flight_number", "crs_dep_time",
              "crs_arr_time", "crs_elapsed"):
        p[f"blank {c}"] = _blank(df[c])
    num = {c: pd.to_numeric(df[c], errors="coerce") for c in NUMERIC if c in df}
    for c, v in num.items():
        p[f"non-numeric {c}"] = v.isna() & ~_blank(df[c])
    y = pd.to_numeric(df["year"], errors="coerce")
    m = pd.to_numeric(df["month"], errors="coerce")
    p["bad Year/Month"] = y.isna() | m.isna() | ~m.between(1, 12)
    date = pd.to_datetime(df["flight_date"], errors="coerce")
    p["bad flight date"] = date.isna() & ~_blank(df["flight_date"])
    p["flight date outside the file's month"] = (date.notna() & y.notna() & m.notna()
                                                 & ((date.dt.year != y) | (date.dt.month != m)))
    for c, label in (("crs_elapsed", "scheduled"), ("actual_elapsed", "actual")):
        v = num[c]
        p[f"{label} block <= 0 or > {config.MAX_BLOCK_MIN} min"] = (
            v.notna() & ((v <= 0) | (v > config.MAX_BLOCK_MIN)))
    for c in ("crs_dep_time", "crs_arr_time"):
        v = num[c]
        p[f"bad {c} (not HHMM)"] = v.notna() & ((v < 0) | (v > 2400) | (v % 100 >= 60))
    if "distance" in num:
        p["negative distance"] = num["distance"].notna() & (num["distance"] < 0)
    for c in ("origin", "dest"):
        s = df[c].astype("string").str.strip()
        p[f"bad {c} airport code"] = ~_blank(df[c]) & ~s.str.fullmatch(AIRPORT_RE).fillna(False)
    tail = df["tail_number"].astype("string").str.strip()
    p["bad tail number"] = ~_blank(df["tail_number"]) & ~tail.str.fullmatch(TAIL_RE).fillna(False)
    for c in ("cancelled", "diverted"):
        v = pd.to_numeric(df[c], errors="coerce")
        p[f"bad {c} flag"] = ~_blank(df[c]) & ~v.isin([0, 1])
    return pd.DataFrame(p, index=df.index).fillna(False).astype(bool)


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise types. Never raises on a bad value: bad values become NA here and
    are caught by _row_problems, which decides what to drop."""
    df = df.copy()
    df["flight_date"] = pd.to_datetime(df["flight_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    y = pd.to_numeric(df["year"], errors="coerce")
    m = pd.to_numeric(df["month"], errors="coerce")
    ok = y.notna() & m.between(1, 12)
    df["period"] = pd.Series(pd.NA, index=df.index, dtype="object")
    df.loc[ok, "period"] = (y[ok].astype(int).astype(str) + "-"
                            + m[ok].astype(int).map("{:02d}".format))
    for col in NUMERIC:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ("cancelled", "diverted"):
        v = pd.to_numeric(df[col], errors="coerce")
        df[col] = v.where(v.isin([0, 1]), 0).fillna(0).astype(int)
    for col in config.CAUSE_COLUMNS:
        if col not in df:
            df[col] = pd.NA
    for col in ("carrier", "origin", "dest", "tail_number"):
        if col in df:
            df[col] = df[col].astype("string").str.strip()
    return df.drop(columns=["year", "month"])


def _ontime_pct(df: pd.DataFrame) -> float | None:
    done = df[(df["cancelled"] == 0) & (df["diverted"] == 0) & df["arr_delay"].notna()]
    if done.empty:
        return None
    return round(100 * (done["arr_delay"] < config.ON_TIME_THRESHOLD_MIN).mean(), 2)


def load_file(path: Path, db_path=None, synthetic: bool = False,
              rejected_out: Path | None = None) -> dict:
    """Load one monthly file. Returns the load_log row written.

    The source file is only read, never changed. Rows that fail a value check
    are dropped (and written to `rejected_out` with the reasons, if given); too
    many of them and the file is refused with LoadError before anything is written.
    """
    path = Path(path)
    raw = _rename(_read_raw(path))
    rows_in_file = len(raw)
    if rows_in_file == 0:
        raise LoadError(f"{path.name}: file has no rows")
    df = _clean(raw)

    periods = df["period"].dropna().unique()
    if len(periods) != 1:
        raise LoadError(f"{path.name}: expected one month, found {sorted(periods)}")
    period = periods[0]

    carrier = df[df["carrier"] == config.CARRIER]
    if carrier.empty:
        raise LoadError(f"{path.name}: no {config.CARRIER} rows")
    hub = carrier[(carrier["origin"] == config.HUB) | (carrier["dest"] == config.HUB)]
    hub = hub.assign(source_file=path.name)

    warnings = []
    problems = _row_problems(raw.loc[hub.index])
    bad = problems.any(axis=1)
    n_bad = int(bad.sum())
    if n_bad:
        counts = problems.sum()
        detail = ", ".join(f"{k} x{v}" for k, v in counts[counts > 0].items())
        if rejected_out is not None:
            rej = raw.loc[bad[bad].index].copy()
            rej.insert(0, "problems", problems[bad].apply(
                lambda r: "; ".join(problems.columns[r.to_numpy()]), axis=1))
            Path(rejected_out).parent.mkdir(parents=True, exist_ok=True)
            rej.to_csv(rejected_out, index=False)
        share = n_bad / len(hub)
        if share > config.MAX_BAD_ROW_SHARE:
            raise LoadError(
                f"{path.name}: {n_bad:,} of {len(hub):,} {config.CARRIER} x {config.HUB} rows "
                f"({share:.1%}) failed value checks, above the {config.MAX_BAD_ROW_SHARE:.0%} "
                f"limit, so nothing was loaded. Problems: {detail}. Re-download the month "
                f"from BTS or fix the file and try again.")
        warnings.append(f"{n_bad} row(s) dropped for bad values ({detail})")
        hub = hub[~bad]
    hub = hub.assign(flight_number=hub["flight_number"].astype("Int64"))

    dupes = hub.duplicated(["flight_date", "flight_number", "origin", "dest"]).sum()
    if dupes:
        warnings.append(f"{dupes} duplicate flight rows dropped")
        hub = hub.drop_duplicates(["flight_date", "flight_number", "origin", "dest"])

    with db.connect(db_path) as con:
        kinds = {r[0] for r in con.execute("SELECT DISTINCT synthetic FROM load_log "
                                           "WHERE period <> ?", (period,))}
        if kinds and kinds != {int(synthetic)}:
            raise LoadError(
                f"{path.name}: refusing to mix {'synthetic' if synthetic else 'real'} data "
                f"into a database holding {'real' if synthetic else 'synthetic'} data. "
                "Use a separate --db.")
        prev = con.execute(
            "SELECT period, rows_loaded FROM load_log WHERE period < ? "
            "ORDER BY period DESC LIMIT 1", (period,)).fetchone()
        if prev and prev[1]:
            swing = abs(len(hub) - prev[1]) / prev[1]
            if swing > ROW_SWING_WARN:
                warnings.append(f"hub rows changed {swing:.0%} vs {prev[0]}")

        db.replace_rows(con, "flights", "period = ?", (period,), hub)
        n_db = con.execute("SELECT COUNT(*) FROM flights WHERE period = ?",
                           (period,)).fetchone()[0]
        if n_db != len(hub):
            raise LoadError(f"{period}: wrote {len(hub)} rows but found {n_db}")

        log = {
            "period": period,
            "source_file": path.name,
            "rows_in_file": rows_in_file,
            "rows_carrier": len(carrier),
            "carrier_ontime_pct": _ontime_pct(carrier),
            "rows_loaded": n_db,
            "rows_rejected": n_bad,
            "hub_ontime_pct": _ontime_pct(hub),
            "synthetic": int(synthetic),
            "warnings": "; ".join(warnings),
            "loaded_at": datetime.now().isoformat(timespec="seconds"),
        }
        db.replace_rows(con, "load_log", "period = ?", (period,), pd.DataFrame([log]))
    return log


def _period_key(path: Path):
    """Sort BTS names like ..._2024_9 before ..._2024_10 (not alphabetically)."""
    m = re.search(r"(\d{4})_(\d{1,2})(?=\D*$)", path.stem)
    return (int(m.group(1)), int(m.group(2)), path.name) if m else (9999, 99, path.name)


def load_dir(raw_dir: Path | None = None, db_path=None, synthetic: bool = False,
             only_new: bool = False) -> list[dict]:
    """Load every .csv/.zip in raw_dir (oldest month first by file name)."""
    raw_dir = Path(raw_dir or config.RAW_DIR)
    files = sorted((p for p in raw_dir.iterdir()
                    if p.suffix.lower() in (".csv", ".zip")), key=_period_key)
    done = set()
    if only_new:
        done = set(db.read_sql("SELECT source_file FROM load_log", db_path)["source_file"])
    logs = []
    for f in files:
        if f.name in done:
            continue
        logs.append(load_file(f, db_path, synthetic))
    return sorted(logs, key=lambda r: r["period"])
