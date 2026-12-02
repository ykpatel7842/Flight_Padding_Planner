"""Command line: python -m fpp <command> (run from the project root with src on PYTHONPATH,
or after `pip install -e .`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import analyst, config, downloader, evaluate, loader, pipeline, synthetic


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="fpp", description="Airline Schedule Padding Planner")
    p.add_argument("--db", default=None, help=f"SQLite path (default {config.DB_PATH})")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("synth", help="write synthetic BTS-format monthly files")
    s.add_argument("--out", default=str(config.SYNTHETIC_DIR))
    s.add_argument("--end", default="2026-08")
    s.add_argument("--months", type=int, default=config.HISTORY_MONTHS)
    s.add_argument("--zip", action="store_true")

    s = sub.add_parser("broken", help="write deliberately broken synthetic files for testing")
    s.add_argument("--out", default=str(config.ROOT / "data" / "test_files"))
    s.add_argument("--month", default="2026-09")

    s = sub.add_parser("fetch", help="download BTS monthly zips into data/raw/")
    s.add_argument("--start", help="YYYY-MM")
    s.add_argument("--end", help="YYYY-MM (default = start)")
    s.add_argument("--latest", action="store_true", help="newest month BTS has posted")
    s.add_argument("--raw-dir", default=str(config.RAW_DIR))

    s = sub.add_parser("load", help="Loader: load every monthly file in a folder")
    s.add_argument("--raw-dir", default=str(config.RAW_DIR))
    s.add_argument("--synthetic", action="store_true", help="mark loads as synthetic")
    s.add_argument("--only-new", action="store_true")

    s = sub.add_parser("analyze", help="Analyst only")
    s.add_argument("--as-of", required=True)

    s = sub.add_parser("run", help="monthly refresh: load new files, analyze, plan, review, brief")
    s.add_argument("--as-of", default=None, help="YYYY-MM (default newest loaded)")
    s.add_argument("--raw-dir", default=str(config.RAW_DIR))
    s.add_argument("--synthetic", action="store_true")
    s.add_argument("--no-load", action="store_true")
    s.add_argument("--fetch", action="store_true",
                   help="first download the newest posted month from BTS")

    for name in ("refresh", "ingest"):
        s = sub.add_parser(name, help="one workflow run: load a BTS file (or fetch one), "
                                      "build its brief, verify, log to work/runs/")
        s.add_argument("file", nargs="?", help="BTS monthly .zip or .csv")
        s.add_argument("--month", help="YYYY-MM to download from BTS instead of giving a file")
        s.add_argument("--retrain", action="store_true",
                       help="also retrain the forecast models")
        s.add_argument("--label", default=None,
                       help="run folder label (default refresh_YYYY-MM for a BTS file)")

    s = sub.add_parser("verify", help="independent checks of a brief's figures")
    s.add_argument("--as-of", default=None, help="brief month (default newest)")
    for name in ("approve", "reject"):
        s = sub.add_parser(name, help=(
            "a person approves a brief (dashboard then shows it by default)"
            if name == "approve" else
            "a person rejects a brief (it stays hidden on the dashboard)"))
        s.add_argument("as_of", help="brief month YYYY-MM")
        s.add_argument("--by", required=True, help="name of the person deciding")
        s.add_argument("--run", default=None, help="run folder to record the decision in")
        s.add_argument("--note", default="")
    sub.add_parser("status", help="approval status of every brief")
    s = sub.add_parser("runlog", help="append a step to a run folder's log (used by agents)")
    s.add_argument("run_dir")
    s.add_argument("step")
    s.add_argument("status", choices=["OK", "WARN", "FAIL", "SKIP", "INFO"])
    s.add_argument("detail", nargs="?", default="")
    s.add_argument("--file", action="append", default=[],
                   help="file in the run folder this step produced (repeatable)")

    sub.add_parser("replay", help="replay accuracy vs last-month-worst-10 baseline")
    sub.add_parser("simulate", help="simulated value on the last 6 months")
    s = sub.add_parser("train", help="train delay-prediction models (dashboard Predict tab)")
    s.add_argument("--model", default=None, help="output path (default data/models/...)")
    s = sub.add_parser("forecast", help="next-month late-arrival outlook per route x hour")
    s.add_argument("--month", default=None, help="YYYY-MM (default month after newest loaded)")
    s.add_argument("--top", type=int, default=20)
    s = sub.add_parser("export", help="write analysis-ready CSVs + Excel + data dictionary")
    s.add_argument("--as-of", default=None, help="brief month (default newest)")
    s.add_argument("--out", default=None, help=f"folder (default {config.OUTPUT_DIR})")
    s.add_argument("--no-excel", action="store_true")

    s = sub.add_parser("cloud-upload", help="copy APPROVED briefs and the flights behind them "
                                            "to the class MySQL database (cloud bonus)")
    s.add_argument("--as-of", required=True, nargs="+",
                   help="one or more approved brief months YYYY-MM (replaces the cloud copy)")

    a = p.parse_args(argv)
    try:
        return _dispatch(p, a)
    except (ValueError, RuntimeError, loader.LoadError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def _dispatch(p, a) -> int:
    if a.cmd == "synth":
        paths = synthetic.generate(Path(a.out), a.end, a.months, zip_files=a.zip)
        print(f"wrote {len(paths)} files to {a.out}")
    elif a.cmd == "broken":
        for kind, path in synthetic.make_broken(Path(a.out), a.month).items():
            print(f"{path}\n    {synthetic.BROKEN_KINDS[kind]}")
    elif a.cmd == "fetch":
        if a.latest:
            path = downloader.fetch_latest(Path(a.raw_dir))
            print(path or "no month found in the last 6 months")
        elif a.start:
            for path in downloader.fetch_range(a.start, a.end or a.start, Path(a.raw_dir)):
                print(path)
        else:
            p.error("fetch needs --start or --latest")
    elif a.cmd == "load":
        for log in loader.load_dir(Path(a.raw_dir), a.db, a.synthetic, a.only_new):
            print(f"{log['period']}: {log['rows_in_file']:,} rows in file, "
                  f"{log['rows_carrier']:,} {config.CARRIER}, {log['rows_loaded']:,} loaded"
                  + (f"  WARN: {log['warnings']}" if log["warnings"] else ""))
    elif a.cmd == "analyze":
        res = analyst.run(a.as_of, a.db)
        print(f"{len(res['flights']):,} flights, {len(res['cells'])} cells, "
              f"{len(res['turns']):,} hub turns")
    elif a.cmd == "run":
        from .runlog import RunLog
        run = RunLog.start("run" + (f"_{a.as_of}" if a.as_of else ""),
                           "fpp " + " ".join(sys.argv[1:]), a.db,
                           synthetic=pipeline.db_is_synthetic(a.db) if not a.synthetic else True)
        try:
            if a.fetch:
                got = downloader.fetch_latest(Path(a.raw_dir))
                run.step("fetch", "OK" if got else "WARN", f"newest posted month: {got}")
            res = pipeline.run_month(a.as_of, a.db, load=not a.no_load,
                                     raw_dir=Path(a.raw_dir), synthetic=a.synthetic, run=run)
        except Exception as e:
            run.step("stopped", "FAIL", f"{type(e).__name__}: {e}")
            run.finish("STOPPED")
            raise
        print(res["brief"])
        print(f"run log: {run.dir}\nbrief {res['as_of']} is PENDING approval: "
              f"python -m fpp approve {res['as_of']} --by <name> --run \"{run.dir}\"")
    elif a.cmd in ("refresh", "ingest"):
        if a.month:
            path = downloader.fetch(a.month)
            if path is None:
                raise RuntimeError(f"BTS has not posted {a.month} yet")
        elif a.file:
            path = Path(a.file)
        else:
            p.error(f"{a.cmd} needs a file or --month")
        try:
            res = pipeline.ingest(path, a.db, retrain=a.retrain, label=a.label,
                                  command="fpp " + " ".join(sys.argv[1:]))
        except Exception as e:
            if getattr(e, "run_dir", None):
                print(f"run log: {e.run_dir}", file=sys.stderr)
            raise
        log = res["log"]
        print(f"{log['period']}: {log['rows_loaded']:,} {config.CARRIER} x {config.HUB} flights "
              f"loaded ({log['rows_rejected']:,} rejected), brief built in "
              f"{res['seconds']:.0f}s -> "
              f"{(config.output_dir_for(a.db) / ('brief_' + res['as_of'] + '.md')).relative_to(config.ROOT).as_posix()}"
              + (f"\nWARN: {log['warnings']}" if log["warnings"] else "")
              + ("\n(models retrained)" if res["retrained"] else ""))
        v = json.loads((res["run_dir"] / "verify.json").read_text(encoding="utf-8"))
        print(f"verify: {v['status']} ("
              + ", ".join(f"{c['check']} {c['status']}" for c in v["checks"]) + ")")
        print(f"run log: {res['run_dir']}")
        print(f"brief {res['as_of']} is PENDING approval (hidden on the dashboard until "
              f"a person approves)")
    elif a.cmd == "verify":
        from . import checks
        v = checks.verify(a.as_of, a.db)
        for c in v["checks"]:
            print(f"{c['status']:4}  {c['check']:<10} {c['checked']:>8,} checked"
                  + (f"  {c['n_failures']} failure(s): {c['failures'][:3]}"
                     if c["n_failures"] else ""))
        print(f"overall: {v['status']} for brief {v['as_of']}")
        return 0 if v["status"] == "PASS" else 2
    elif a.cmd in ("approve", "reject"):
        pipeline.approve(a.as_of, a.by, a.db, run_dir=a.run, note=a.note,
                         reject=a.cmd == "reject")
        print(f"brief {a.as_of} {'approved' if a.cmd == 'approve' else 'rejected'} by {a.by}")
    elif a.cmd == "status":
        from . import db
        recs = db.read_sql("SELECT DISTINCT as_of FROM recommendations", a.db)
        st = recs.merge(db.brief_status(a.db), on="as_of", how="left").sort_values("as_of")
        st["status"] = st["status"].fillna("no sign-off record")
        print(st.fillna("").to_string(index=False))
    elif a.cmd == "runlog":
        from .runlog import RunLog
        RunLog.open(Path(a.run_dir)).step(a.step, a.status, a.detail, files=a.file)
    elif a.cmd == "replay":
        df = evaluate.replay(a.db)
        print(df.to_string(index=False))
        print(f"\nmean hit rate: model {df['model_hit_rate'].mean():.1%}, "
              f"baseline {df['baseline_hit_rate'].mean():.1%}")
    elif a.cmd == "simulate":
        print(json.dumps(evaluate.simulated_value(a.db), indent=2))
    elif a.cmd == "train":
        from . import predictor
        b = predictor.train(a.db, model_path=Path(a.model) if a.model else None)
        print(json.dumps(b["metrics"], indent=2, default=float))
    elif a.cmd == "forecast":
        from . import predictor
        path = predictor.model_path_for(a.db)
        if not path.exists():
            raise RuntimeError(f"no model at {path}; run `python -m fpp train` first")
        f = predictor.forecast(predictor.load(path), a.month)
        cols = ["route", "dep_hour", "p_late", "per_month", "expected_late_flights"]
        print(f"Outlook for {f['period']} (plan-ahead model, schedule facts only)")
        print(f["cells"][cols].head(a.top).to_string(index=False, float_format="%.2f"))
    elif a.cmd == "export":
        from . import export
        folder = export.export(a.as_of, a.db, Path(a.out) if a.out else None,
                               excel=not a.no_excel)
        print(f"wrote {folder}")
        for f in sorted(folder.iterdir()):
            print(f"  {f.name}")
    elif a.cmd == "cloud-upload":
        from . import cloud
        from .runlog import RunLog
        months = sorted(set(a.as_of))
        cloud.plan(months, a.db)                        # refuse before creating a run folder
        cloud.settings()                                # fail early if .env is incomplete
        label = months[0] if len(months) == 1 else f"{months[0]}_to_{months[-1]}"
        run = RunLog.start(f"cloud-upload_{label}", "fpp " + " ".join(sys.argv[1:]), a.db,
                           synthetic=False)
        run.step("approved briefs", "OK", f"briefs {', '.join(months)} are approved; copying them "
                                          "to the class MySQL database (connection details in "
                                          ".env, not logged)")
        try:
            counts = cloud.upload(months, a.db, run)
            results = cloud.check(months, a.db)
        except Exception as e:
            run.step("stopped", "FAIL", f"{type(e).__name__}: {e}")
            run.finish("STOPPED")
            raise
        for name, ok, detail in results:
            run.step(f"check {name}", "OK" if ok else "FAIL", detail)
        ok = all(r[1] for r in results)
        run.finish("UPLOADED - cloud copy matches SQLite" if ok else "UPLOADED WITH MISMATCHES")
        for t, n in counts.items():
            print(f"{t:16} {n:>10,} rows")
        for name, good, detail in results:
            print(f"{'PASS' if good else 'FAIL'}  {name}: {detail}")
        print(f"run log: {run.dir}")
        return 0 if ok else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
