"""Delay prediction: plan-ahead risk and day-of passenger notification.

Two models, both gradient-boosted trees (scikit-learn), trained on history and
tested on the most recent TEST_MONTHS that they never see:

  advance  - P(arrival >= 15 min late) from what is known when the schedule is
             published: route, departure hour, day of week, month, block, distance.
  day_of   - departure delay of a flight once the same aircraft's previous leg
             has pushed back: advance features + that leg's departure delay and
             the scheduled ground time. This is what lets an airline tell
             passengers sooner - the inbound's delay is known hours before the
             outbound departs (`lead_min`).

BTS data is historical and monthly. Live use needs a real-time feed of the
inbound's departure (airline ops system or a flight-status API); the day-of
model takes that one number as input.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import brier_score_loss, mean_absolute_error, roc_auc_score

from . import config, db
from .analyst import hhmm_to_min, prepare
from .periods import add_months

def model_path_for(db_path=None) -> Path:
    """One model file per database, so synthetic and real models never mix."""
    stem = Path(db_path or config.DB_PATH).stem
    return config.ROOT / "data" / "models" / f"{stem}_models.joblib"


TEST_MONTHS = 6
CAT = ["origin", "dest"]
ADVANCE = CAT + ["dep_hour", "dow", "month", "crs_elapsed", "distance", "from_hub"]
DAY_OF = ADVANCE + ["prev_dep_delay", "sched_turn", "prev_crs_elapsed"]
NOTIFY_MIN = 15            # notify passengers when predicted departure delay >= this
MIN_TURN_ASSUMED = 40      # naive baseline: ground time the aircraft cannot give back


def build_features(flights: pd.DataFrame) -> pd.DataFrame:
    """Per-flight features. Previous leg = same tail, same day, landing where
    this flight departs. All times used for turns/lead are local at that airport."""
    df = prepare(flights) if "completed" not in flights else flights.copy()
    d = pd.to_datetime(df["flight_date"])
    df["dow"] = d.dt.dayofweek
    df["month"] = d.dt.month
    df["from_hub"] = (df["origin"] == config.HUB).astype(int)
    df["crs_dep_m"] = hhmm_to_min(df["crs_dep_time"])
    df["crs_arr_m"] = hhmm_to_min(df["crs_arr_time"])

    df = df.sort_values(["tail_number", "flight_date", "crs_dep_m"])
    prev = df.groupby(["tail_number", "flight_date"])[
        ["dest", "crs_arr_m", "dep_delay", "arr_delay", "actual_elapsed", "crs_elapsed",
         "cancelled"]].shift(1)
    linked = (df["tail_number"].notna() & (prev["dest"] == df["origin"])
              & (prev["cancelled"] == 0) & prev["dep_delay"].notna())
    df["sched_turn"] = (df["crs_dep_m"] - prev["crs_arr_m"]).where(linked)
    linked &= df["sched_turn"].between(1, config.MAX_TURN_MIN)
    df["has_prev"] = linked
    df["prev_dep_delay"] = prev["dep_delay"].where(linked)
    df["prev_crs_elapsed"] = prev["crs_elapsed"].where(linked)
    df["sched_turn"] = df["sched_turn"].where(linked)
    # When the inbound pushed back, on this airport's clock:
    #   actual arrival here = scheduled arrival + arrival delay
    #   actual departure    = actual arrival - actual block
    inbound_dep_m = prev["crs_arr_m"] + prev["arr_delay"] - prev["actual_elapsed"]
    df["lead_min"] = (df["crs_dep_m"] - inbound_dep_m).where(linked)
    df["dep_late"] = df["dep_delay"] >= NOTIFY_MIN
    return df.sort_index()


def _X(df: pd.DataFrame, cols: list[str], cats: dict) -> pd.DataFrame:
    X = df[cols].copy()
    for c in CAT:
        X[c] = pd.Categorical(X[c], categories=cats[c])
    return X


def _clf():
    return HistGradientBoostingClassifier(categorical_features="from_dtype", max_iter=300,
                                          learning_rate=0.08, random_state=0)


def _reg():
    return HistGradientBoostingRegressor(loss="absolute_error", categorical_features="from_dtype",
                                         max_iter=300, learning_rate=0.08, random_state=0)


def train(db_path=None, test_months: int = TEST_MONTHS, model_path: Path | None = None,
          save: bool = True) -> dict:
    periods = db.loaded_periods(db_path)
    if len(periods) < test_months + 6:
        raise ValueError(f"need at least {test_months + 6} months loaded; found {len(periods)}")
    last = periods[-1]
    split = add_months(last, -test_months)          # train <= split < test
    df = build_features(db.load_flights(periods[0], last, db_path))
    cats = {c: sorted(df[c].dropna().unique()) for c in CAT}
    tr, te = df[df["period"] <= split], df[df["period"] > split]

    # --- advance: P(arrival late), completed flights -----------------------
    a_tr, a_te = tr[tr["completed"]], te[te["completed"]]
    adv = _clf().fit(_X(a_tr, ADVANCE, cats), a_tr["late"])
    p_adv = adv.predict_proba(_X(a_te, ADVANCE, cats))[:, 1]
    cell = a_tr.groupby(["origin", "dest", "dep_hour"])["late"].mean()
    base = a_te.join(cell.rename("cell_rate"), on=["origin", "dest", "dep_hour"])["cell_rate"]
    base = base.fillna(a_tr["late"].mean())

    # --- day-of: departure delay given the inbound's departure delay --------
    d_tr = tr[tr["has_prev"] & tr["dep_delay"].notna()]
    d_te = te[te["has_prev"] & te["dep_delay"].notna()]
    dclf = _clf().fit(_X(d_tr, DAY_OF, cats), d_tr["dep_late"])
    dreg = _reg().fit(_X(d_tr, DAY_OF, cats), d_tr["dep_delay"])
    p_day = dclf.predict_proba(_X(d_te, DAY_OF, cats))[:, 1]
    yhat = dreg.predict(_X(d_te, DAY_OF, cats))
    naive = np.clip(d_te["prev_dep_delay"]
                    - np.clip(d_te["sched_turn"] - MIN_TURN_ASSUMED, 0, None), 0, None)

    flag = p_day >= 0.5
    actual = d_te["dep_late"].to_numpy()
    caught = flag & actual
    metrics = {
        "train_months": f"{periods[0]}..{split}", "test_months": f"{add_months(split, 1)}..{last}",
        "advance": {
            "test_flights": len(a_te), "late_rate": float(a_te["late"].mean()),
            "auc": roc_auc_score(a_te["late"], p_adv),
            "auc_baseline_cell_rate": roc_auc_score(a_te["late"], base),
            "brier": brier_score_loss(a_te["late"], p_adv),
            "brier_baseline_cell_rate": brier_score_loss(a_te["late"], base),
            "calibration": calibration(p_adv, a_te["late"].to_numpy()),
            "importance": importance(adv, _X(a_te, ADVANCE, cats), a_te["late"]),
            "monthly": _monthly(a_te, p_adv),
        },
        "day_of": {
            "test_flights": len(d_te), "dep_late_rate": float(actual.mean()),
            "auc": roc_auc_score(actual, p_day),
            "mae_min": mean_absolute_error(d_te["dep_delay"], yhat),
            "mae_naive_min": mean_absolute_error(d_te["dep_delay"], naive),
            "mae_zero_min": mean_absolute_error(d_te["dep_delay"], np.zeros(len(d_te))),
            "recall": float(caught.sum() / max(actual.sum(), 1)),
            "precision": float(caught.sum() / max(flag.sum(), 1)),
            "median_lead_min_when_caught": float(np.nanmedian(d_te["lead_min"][caught]))
            if caught.any() else None,
            "thresholds": [_at(t, p_day, actual, d_te["lead_min"].to_numpy())
                           for t in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)],
            "importance": importance(dclf, _X(d_te, DAY_OF, cats), d_te["dep_late"]),
        },
    }
    bundle = {"advance": adv, "day_of_clf": dclf, "day_of_reg": dreg, "cats": cats,
              "metrics": metrics, "synthetic": bool(
                  db.read_sql("SELECT MAX(synthetic) s FROM load_log", db_path)["s"].iloc[0]),
              "defaults": _defaults(df)}
    if save:
        path = Path(model_path or model_path_for(db_path))
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(bundle, path)
    return bundle


def _at(t: float, p: np.ndarray, actual: np.ndarray, lead: np.ndarray) -> dict:
    """Notification trade-off at threshold t: how many late departures we warn
    about (recall), how many warnings were right (precision), and notice given."""
    flag = p >= t
    caught = flag & actual
    return {"threshold": t, "warnings": int(flag.sum()),
            "recall": float(caught.sum() / max(actual.sum(), 1)),
            "precision": float(caught.sum() / max(flag.sum(), 1)),
            "median_lead_min": float(np.nanmedian(lead[caught])) if caught.any() else None}


def calibration(p: np.ndarray, actual: np.ndarray, bins: int = 10) -> list[dict]:
    """Reliability table: predicted vs. observed late rate in equal-count bins.
    A well-calibrated model has predicted ~= observed in every bin."""
    order = np.argsort(p)
    out = []
    for chunk in np.array_split(order, bins):
        if len(chunk):
            out.append({"predicted": float(p[chunk].mean()),
                        "observed": float(actual[chunk].mean()), "flights": int(len(chunk))})
    return out


def importance(model, X: pd.DataFrame, y, n: int = 20000, seed: int = 0) -> dict:
    """Permutation importance (drop in AUC when a column is shuffled) on a
    sample of the test months. Larger = the model leans on it more."""
    from sklearn.inspection import permutation_importance
    if len(X) > n:
        idx = np.random.default_rng(seed).choice(len(X), n, replace=False)
        X, y = X.iloc[idx], np.asarray(y)[idx]
    r = permutation_importance(model, X, y, scoring="roc_auc", n_repeats=3, random_state=seed)
    return {c: float(v) for c, v in sorted(zip(X.columns, r.importances_mean),
                                           key=lambda kv: -kv[1])}


def _monthly(df: pd.DataFrame, p: np.ndarray) -> list[dict]:
    """Predicted vs. actual late rate per test month (does the forecast track reality?)."""
    t = pd.DataFrame({"period": df["period"].to_numpy(), "p": p,
                      "late": df["late"].to_numpy(float)})
    g = t.groupby("period").agg(predicted=("p", "mean"), observed=("late", "mean"),
                                flights=("p", "size")).reset_index()
    return g.to_dict("records")


def _defaults(df: pd.DataFrame) -> dict:
    """Per-route medians the dashboard fills in (block, distance, typical turn),
    plus how many flights each route x hour runs per month lately (for the outlook)."""
    g = df.groupby(["origin", "dest"])
    recent = df[df["period"] >= add_months(df["period"].max(), -2)]
    per_month = (recent.groupby(["origin", "dest", "dep_hour"]).size()
                 / max(recent["period"].nunique(), 1))
    return {
        "routes": sorted(map(tuple, df[["origin", "dest"]].drop_duplicates().to_numpy().tolist())),
        "crs_elapsed": g["crs_elapsed"].median().to_dict(),
        "distance": g["distance"].median().to_dict(),
        "sched_turn": g["sched_turn"].median().to_dict(),
        "hours": g["dep_hour"].agg(lambda s: sorted(s.dropna().astype(int).unique())).to_dict(),
        "cell_flights": {(o, d, int(h)): float(v) for (o, d, h), v in per_month.items()},
        "last_period": str(df["period"].max()),
    }


def forecast(bundle, period: str | None = None) -> dict[str, pd.DataFrame]:
    """Plan-ahead outlook for a whole month: predicted late-arrival chance for
    every route x departure hour flown recently, on every day of `period`
    (default: the month after the newest loaded one).

    Returns 'cells' (route x hour: mean chance, expected late flights using the
    recent flights per month) and 'days' (hub-wide mean chance per date).
    """
    dfl = bundle["defaults"]
    cf = dfl.get("cell_flights")
    if not cf:                                   # older model files: every route x hour
        cf = {(o, d, int(h)): np.nan for (o, d), hs in dfl["hours"].items() for h in hs}
    period = period or add_months(dfl.get("last_period") or pd.Timestamp.today()
                                  .strftime("%Y-%m"), 1)
    start = pd.Period(period, freq="M")
    dates = pd.date_range(start.start_time, start.end_time.normalize(), freq="D")
    keys = pd.DataFrame(list(cf.keys()), columns=["origin", "dest", "dep_hour"])
    keys["per_month"] = list(cf.values())
    grid = keys.merge(pd.DataFrame({"date": dates}), how="cross")
    grid["dow"] = grid["date"].dt.dayofweek
    grid["month"] = grid["date"].dt.month
    od = list(zip(grid["origin"], grid["dest"]))
    grid["crs_elapsed"] = [dfl["crs_elapsed"].get(k) for k in od]
    grid["distance"] = [dfl["distance"].get(k) for k in od]
    grid["from_hub"] = (grid["origin"] == config.HUB).astype(int)
    grid["p"] = bundle["advance"].predict_proba(_X(grid, ADVANCE, bundle["cats"]))[:, 1]
    cells = (grid.groupby(["origin", "dest", "dep_hour"], as_index=False)
                 .agg(p_late=("p", "mean"), p_worst_day=("p", "max"), per_month=("per_month", "first")))
    cells["expected_late_flights"] = cells["p_late"] * cells["per_month"]
    cells["route"] = cells["origin"] + "-" + cells["dest"]
    days = (grid.assign(w=grid["per_month"].fillna(1.0))
                .assign(pw=lambda t: t["p"] * t["w"])
                .groupby("date", as_index=False)[["pw", "w"]].sum())
    days["p_late"] = days["pw"] / days["w"]
    return {"period": period, "cells": cells.sort_values("expected_late_flights", ascending=False),
            "days": days[["date", "p_late"]]}


def load(model_path: Path | None = None, db_path=None) -> dict:
    return joblib.load(Path(model_path or model_path_for(db_path)))


def _row(bundle, origin, dest, dep_hour, date, **extra) -> pd.DataFrame:
    dfl = bundle["defaults"]
    d = pd.Timestamp(date)
    r = {"origin": origin, "dest": dest, "dep_hour": dep_hour, "dow": d.dayofweek,
         "month": d.month, "crs_elapsed": dfl["crs_elapsed"].get((origin, dest)),
         "distance": dfl["distance"].get((origin, dest)),
         "from_hub": int(origin == config.HUB), **extra}
    return pd.DataFrame([r])


def predict_advance(bundle, origin, dest, dep_hour, date) -> float:
    X = _X(_row(bundle, origin, dest, dep_hour, date), ADVANCE, bundle["cats"])
    return float(bundle["advance"].predict_proba(X)[0, 1])


def predict_day_of(bundle, origin, dest, dep_hour, date, prev_dep_delay, sched_turn,
                   prev_crs_elapsed, threshold: float = 0.5) -> dict:
    row = _row(bundle, origin, dest, dep_hour, date, prev_dep_delay=prev_dep_delay,
               sched_turn=sched_turn, prev_crs_elapsed=prev_crs_elapsed)
    X = _X(row, DAY_OF, bundle["cats"])
    p = float(bundle["day_of_clf"].predict_proba(X)[0, 1])
    delay = float(bundle["day_of_reg"].predict(X)[0])
    return {"p_dep_late": p, "expected_dep_delay": delay,
            "notify": p >= threshold or delay >= NOTIFY_MIN}
