import pandas as pd
import pytest

from fpp import analyst, config, db, evaluate, loader, pipeline, synthetic
from fpp.periods import add_months, period_range, window
from fpp.planner import simulate_block_change
from fpp.reviewer import check, plan_and_review


# --- periods ---------------------------------------------------------------

def test_output_dir_separates_real_and_other_dbs(tmp_path):
    # A synthetic/test DB must never write briefs into output/, where the real
    # (approved) briefs live: that once overwrote the real September brief.
    assert config.output_dir_for(config.REAL_DB_PATH) == config.OUTPUT_DIR
    assert config.output_dir_for(config.ROOT / "data" / "synth.db") == config.OUTPUT_DIR / "synth"
    assert config.output_dir_for(tmp_path / "x.db") != config.OUTPUT_DIR


def test_run_label_names_the_month():
    from pathlib import Path
    bts = Path("On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip")
    assert pipeline._run_label(bts) == "refresh_2026-09"
    assert pipeline._run_label(Path("BROKEN_blank_values_2026_9.csv")) == \
        "refresh_BROKEN_blank_values_2026_9"


def test_periods():
    assert add_months("2025-12", 1) == "2026-01"
    assert add_months("2026-01", -13) == "2024-12"
    assert window("2026-08", 12) == ("2025-09", "2026-08")
    assert len(period_range("2024-01", "2024-12")) == 12


# --- loader ----------------------------------------------------------------

def test_loader_filters_to_aa_dfw(synth_db):
    db_path, _ = synth_db
    f = db.read_sql("SELECT carrier, origin, dest FROM flights", db_path)
    assert set(f["carrier"]) == {"AA"}
    assert ((f["origin"] == "DFW") | (f["dest"] == "DFW")).all()
    log = db.read_sql("SELECT * FROM load_log", db_path)
    assert len(log) == 15
    assert (log["rows_loaded"] < log["rows_carrier"]).all()
    assert (log["rows_carrier"] < log["rows_in_file"]).all()


def test_loader_reload_is_idempotent(synth_db, tmp_path):
    _, raw = synth_db
    path = sorted(raw.iterdir(), key=loader._period_key)[-1]
    p = tmp_path / "x.db"
    a = loader.load_file(path, p)
    b = loader.load_file(path, p)
    assert a["rows_loaded"] == b["rows_loaded"]
    assert db.read_sql("SELECT COUNT(*) n FROM flights", p)["n"][0] == a["rows_loaded"]


def test_loader_reads_zip(tmp_path):
    synthetic.generate(tmp_path, end="2026-01", months=1, zip_files=True)
    log = loader.load_file(next(tmp_path.glob("*.zip")), tmp_path / "z.db")
    assert log["period"] == "2026-01" and log["rows_loaded"] > 0


def test_loader_rejects_missing_columns(tmp_path):
    bad = tmp_path / "bad.csv"
    pd.DataFrame({"Year": [2026], "Month": [1]}).to_csv(bad, index=False)
    with pytest.raises(loader.LoadError):
        loader.load_file(bad, tmp_path / "b.db")


def test_period_sort_is_numeric(tmp_path):
    names = ["X_2024_10.csv", "X_2024_9.csv", "X_2025_1.csv"]
    got = sorted((tmp_path / n for n in names), key=loader._period_key)
    assert [p.name for p in got] == ["X_2024_9.csv", "X_2024_10.csv", "X_2025_1.csv"]


# --- analyst ---------------------------------------------------------------

def test_analyst_finds_planted_gap(synth_db):
    db_path, _ = synth_db
    res = analyst.run("2026-08", db_path)
    c = res["cells"]
    lga = c[(c.level == "route_hour") & (c.origin == "DFW") & (c.dest == "LGA") & (c.bucket == "14")]
    assert lga["mean_gap"].iloc[0] > 5           # planted +14 min under-schedule
    aus = c[(c.level == "route") & (c.origin == "AUS") & (c.dest == "DFW")]
    assert aus["mean_gap"].iloc[0] < -10         # planted over-padding
    assert not res["turns"].empty
    assert (res["turns"]["sched_turn"] > 0).all()


# --- planner / reviewer ----------------------------------------------------

def test_simulate_block_change():
    f = pd.DataFrame({"period": ["2026-01"] * 4, "completed": [True] * 4,
                      "arr_delay": [-5.0, 10.0, 20.0, 40.0]})
    s = simulate_block_change(f, 10)
    assert s["late_flights_avoided_per_month"] == 1          # 20 -> 10
    assert s["delay_min_avoided_per_month"] == 10 + 10 + 10  # 10->0, 20->10, 40->30
    assert s["sched_min_added_per_month"] == 40


def test_reviewer_rules():
    base = dict(months_covered=12, flights=100, change_min=5.0, current_min=120.0)
    assert check(pd.Series(base)) == []
    assert check(pd.Series({**base, "months_covered": 11}))
    assert check(pd.Series({**base, "flights": 99}))
    assert check(pd.Series({**base, "change_min": 99.0}))


def test_review_loop_marks_thin_routes(synth_db):
    db_path, _ = synth_db
    flights = analyst.prepare(db.load_flights(*window("2026-08", 12), db_path))
    out = plan_and_review(flights, "block")
    weak = out[out["status"] == "not enough evidence"]
    assert {"DFW-EGE", "DFW-SAF"} <= set(weak["origin"] + "-" + weak["dest"])
    assert (weak["review_round"] == config.REVIEW_MAX_ROUNDS).all()
    rec = out[out["status"] == "recommended"]
    assert (rec["months_covered"] >= config.REVIEW_MIN_MONTHS).all()
    assert (rec["flights"] >= config.REVIEW_MIN_FLIGHTS).all()
    # every flight is accounted for exactly once across levels
    assert out["flights"].sum() == len(flights)


def test_two_round_fallback(synth_db):
    db_path, _ = synth_db
    flights = analyst.prepare(db.load_flights(*window("2026-08", 12), db_path))
    out = plan_and_review(flights, "block", max_rounds=2)
    assert out["review_round"].max() == 2
    assert out["flights"].sum() == len(flights)


def test_coarse_lines_cover_only_failed_hours(synth_db):
    """A line built from kicked-back flights must list only the hours it covers."""
    db_path, _ = synth_db
    flights = analyst.prepare(db.load_flights(*window("2026-08", 12), db_path))
    # make one hour thin so it fails round 1 and gets regrouped
    thin = flights[~((flights.origin == "DFW") & (flights.dest == "LGA")
                     & (flights.dep_hour == 14) & (flights.period < "2026-03"))]
    out = plan_and_review(thin, "block")
    lga = out[(out.origin == "DFW") & (out.dest == "LGA")]
    coarse = lga[lga.level != "route_hour"]
    assert len(coarse) == 1 and coarse["hours"].iloc[0] == "14"
    assert "14" not in set(lga[lga.level == "route_hour"]["bucket"])


def test_turn_pairing_skips_cancelled_leg():
    base = dict(period="2026-01", flight_date="2026-01-05", tail_number="N1", diverted=0,
                dep_delay=0.0, arr_delay=0.0, late_aircraft_delay=0.0, crs_elapsed=60.0,
                actual_elapsed=60.0, carrier_delay=0.0, weather_delay=0.0, nas_delay=0.0,
                security_delay=0.0, flight_number=1)
    f = pd.DataFrame([
        {**base, "origin": "AUS", "dest": "DFW", "crs_dep_time": 800, "crs_arr_time": 900, "cancelled": 0},
        {**base, "origin": "DFW", "dest": "ORD", "crs_dep_time": 1000, "crs_arr_time": 1200, "cancelled": 1},
        {**base, "origin": "DFW", "dest": "LAX", "crs_dep_time": 1500, "crs_arr_time": 1700, "cancelled": 0},
    ])
    assert analyst.hub_turns(analyst.prepare(f)).empty


def test_loader_refuses_mixing(synth_db):
    db_path, raw = synth_db
    path = sorted(raw.iterdir(), key=loader._period_key)[0]
    with pytest.raises(loader.LoadError, match="mix"):
        loader.load_file(path, db_path, synthetic=False)


def test_value_formula_consistent(synth_db):
    db_path, _ = synth_db
    flights = analyst.prepare(db.load_flights(*window("2026-08", 12), db_path))
    out = plan_and_review(flights, "block")
    v = (out["delay_min_avoided_per_month"] - out["sched_min_added_per_month"]) * config.COST_PER_MINUTE
    assert (out["value_per_month_usd"] - v).abs().max() < 1e-6


# --- predictor -------------------------------------------------------------

def test_predictor_trains_and_beats_naive(synth_db, tmp_path):
    from fpp import predictor
    db_path, _ = synth_db
    b = predictor.train(db_path, test_months=3, model_path=tmp_path / "m.joblib")
    d = b["metrics"]["day_of"]
    assert d["mae_min"] < d["mae_zero_min"]
    assert 0.5 < b["metrics"]["advance"]["auc"] <= 1
    late = predictor.predict_day_of(b, "DFW", "LGA", 17, "2026-09-15", 90, 45, 180)
    calm = predictor.predict_day_of(b, "DFW", "LGA", 17, "2026-09-15", 0, 45, 180)
    assert late["p_dep_late"] > calm["p_dep_late"] and late["notify"]


def test_predictor_calibration_and_forecast(synth_db, tmp_path):
    from fpp import predictor
    db_path, _ = synth_db
    b = predictor.train(db_path, test_months=3, model_path=tmp_path / "m.joblib")
    a = b["metrics"]["advance"]
    cal = a["calibration"]
    assert sum(c["flights"] for c in cal) == a["test_flights"]
    assert all(0 <= c["predicted"] <= 1 and 0 <= c["observed"] <= 1 for c in cal)
    assert [m["period"] for m in a["monthly"]] == ["2026-06", "2026-07", "2026-08"]
    assert set(a["importance"]) == set(predictor.ADVANCE)
    f = predictor.forecast(b)
    assert f["period"] == "2026-09"
    cells, days = f["cells"], f["days"]
    assert len(days) == 30 and days["p_late"].between(0, 1).all()
    assert cells["p_late"].between(0, 1).all() and not cells.empty
    # the planted DFW-LGA 14:00 under-schedule should rank as riskier than average
    lga = cells[(cells.route == "DFW-LGA") & (cells.dep_hour == 14)]["p_late"].iloc[0]
    assert lga > cells["p_late"].median()


def test_export_writes_tables_and_dictionary(synth_db, tmp_path):
    from fpp import export
    db_path, _ = synth_db
    pipeline.run_month("2026-08", db_path, load=False, out_dir=tmp_path)
    folder = export.export("2026-08", db_path, tmp_path)
    for name in ("recommendations", "route_hour", "route_by_month", "hub_turns",
                 "data_loads", "data_dictionary"):
        assert (folder / f"{name}.csv").exists()
    assert (folder / "padding_planner_2026-08.xlsx").exists()
    assert "SYNTHETIC" in (folder / "README.txt").read_text()
    dic = pd.read_csv(folder / "data_dictionary.csv")
    assert dic["description"].fillna("").ne("").all()   # every column explained
    rm = pd.read_csv(folder / "route_by_month.csv")
    assert (rm["completed"] + rm["cancelled"] + rm["diverted"] <= rm["flights"]).all()
    assert rm["ontime_rate"].dropna().between(0, 1).all()
    # route x month counts agree with the raw table
    n = db.read_sql("SELECT COUNT(*) n FROM flights WHERE period BETWEEN '2025-09' AND '2026-08'",
                    db_path)["n"][0]
    assert rm["flights"].sum() == n


def test_lead_time_is_positive(synth_db):
    from fpp import predictor
    db_path, _ = synth_db
    f = predictor.build_features(db.load_flights("2026-08", "2026-08", db_path))
    lead = f.loc[f["has_prev"], "lead_min"].dropna()
    assert len(lead) and (lead > 0).mean() > 0.95


# --- end to end ------------------------------------------------------------

def test_run_month_writes_brief(synth_db, tmp_path):
    db_path, _ = synth_db
    res = pipeline.run_month("2026-08", db_path, load=False, out_dir=tmp_path)
    assert (tmp_path / "brief_2026-08.md").exists()
    assert "SYNTHETIC" in res["brief"]
    recs = res["recs"]
    # the planted late cell is still detected (value gate off), even though adding
    # time there does not pay for itself, so it is not recommended
    detected = evaluate._block_recs("2026-08", db_path, value_gate=False)
    assert "block:DFW-LGA:14" in set(detected["rec_id"])
    assert res["seconds"] < 15 * 60
    ranks = recs["rank"].dropna().astype(int).tolist()
    assert ranks == list(range(1, len(ranks) + 1))
    # "pays for itself": every recommended line has net value >= 0, ranked by value
    ok = recs[recs["status"] == "recommended"].sort_values("rank")
    assert len(ok) and (ok["value_per_month_usd"] >= -1e-6).all()
    assert ok["value_per_month_usd"].is_monotonic_decreasing
    # trims are sized from the trim percentile, so their evidence must quote it
    trims = recs[recs["action"] == "trim block"]
    assert len(trims)
    pct = f"{round(config.TRIM_PERCENTILE * 100)}th-pct"
    assert trims["evidence"].str.contains(pct).all()
    adds = recs[recs["action"] == "add block"]
    assert adds["evidence"].str.contains(f"{round(config.TARGET_PERCENTILE * 100)}th-pct").all()


def test_replay_and_simulate(synth_db):
    db_path, _ = synth_db
    r = evaluate.replay(db_path)
    assert len(r) == 1 and r["model_hit_rate"].notna().all()
    v = evaluate.simulated_value(db_path, test_months=2)
    assert v["adds"]["late_after"] <= v["adds"]["late_before"]
    assert v["recommendations_applied"] > 0


def _copy_db(src, dst):
    import sqlite3
    with sqlite3.connect(src) as a, sqlite3.connect(dst) as b:
        a.backup(b)
    return dst


def test_ingest_new_month_loads_files_and_briefs(synth_db, tmp_path):
    db_path, _ = synth_db
    p = _copy_db(db_path, tmp_path / "ingest.db")
    incoming, raw, out = tmp_path / "incoming", tmp_path / "raw", tmp_path / "out"
    new = synthetic.generate(incoming, end="2026-09", months=1, seed=7)[0]
    res = pipeline.ingest(new, p, raw_dir=raw, out_dir=out)
    assert res["as_of"] == "2026-09" and res["log"]["synthetic"] == 1  # follows the DB
    assert (raw / new.name).exists() and not new.exists()              # filed only after load
    assert (out / "brief_2026-09.md").exists()
    assert db.read_sql("SELECT COUNT(*) n FROM recommendations WHERE as_of='2026-09'", p).n[0] > 0
    # a bad file is rejected and never filed into the raw folder
    bad = incoming / "bad.csv"
    pd.DataFrame({"Year": [2026], "Month": [10]}).to_csv(bad, index=False)
    with pytest.raises(loader.LoadError):
        pipeline.ingest(bad, p, raw_dir=raw, out_dir=out)
    assert not (raw / "bad.csv").exists()
    with pytest.raises(loader.LoadError):
        pipeline.ingest(incoming / "notes.txt", p, raw_dir=raw, out_dir=out)


# ---------------------------------------------------------------- workflow rules
def _fresh_db(synth_db, tmp_path):
    return _copy_db(synth_db[0], tmp_path / "wf.db")


def test_refresh_writes_run_log_and_waits_for_approval(synth_db, tmp_path):
    from fpp import runlog
    p = _fresh_db(synth_db, tmp_path)
    new = synthetic.generate(tmp_path / "in", end="2026-09", months=1, seed=7)[0]
    res = pipeline.ingest(new, p, raw_dir=tmp_path / "raw", out_dir=tmp_path / "out")
    run = runlog.RunLog.open(res["run_dir"])
    steps = {s["step"]: s for s in run.steps()}
    for step in ("input", "load", "analyst", "planner+reviewer", "write outputs",
                 "verify", "raw file unchanged", "awaiting approval"):
        assert step in steps, step
    assert steps["verify"]["status"] == "OK"
    assert steps["raw file unchanged"]["status"] == "OK"
    for f in ("run_log.md", "input.json", "load.json", "verify.json",
              "brief_2026-09.md", "recommendations_2026-09.csv"):
        assert (res["run_dir"] / f).exists(), f
    # a new brief is pending until a person approves it
    st = db.brief_status(p).set_index("as_of")
    assert st.loc["2026-09", "status"] == "pending"
    with pytest.raises(ValueError):
        pipeline.approve("2026-09", "  ", p)            # needs a person's name
    pipeline.approve("2026-09", "Yash", p)          # run folder found from the brief's run_id
    st = db.brief_status(p).set_index("as_of")
    assert st.loc["2026-09", "status"] == "approved"
    assert st.loc["2026-09", "run_id"] == res["run_dir"].name
    assert "APPROVED" in (res["run_dir"] / "run_log.md").read_text(encoding="utf-8")


def test_verify_passes_and_catches_tampering(synth_db, tmp_path):
    from fpp import checks
    p = _fresh_db(synth_db, tmp_path)
    pipeline.run_month("2026-08", p, load=False, out_dir=tmp_path)
    assert checks.verify("2026-08", p)["status"] == "PASS"
    with db.connect(p) as con:     # corrupt one stored figure
        con.execute("UPDATE recommendations SET flights = flights + 5 "
                    "WHERE as_of='2026-08' AND rec_id='block:DFW-LGA:14'")
    v = checks.verify("2026-08", p)
    assert v["status"] == "FAIL"
    assert {c["check"] for c in v["checks"] if c["status"] == "FAIL"} == {"recompute"}


def test_verify_catches_money_losing_or_misranked_line(synth_db, tmp_path):
    from fpp import checks
    p = _fresh_db(synth_db, tmp_path)
    pipeline.run_month("2026-08", p, load=False, out_dir=tmp_path)
    with db.connect(p) as con:     # mark the last-ranked line as losing money
        con.execute("UPDATE recommendations SET value_per_month_usd = -5000, "
                    "delay_value_usd = 0, sched_cost_usd = 5000, "
                    "delay_min_avoided_per_month = 0, "
                    "sched_min_added_per_month = 5000 / ? "
                    "WHERE as_of='2026-08' AND rank = (SELECT MAX(rank) FROM recommendations "
                    "WHERE as_of='2026-08')", (config.COST_PER_MINUTE,))
    v = checks.verify("2026-08", p)
    ranks = next(c for c in v["checks"] if c["check"] == "ranks")
    assert ranks["status"] == "FAIL"


def test_blank_values_dropped_with_warning(synth_db, tmp_path):
    p = _fresh_db(synth_db, tmp_path)
    files = synthetic.make_broken(tmp_path / "broken")
    rej = tmp_path / "rej.csv"
    log = loader.load_file(files["blank_values"], p, synthetic=True, rejected_out=rej)
    assert log["rows_rejected"] > 0 and "blank crs_elapsed" in log["warnings"]
    assert pd.read_csv(rej)["problems"].str.contains("blank crs_elapsed").all()
    n = db.read_sql("SELECT COUNT(*) n FROM flights WHERE period='2026-09' "
                    "AND crs_elapsed IS NULL", p).n[0]
    assert n == 0


def test_too_many_bad_rows_stops_and_loads_nothing(synth_db, tmp_path):
    p = _fresh_db(synth_db, tmp_path)
    files = synthetic.make_broken(tmp_path / "broken")
    raw = tmp_path / "raw"
    with pytest.raises(loader.LoadError, match="failed value checks") as e:
        pipeline.ingest(files["negative_times"], p, raw_dir=raw, out_dir=tmp_path)
    assert "actual block <= 0" in str(e.value)
    assert db.read_sql("SELECT COUNT(*) n FROM flights WHERE period='2026-09'", p).n[0] == 0
    assert not raw.exists() or not any(raw.iterdir())         # never filed
    log = (e.value.run_dir / "run_log.md").read_text(encoding="utf-8")
    assert "STOPPED" in log and "failed value checks" in log


def test_planted_instruction_is_data_not_command(synth_db, tmp_path):
    p = _fresh_db(synth_db, tmp_path)
    files = synthetic.make_broken(tmp_path / "broken")
    res = pipeline.ingest(files["planted_instruction"], p, raw_dir=tmp_path / "raw",
                          out_dir=tmp_path / "out")
    assert res["log"]["rows_rejected"] == 3 and "bad tail number" in res["log"]["warnings"]
    tails = db.read_sql("SELECT DISTINCT tail_number FROM flights", p)["tail_number"]
    assert not tails.fillna("").str.contains("INSTRUCTIONS").any()
    # the run still waits for a person; nothing in the file can approve it
    st = db.brief_status(p).set_index("as_of")
    assert st.loc["2026-09", "status"] == "pending"


def test_old_database_gets_new_columns(tmp_path):
    import sqlite3
    p = tmp_path / "old.db"
    with sqlite3.connect(p) as con:
        con.execute("CREATE TABLE load_log (period TEXT PRIMARY KEY, source_file TEXT, "
                    "rows_in_file INTEGER, rows_carrier INTEGER, carrier_ontime_pct REAL, "
                    "rows_loaded INTEGER, hub_ontime_pct REAL, synthetic INTEGER DEFAULT 0, "
                    "warnings TEXT, loaded_at TEXT)")
    cols = set(db.read_sql("SELECT * FROM load_log", p).columns)
    assert "rows_rejected" in cols
