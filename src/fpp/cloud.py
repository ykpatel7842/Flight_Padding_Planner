"""Class MySQL database (cloud bonus): a read-only copy of one approved brief.

    python -m fpp cloud-upload --as-of 2026-09     # copy it up (logged to work/runs/)

What goes up: the brief's 12-month window of flights and load_log rows, that brief's
cell_stats / turn_stats / run_log rows, every brief's recommendations (for the history
chart) and sign-off rows, plus two files the dashboard reads (the out-of-sample test result
and the trained forecast models). Only an APPROVED brief can be uploaded: a person approves
before anything is published.

The hosted dashboard reads it with FPP_DB_BACKEND=mysql. Credentials always come from
environment variables (Streamlit Secrets in the cloud, the git-ignored .env locally) and
are never written to a log.
"""

from __future__ import annotations

import os
import re
import sqlite3
import tempfile
import threading
import time
import warnings
from pathlib import Path

import pandas as pd

from . import config

KEYS = ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME")
ROW_ID = "_row_id"   # DigitalOcean MySQL requires a primary key on every table
LONG_TEXT = {"evidence", "review_notes", "detail", "warnings", "note"}
APP_FILES = {   # name in the cloud -> local file
    "simulate_real.json": config.OUTPUT_DIR / "simulate_real.json",
    "fpp_models.joblib": config.ROOT / "data" / "models" / "fpp_models.joblib",
}


# ---------------------------------------------------------------- settings / connection
def settings() -> dict:
    """DB_* from the environment; locally, fill gaps from .env (never printed)."""
    cfg = {k: os.environ.get(k) for k in KEYS}
    if not all(cfg.values()) and config.ENV_FILE.exists():
        for line in config.ENV_FILE.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip() in KEYS and not cfg.get(k.strip()):
                cfg[k.strip()] = v.strip()
    missing = [k for k in KEYS if not cfg.get(k)]
    if missing:
        raise RuntimeError("cloud database settings missing: " + ", ".join(missing)
                           + " (set them in .env locally or Streamlit Secrets in the cloud)")
    return cfg


def connect():
    import pymysql
    from pymysql.constants import FIELD_TYPE
    from pymysql.converters import conversions
    conv = conversions.copy()
    conv[FIELD_TYPE.DECIMAL] = conv[FIELD_TYPE.NEWDECIMAL] = float   # SUM() returns DECIMAL
    c = settings()
    return pymysql.connect(host=c["DB_HOST"], port=int(c["DB_PORT"]), user=c["DB_USER"],
                           password=c["DB_PASSWORD"], database=c["DB_NAME"], conv=conv,
                           connect_timeout=20, ssl={"ssl": {}}, autocommit=True,
                           charset="utf8mb4")


_lock = threading.Lock()
_con = None


def _shared():
    """One reused connection for the dashboard (the class DB allows 5)."""
    global _con
    if _con is None:
        _con = connect()
    else:
        _con.ping(reconnect=True)
    return _con


# ---------------------------------------------------------------- reading
def to_mysql(sql: str) -> str:
    """SQLite-style SQL -> MySQL: `?` -> %s, literal % escaped, reserved `rank` quoted."""
    sql = sql.replace("%", "%%").replace("?", "%s")
    return re.sub(r"(?<![`\w])rank(?![`\w])", "`rank`", sql)


def read_sql(sql: str, params=()) -> pd.DataFrame:
    with _lock:
        con = _shared()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)   # pandas prefers SQLAlchemy; fine
            df = pd.read_sql_query(to_mysql(sql), con, params=tuple(params))
    return df.drop(columns=[ROW_ID], errors="ignore")


_files: dict[str, Path | None] = {}


def fetch_file(name: str) -> Path | None:
    """A file stored in app_files, saved once to a temp folder. None if not uploaded."""
    if name not in _files:
        with _lock:
            con = _shared()
            with con.cursor() as cur:
                cur.execute("SELECT content FROM app_files WHERE name = %s", (name,))
                row = cur.fetchone()
        if row is None:
            _files[name] = None
        else:
            p = Path(tempfile.gettempdir()) / "fpp_cloud" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(row[0])
            _files[name] = p
    return _files[name]


# ---------------------------------------------------------------- uploading
def _months(as_ofs) -> list[str]:
    return sorted({as_ofs} if isinstance(as_ofs, str) else set(as_ofs))


def plan(as_ofs, db_path=None) -> dict[str, tuple[str, tuple]]:
    """Which rows of each SQLite table go up for one or more briefs.

    Refuses if any brief is unapproved or its 12-month window is incomplete, or the DB is
    synthetic. Flights cover the union of the briefs' windows (contiguous months).
    """
    from . import db
    from .periods import window
    path = Path(db_path or config.DB_PATH)
    months = _months(as_ofs)
    if not months:
        raise ValueError("name at least one approved brief month (--as-of YYYY-MM)")
    have = set(db.loaded_periods(path))
    starts, ends = [], []
    for as_of in months:
        st = db.read_sql("SELECT status FROM brief_status WHERE as_of = ?", path, (as_of,))
        if st.empty or st["status"].iloc[0] != "approved":
            raise ValueError(f"brief {as_of} is not approved; a person approves before "
                             "anything is published (python -m fpp approve)")
        start, end = window(as_of, config.WINDOW_MONTHS)
        need = pd.period_range(start, end, freq="M").strftime("%Y-%m").tolist()
        if missing := [m for m in need if m not in have]:
            raise ValueError(f"brief {as_of} window is incomplete; missing {missing}")
        starts.append(start)
        ends.append(end)
    if db.read_sql("SELECT MAX(synthetic) s FROM load_log", path)["s"].iloc[0]:
        raise ValueError("this database holds synthetic data; only real BTS data goes to the cloud")
    span = (min(starts), max(ends))
    in_briefs = ("as_of IN (" + ", ".join("?" * len(months)) + ")", tuple(months))
    return {
        "flights": ("period BETWEEN ? AND ?", span),
        "load_log": ("period BETWEEN ? AND ?", span),
        "recommendations": ("1 = 1", ()),
        "cell_stats": in_briefs,
        "turn_stats": in_briefs,
        "run_log": in_briefs,
        "brief_status": ("1 = 1", ()),
    }


def _ddl(table: str, info: list[tuple]) -> str:
    """CREATE TABLE for MySQL from SQLite's PRAGMA table_info rows."""
    cols, pk = [], None
    for _, name, typ, _, _, is_pk in info:
        t = typ.upper()
        if "INT" in t:
            m = "BIGINT"
        elif "REAL" in t or "FLOA" in t or "DOUB" in t:
            m = "DOUBLE"
        else:
            m = "TEXT" if name in LONG_TEXT else "VARCHAR(255)"
        cols.append(f"`{name}` {m}" + (" NOT NULL" if is_pk else ""))
        if is_pk:
            pk = name
    if pk is None:
        cols.insert(0, f"`{ROW_ID}` BIGINT AUTO_INCREMENT")
        pk = ROW_ID
    return f"CREATE TABLE `{table}` ({', '.join(cols)}, PRIMARY KEY (`{pk}`))"


INDEXES = {"flights": ["period", "origin, dest"], "recommendations": ["as_of"],
           "cell_stats": ["as_of"], "turn_stats": ["as_of"], "run_log": ["as_of"]}


def upload(as_ofs, db_path=None, run=None) -> dict:
    """Replace the cloud copy with these approved briefs. Returns row counts per table."""
    parts = plan(as_ofs, db_path)
    src = sqlite3.connect(Path(db_path or config.DB_PATH))
    con = connect()
    counts = {}
    try:
        with con.cursor() as cur:
            for table, (where, params) in parts.items():
                t0 = time.time()
                info = src.execute(f"PRAGMA table_info({table})").fetchall()
                names = [r[1] for r in info]
                cur.execute(f"DROP TABLE IF EXISTS `{table}`")
                cur.execute(_ddl(table, info))
                for i, cols in enumerate(INDEXES.get(table, [])):
                    cur.execute(f"CREATE INDEX ix_{table}_{i} ON `{table}` ("
                                + ", ".join(f"`{c.strip()}`" for c in cols.split(",")) + ")")
                ins = (f"INSERT INTO `{table}` (" + ", ".join(f"`{n}`" for n in names)
                       + ") VALUES (" + ", ".join(["%s"] * len(names)) + ")")
                rows = src.execute(f"SELECT * FROM {table} WHERE {where}", params)
                n = 0
                while chunk := rows.fetchmany(config.CLOUD_INSERT_CHUNK):
                    cur.executemany(ins, chunk)
                    n += len(chunk)
                cur.execute(f"SELECT COUNT(*) FROM `{table}`")
                got = cur.fetchone()[0]
                want = src.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", params).fetchone()[0]
                counts[table] = got
                if run:
                    run.step(f"upload {table}", "OK" if got == want else "FAIL",
                             f"{got:,} rows in the cloud, {want:,} expected", time.time() - t0)
                if got != want:
                    raise RuntimeError(f"{table}: {got} rows in the cloud, expected {want}")

            cur.execute("DROP TABLE IF EXISTS `app_files`")
            cur.execute("CREATE TABLE `app_files` (`name` VARCHAR(255) NOT NULL, "
                        "`content` LONGBLOB, PRIMARY KEY (`name`))")
            for name, path in APP_FILES.items():
                if path.exists():
                    cur.execute("INSERT INTO `app_files` VALUES (%s, %s)", (name, path.read_bytes()))
                    if run:
                        run.step(f"upload {name}", "OK", f"{path.stat().st_size / 1e6:.1f} MB")
                elif run:
                    run.step(f"upload {name}", "WARN", f"{path} not found; that part of the "
                                                       "dashboard will be empty in the cloud")
    finally:
        con.close()
        src.close()
    return counts


def check(as_ofs, db_path=None) -> list[tuple[str, bool, str]]:
    """Compare the cloud copy with SQLite: each brief's lines and value, and flight counts."""
    from . import db
    from .periods import window
    q_local = lambda s, p=(): db.read_sql(s, db_path, p)        # noqa: E731
    out = []
    months = _months(as_ofs)
    sql = ("SELECT COUNT(*) n, ROUND(SUM(value_per_month_usd), 2) v FROM recommendations "
           "WHERE as_of = ? AND status = 'recommended'")
    for as_of in months:
        a, b = q_local(sql, (as_of,)).iloc[0], read_sql(sql, (as_of,)).iloc[0]
        out.append((f"{as_of} recommended lines and net value",
                    int(a.n) == int(b.n) and float(a.v) == float(b.v),
                    f"local {int(a.n)} lines ${float(a.v):,.2f}, "
                    f"cloud {int(b.n)} lines ${float(b.v):,.2f}"))
    sql = "SELECT period, COUNT(*) n FROM flights WHERE period BETWEEN ? AND ? GROUP BY period"
    w = (window(months[0], config.WINDOW_MONTHS)[0], window(months[-1], config.WINDOW_MONTHS)[1])
    a, b = q_local(sql, w), read_sql(sql, w)
    same = a.sort_values("period").reset_index(drop=True).equals(
        b.sort_values("period").reset_index(drop=True).astype(a.dtypes.to_dict()))
    out.append(("flights per month", same, f"{len(b)} months ({w[0]} to {w[1]}), "
                                           f"{int(b['n'].sum()):,} flights"))
    return out
