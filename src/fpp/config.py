"""Project-wide settings. Change thresholds here, not inside the agents."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"            # BTS monthly zips (fetched or hand-downloaded)
SYNTHETIC_DIR = ROOT / "data" / "synthetic"
# Real data DB by default. Set FPP_DB (e.g. data/synth.db) to use another,
# e.g. to point the dashboard at synthetic data.
DB_PATH = Path(os.environ.get("FPP_DB", ROOT / "data" / "fpp.db"))
OUTPUT_DIR = ROOT / "output"
REAL_DB_PATH = ROOT / "data" / "fpp.db"


def output_dir_for(db_path=None) -> Path:
    """Where briefs/CSVs for a DB go: output/ for the real DB, output/<db name>/
    for any other (e.g. output/synth/), so synthetic runs never overwrite real briefs."""
    p = Path(db_path or DB_PATH).resolve()
    return OUTPUT_DIR if p == REAL_DB_PATH.resolve() else OUTPUT_DIR / p.stem
# One folder per workflow run: step log, input hash, outputs, checks, approval.
RUNS_DIR = Path(os.environ.get("FPP_RUNS_DIR", ROOT / "work" / "runs"))

# Cloud bonus. The workflow and the local dashboard always use SQLite. The hosted
# dashboard reads a read-only copy of one approved brief from the class MySQL database
# when FPP_DB_BACKEND=mysql (set in Streamlit Secrets with DB_HOST, DB_PORT, DB_USER,
# DB_PASSWORD, DB_NAME; locally those come from the git-ignored .env).
DB_BACKEND = os.environ.get("FPP_DB_BACKEND", "sqlite").strip().lower()
ENV_FILE = ROOT / ".env"
CLOUD_INSERT_CHUNK = 5000     # rows per INSERT when copying tables up

# Loader value checks. Rows failing any check are dropped, counted and saved to
# the run folder; if more than this share of a month's AA x DFW rows fail, the
# whole file is refused (nothing is loaded) so a broken file can't skew a brief.
MAX_BAD_ROW_SHARE = 0.01
MAX_BLOCK_MIN = 24 * 60       # a scheduled/actual block above this is not a real flight

# Scope
CARRIER = "AA"
HUB = "DFW"

# Analysis window: trailing months used for each monthly brief
WINDOW_MONTHS = 12
HISTORY_MONTHS = 36

# BTS definition: on time = arrives < 15 min after scheduled (gate arrival)
ON_TIME_THRESHOLD_MIN = 15

# Block-time target: schedule so this share of flights fit inside the block
TARGET_PERCENTILE = 0.70
MIN_ADJUSTMENT_MIN = 3        # ignore recommended changes smaller than this
MAX_ADD_MIN = 30              # cap any single recommended change
# Trimming is riskier than adding, so only trim down to a high percentile and
# only where the cell is already reliably on time.
TRIM_PERCENTILE = 0.90
TRIM_MIN_ONTIME = 0.85
# An addition (block or turn buffer) must absorb at least this share of the
# minutes it adds as avoided delay, or it isn't worth the aircraft time.
# 1.0 = "pays for itself": the delay minutes a change removes must at least equal
# the scheduled minutes it adds, so no recommended line has a negative net value.
# Decided 1 Dec 2026 (decisions.md): at 0.25, out-of-sample net was -$1.26M over
# 6 months; at 1.0 it was +$974k (Mar 2026 recs on Apr-Sep 2026 flights).
MIN_PAD_UTILIZATION = 1.0

# Turnaround analysis at the hub
SHORT_TURN_MIN = 60           # scheduled ground time considered "tight"
MAX_TURN_MIN = 240            # longer gaps are layovers, not turns
TURN_BUFFER_PERCENTILE = 0.70 # of late-aircraft minutes on propagated turns
TURN_MIN_PROPAGATION = 0.40   # share of late inbounds that make the outbound late
TURN_MAX_BUFFER = 15          # cap on added ground time at a bank

# Reviewer evidence rules (starting values from the proposal; tune in testing)
REVIEW_MIN_MONTHS = 12
REVIEW_MIN_FLIGHTS = 100
REVIEW_MAX_ROUNDS = 3         # proposal fallback: drop to 2 if scope must shrink

# Economics: 2025 average direct aircraft operating cost per block minute
# (A4A "U.S. Passenger Carrier Delay Costs", from DOT Form 41 data). Cite only.
COST_PER_MINUTE = 98.41

# Delay cause columns (BTS definitions). Controllable = a schedule change helps.
CAUSE_COLUMNS = {
    "carrier_delay": "Air carrier",
    "weather_delay": "Extreme weather",
    "nas_delay": "National Aviation System",
    "security_delay": "Security",
    "late_aircraft_delay": "Late-arriving aircraft",
}
CONTROLLABLE_CAUSES = ["carrier_delay", "late_aircraft_delay"]

# Planner aggregation levels, finest first. The Reviewer kicks a line back to
# the next level when it lacks evidence.
DAYPARTS = {
    "early": range(0, 9),     # 00:00-08:59 local departure
    "midday": range(9, 14),
    "afternoon": range(14, 18),
    "evening": range(18, 24),
}
