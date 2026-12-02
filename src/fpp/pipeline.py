"""Monthly refresh: Loader -> Analyst -> Planner <-> Reviewer -> brief."""

from __future__ import annotations

import shutil
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import analyst, checks, config, db, loader
from .periods import window
from .reviewer import plan_and_review
from .planner import rank
from .runlog import RunLog, sha256

REC_COLUMNS = ["as_of", "rec_id", "kind", "level", "origin", "dest", "bucket", "hours",
               "action", "change_min", "current_min", "proposed_min", "flights",
               "months_covered", "ontime_rate", "ontime_rate_after",
               "late_flights_avoided_per_month", "delay_min_avoided_per_month",
               "sched_min_added_per_month", "controllable_share",
               "delay_value_usd", "sched_cost_usd", "value_per_month_usd", "rank", "status", "review_round",
               "review_notes", "evidence"]


def _log(con, as_of, step, seconds, detail=""):
    con.execute("INSERT INTO run_log VALUES (?,?,?,?,?)",
                (as_of, step, round(seconds, 3), detail,
                 datetime.now().isoformat(timespec="seconds")))


def recommend(flights: pd.DataFrame, turns: pd.DataFrame, as_of: str,
              max_rounds: int = config.REVIEW_MAX_ROUNDS) -> pd.DataFrame:
    parts = [plan_and_review(flights, "block", max_rounds),
             plan_and_review(turns, "turn", max_rounds)]
    recs = pd.concat([p for p in parts if not p.empty], ignore_index=True)
    recs = rank(recs).assign(as_of=as_of)
    for c in REC_COLUMNS:
        if c not in recs:
            recs[c] = pd.NA
    return recs[REC_COLUMNS]


def run_month(as_of: str | None = None, db_path=None, load: bool = True,
              raw_dir: Path | None = None, synthetic: bool = False,
              out_dir: Path | None = None, top_n: int = 15,
              run: RunLog | None = None) -> dict:
    """Full monthly refresh. as_of defaults to the newest loaded month.

    The new brief is stored with status 'pending': the dashboard hides it by
    default until a person approves it (`python -m fpp approve`).
    """
    t0 = time.perf_counter()
    timings = {}
    if load:
        t = time.perf_counter()
        logs = loader.load_dir(raw_dir, db_path, synthetic=synthetic, only_new=True)
        timings["loader"] = (time.perf_counter() - t, f"{len(logs)} new month(s)")
        if run:
            run.step("load", "WARN" if any(l["warnings"] for l in logs) else "OK",
                     f"{len(logs)} new month(s) loaded from {raw_dir or config.RAW_DIR}"
                     + "".join(f"; {l['period']}: {l['warnings']}" for l in logs
                               if l["warnings"]), timings["loader"][0])
    periods = db.loaded_periods(db_path)
    if not periods:
        raise RuntimeError("no data loaded; put BTS files in data/raw/ first")
    as_of = as_of or periods[-1]

    t = time.perf_counter()
    a = analyst.run(as_of, db_path)
    timings["analyst"] = (time.perf_counter() - t, f"{len(a['flights']):,} flights")
    if run:
        start, _ = window(as_of, config.WINDOW_MONTHS)
        n_done = int(a["flights"]["completed"].sum())
        run.step("analyst", "OK",
                 f"window {start}..{as_of}: {len(a['flights']):,} flights ({n_done:,} "
                 f"completed), {len(a['cells']):,} route/time cells, "
                 f"{len(a['turns']):,} {config.HUB} turn pairs", timings["analyst"][0])

    t = time.perf_counter()
    recs = recommend(a["flights"], a["turns"], as_of)
    timings["planner+reviewer"] = (time.perf_counter() - t, f"{len(recs)} lines")
    if run:
        n = recs["status"].value_counts()
        run.step("planner+reviewer", "OK",
                 f"{len(recs)} lines: {int(n.get('recommended', 0))} recommended, "
                 f"{int(n.get('no change', 0))} no change, "
                 f"{int(n.get('not enough evidence', 0))} not enough evidence "
                 f"(rules: >= {config.REVIEW_MIN_MONTHS} months, >= "
                 f"{config.REVIEW_MIN_FLIGHTS} flights, <= {config.REVIEW_MAX_ROUNDS} rounds)",
                 timings["planner+reviewer"][0])

    with db.connect(db_path) as con:
        db.replace_rows(con, "recommendations", "as_of = ?", (as_of,), recs)
        total = time.perf_counter() - t0
        for step, (sec, detail) in timings.items():
            _log(con, as_of, step, sec, detail)
        _log(con, as_of, "total", total)
    db.set_brief_status(as_of, "pending", db_path, run_id=run.run_id if run else None)

    out_dir = Path(out_dir or config.output_dir_for(db_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    recs.to_csv(out_dir / f"recommendations_{as_of}.csv", index=False)
    brief = write_brief(recs, a, as_of, total, top_n, db_path)
    (out_dir / f"brief_{as_of}.md").write_text(brief, encoding="utf-8")
    if run:
        names = [f"recommendations_{as_of}.csv", f"brief_{as_of}.md"]
        for nm in names:
            shutil.copy2(out_dir / nm, run.dir / nm)
        run.step("write outputs", "OK", f"database tables recommendations, cell_stats, "
                 f"turn_stats, run_log updated for {as_of}; brief status set to PENDING "
                 "APPROVAL (hidden on the dashboard until a person approves)", files=names)
        t = time.perf_counter()
        v = checks.verify(as_of, db_path)
        run.write_json("verify.json", v)
        bad = [c for c in v["checks"] if c["status"] == "FAIL"]
        run.step("verify", "FAIL" if bad else "OK",
                 "; ".join(f"{c['check']} PASS ({c['checked']})" if c["status"] == "PASS"
                           else f"{c['check']} FAIL ({c['n_failures']}): {c['failures'][0]}"
                           for c in v["checks"]),
                 time.perf_counter() - t, files=["verify.json"])
    return {"as_of": as_of, "recs": recs, "seconds": total, "brief": brief}


def approve(as_of: str, by: str, db_path=None, run_dir: Path | None = None,
            note: str = "", reject: bool = False) -> None:
    """Record a person's decision on a brief. Only a human-confirmed action
    should call this (see CLAUDE.md): agents never approve on their own."""
    if not by or not by.strip():
        raise ValueError("approve/reject needs --by <name of the person deciding>")
    if as_of not in set(db.read_sql("SELECT DISTINCT as_of FROM recommendations",
                                    db_path)["as_of"]):
        raise ValueError(f"no brief for {as_of}")
    status = "rejected" if reject else "approved"
    if run_dir is None:          # e.g. the dashboard's Approve button: find the run that built it
        st = db.brief_status(db_path)
        rid = st.loc[st["as_of"] == as_of, "run_id"].dropna()
        if len(rid) and (config.RUNS_DIR / rid.iloc[0] / "run_log.md").exists():
            run_dir = config.RUNS_DIR / rid.iloc[0]
    db.set_brief_status(as_of, status, db_path, decided_by=by.strip(), note=note or None)
    if run_dir:
        run = RunLog.open(Path(run_dir))
        run.step("approval", "WARN" if reject else "OK",
                 f"{status.upper()} by {by.strip()}" + (f" - {note}" if note else ""))
        run.finish("REJECTED - brief stays hidden on the dashboard" if reject
                   else "APPROVED - brief is live on the dashboard")


def db_is_synthetic(db_path=None) -> bool | None:
    """True/False for a DB holding synthetic/real loads, None if nothing is loaded yet."""
    kinds = set(db.read_sql("SELECT DISTINCT synthetic FROM load_log", db_path)["synthetic"])
    return None if not kinds else bool(max(kinds))


def _file_info(path: Path) -> dict:
    return {"name": path.name, "path": str(path), "bytes": path.stat().st_size,
            "sha256": sha256(path)}


def _run_label(path: Path) -> str:
    """Run folder label: 'refresh_2026-09' for a BTS monthly file (its long name
    is cut off in the folder name otherwise), else 'refresh_<file name>'."""
    import re
    m = re.search(r"On_Time_Reporting.*?_(\d{4})_(\d{1,2})$", path.stem)
    if m:
        return f"refresh_{m.group(1)}-{int(m.group(2)):02d}"
    return f"refresh_{path.stem}"


def ingest(path: Path, db_path=None, synthetic: bool | None = None,
           raw_dir: Path | None = None, out_dir: Path | None = None,
           retrain: bool = False, runs_dir: Path | None = None,
           command: str | None = None, label: str | None = None) -> dict:
    """Load one new monthly BTS file, then build that month's brief: one workflow run.

    Every step is logged to a new folder in work/runs/ (see runlog.py). The file is
    checked and loaded from wherever it sits; only after a clean load is it filed
    into raw_dir, so a bad upload never lands in the folder that `run`/`load` read
    later. The file's bytes are hashed before and after to show it was not edited.
    Synthetic-ness defaults to whatever the DB holds, and the Loader still refuses
    to mix the two. On any failure the run log ends with STOPPED and the error is
    re-raised; nothing after the failing step runs.
    """
    path = Path(path)
    if synthetic is None:
        synthetic = bool(db_is_synthetic(db_path))
    run = RunLog.start(label or _run_label(path), command or f"fpp ingest {path}",
                       db_path, runs_dir, synthetic)
    try:
        if not path.exists():
            raise loader.LoadError(f"{path}: file not found")
        if path.suffix.lower() not in (".zip", ".csv"):
            raise loader.LoadError(f"{path.name}: expected a BTS .zip or .csv file")
        before = _file_info(path)
        run.write_json("input.json", {"before": before})
        run.step("input", "OK", f"{path.name}, {before['bytes'] / 1e6:,.1f} MB, sha256 "
                 f"{before['sha256'][:16]}...", files=["input.json"])

        raw_dir = Path(raw_dir or (config.SYNTHETIC_DIR if synthetic else config.RAW_DIR))
        t0 = time.perf_counter()
        rejected = run.dir / "rejected_rows.csv"
        log = loader.load_file(path, db_path, synthetic=synthetic, rejected_out=rejected)
        run.write_json("load.json", log)
        files = ["load.json"] + (["rejected_rows.csv"] if rejected.exists() else [])
        run.step("load", "WARN" if log["warnings"] else "OK",
                 f"{log['period']}: {log['rows_in_file']:,} rows in file, "
                 f"{log['rows_carrier']:,} {config.CARRIER}, {log['rows_loaded']:,} "
                 f"{config.CARRIER} x {config.HUB} loaded, {log['rows_rejected']:,} rejected; "
                 f"{config.HUB} on-time {log['hub_ontime_pct']}%"
                 + (f". Warnings: {log['warnings']}" if log["warnings"] else ""),
                 time.perf_counter() - t0, files=files)

        raw_dir.mkdir(parents=True, exist_ok=True)
        kept = raw_dir / path.name
        if path.resolve() != kept.resolve():
            path.replace(kept)
            run.step("file raw input", "OK", f"moved into {raw_dir} (read-only from here on)")

        res = run_month(log["period"], db_path, load=False, out_dir=out_dir, run=run)
        after = _file_info(kept)
        same = after["sha256"] == before["sha256"]
        run.write_json("input.json", {"before": before, "after": after, "unchanged": same})
        run.step("raw file unchanged", "OK" if same else "FAIL",
                 "sha256 identical before and after the run" if same
                 else "raw file bytes changed during the run", files=["input.json"])
        out = {"log": log, "as_of": res["as_of"], "file": kept, "recs": res["recs"],
               "seconds": time.perf_counter() - t0, "retrained": False, "run_dir": run.dir}
        if retrain:
            from . import predictor
            t = time.perf_counter()
            predictor.train(db_path, model_path=predictor.model_path_for(db_path))
            out["retrained"] = True
            run.step("retrain models", "OK", "plan-ahead and day-of models retrained",
                     time.perf_counter() - t)
        run.step("awaiting approval", "INFO",
                 f"brief {res['as_of']} is PENDING. A person approves with: python -m fpp "
                 f"approve {res['as_of']} --by <name> --run \"{run.dir}\"")
        return out
    except Exception as e:
        run.step("stopped", "FAIL", f"{type(e).__name__}: {e}")
        run.finish("STOPPED", "The run stopped at the step above. Nothing after it ran. "
                   "If the Loader refused the file, the database was not changed.")
        try:
            e.run_dir = run.dir
        except AttributeError:
            pass
        raise


refresh = ingest     # the workflow's name for it (`fpp refresh FILE`)


def _usd(x: float) -> str:
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def write_brief(recs, a, as_of, seconds, top_n, db_path=None) -> str:
    flights = a["flights"]
    done = flights[flights["completed"]]
    passed = recs[recs["status"] == "recommended"]
    fixes = passed[passed["action"] != "trim block"].head(top_n)
    trims = passed[passed["action"] == "trim block"].head(top_n)
    ok = pd.concat([fixes, trims])
    weak = recs[recs["status"] == "not enough evidence"]
    synth = db.read_sql("SELECT MAX(synthetic) s FROM load_log", db_path)["s"].iloc[0]
    lines = [f"# Schedule padding brief - {config.CARRIER} at {config.HUB}, as of {as_of}", ""]
    if synth:
        lines += ["> **SYNTHETIC DATA** - numbers are for testing the pipeline only.", ""]
    lines += [
        f"- Window: trailing {config.WINDOW_MONTHS} months, {len(flights):,} flights "
        f"({len(done):,} completed), on-time {1 - done['late'].mean():.1%}",
        f"- Recommendations: {int((recs['status'] == 'recommended').sum())} passed review, "
        f"{len(weak)} marked not enough evidence",
        f"- Run time: {seconds:.1f} s (target < 15 min)",
        f"- Value at ${config.COST_PER_MINUTE}/min (A4A 2025 aircraft operating cost)",
        f"- Tables below show the top {top_n} of each kind; the full ranked list is in "
        f"recommendations_{as_of}.csv and the dashboard",
    ]
    head = ["| # | Change | Where | Min | Flights | On-time now -> after | "
            "Delay min avoided/mo | Delay $/mo | Sched. min $/mo | Net $/mo |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for title, part in (("## Add time (delay fixes)", fixes),
                        ("## Remove excess padding", trims)):
        lines += ["", title, ""]
        if part.empty:
            lines.append("None this month.")
            continue
        lines += head
        for _, r in part.iterrows():
            hrs = "" if r["level"] == "route_hour" else f" [hours {r['hours']}]"
            where = (f"{r['origin']}-{r['dest']} {r['bucket']}{hrs}" if r["kind"] == "block"
                     else f"{config.HUB} turns, departures {r['bucket']}{hrs}")
            after = ("" if pd.isna(r["ontime_rate_after"])
                     else f" -> {r['ontime_rate_after']:.0%}")
            lines.append(
                f"| {int(r['rank'])} | {r['action']} | {where} ({r['level']}) | "
                f"{r['change_min']:+.0f} | {r['flights']:,} | {r['ontime_rate']:.0%}{after} | "
                f"{r['delay_min_avoided_per_month']:,.0f} | {_usd(r['delay_value_usd'])} | "
                f"{_usd(-r['sched_cost_usd'])} | {_usd(r['value_per_month_usd'])} |")
    if not weak.empty:
        lines += ["", "## Not enough evidence", ""]
        lines += [f"- `{r['rec_id']}`: {r['review_notes']}" for _, r in weak.iterrows()]
    lines += ["", "## Evidence", ""]
    for _, r in ok.iterrows():
        lines.append(f"{int(r['rank'])}. `{r['rec_id']}` - {r['evidence']}")
    lines += ["", "Delay causes are as reported by the airline. Net $ = (delay minutes "
              "avoided - scheduled minutes added) x cost per minute; it counts every "
              "added scheduled minute as aircraft cost. A change is only recommended if it "
              "pays for itself (net >= 0); lines are ranked by net value, highest first.",
              "Source: BTS Reporting Carrier On-Time Performance (TranStats)."]
    return "\n".join(lines) + "\n"
