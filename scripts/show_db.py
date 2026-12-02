"""Show what one month's run put into the SQLite database (for the presentation).

    python scripts/show_db.py 2026-09
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fpp import db  # noqa: E402

month = sys.argv[1] if len(sys.argv) > 1 else "2026-09"
print(f"\n== load_log: what the Loader stored for {month} ==")
print(db.read_sql("SELECT period, rows_in_file, rows_carrier, rows_loaded, rows_rejected, "
                  "ROUND(hub_ontime_pct, 1) AS dfw_ontime_pct FROM load_log WHERE period = ?",
                  params=(month,)).to_string(index=False))
print(f"\n== flights table: rows for {month} ==")
print(db.read_sql("SELECT COUNT(*) AS flights FROM flights WHERE period = ?",
                  params=(month,)).to_string(index=False))
print(f"\n== recommendations: lines in the {month} brief, by status ==")
print(db.read_sql("SELECT status, COUNT(*) AS lines FROM recommendations WHERE as_of = ? "
                  "GROUP BY status", params=(month,)).to_string(index=False))
print(f"\n== recommended changes, ranked by net value ==")
print(db.read_sql("SELECT rank, rec_id, action, current_min, proposed_min, flights, "
                  "ROUND(value_per_month_usd) AS net_usd_per_month FROM recommendations "
                  "WHERE as_of = ? AND status = 'recommended' ORDER BY rank",
                  params=(month,)).to_string(index=False))
print(f"\n== brief_status: sign-off ==")
print(db.read_sql("SELECT as_of, status, decided_by, decided_at, run_id FROM brief_status "
                  "WHERE as_of = ?", params=(month,)).to_string(index=False))
