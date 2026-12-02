"""Fetch BTS monthly files automatically from the TranStats PREZIP folder.

Each month of the Reporting Carrier On-Time Performance table is posted as one
zip (~25-30 MB, all carriers, all columns incl. Tail_Number and
Flight_Number_Reporting_Airline) at a stable URL. Files are saved to data/raw/
and the Loader reads them from there. If BTS changes the URL, download by hand
from the TranStats Download page into data/raw/ - the Loader does not care how
the file got there.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from pathlib import Path

from . import config
from .periods import add_months, period_range

BASE_URL = "https://transtats.bts.gov/PREZIP/"
NAME = "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{y}_{m}.zip"
HEADERS = {"User-Agent": "fpp-schedule-padding-planner/0.1 (class project)"}


def url_for(period: str) -> str:
    y, m = map(int, period.split("-"))
    return BASE_URL + NAME.format(y=y, m=m)


def fetch(period: str, raw_dir: Path | None = None, overwrite: bool = False,
          timeout: int = 300) -> Path | None:
    """Download one month. Returns the path, or None if BTS hasn't posted it yet."""
    raw_dir = Path(raw_dir or config.RAW_DIR)
    raw_dir.mkdir(parents=True, exist_ok=True)
    y, m = map(int, period.split("-"))
    dest = raw_dir / NAME.format(y=y, m=m)
    if dest.exists() and not overwrite:
        return dest
    req = urllib.request.Request(url_for(period), headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            tmp = dest.with_suffix(".part")
            with open(tmp, "wb") as fh:
                while chunk := resp.read(1 << 20):
                    fh.write(chunk)
        tmp.replace(dest)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None          # not released yet (BTS posts ~2 months late)
        raise
    return dest


def fetch_range(start: str, end: str, raw_dir: Path | None = None) -> list[Path]:
    return [p for p in (fetch(per, raw_dir) for per in period_range(start, end)) if p]


def fetch_latest(raw_dir: Path | None = None, look_back: int = 6,
                 today: str | None = None) -> Path | None:
    """Newest month BTS has posted, checking back from `today` (YYYY-MM)."""
    from datetime import date
    cur = today or date.today().strftime("%Y-%m")
    for i in range(1, look_back + 1):
        p = fetch(add_months(cur, -i), raw_dir)
        if p:
            return p
    return None
