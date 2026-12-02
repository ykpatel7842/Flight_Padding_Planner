"""Cloud bonus rules. None of these tests connects to the class database."""
import shutil

import pytest

from fpp import cloud, config, db


def test_sql_translation_for_mysql():
    sql = "SELECT * FROM recommendations WHERE as_of = ? ORDER BY rank IS NULL, rank"
    assert cloud.to_mysql(sql) == ("SELECT * FROM recommendations WHERE as_of = %s "
                                   "ORDER BY `rank` IS NULL, `rank`")
    assert cloud.to_mysql("SELECT 100 % 7, ranks FROM t") == "SELECT 100 %% 7, ranks FROM t"


def test_explicit_sqlite_path_never_goes_to_the_cloud(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_BACKEND", "mysql")
    assert db.cloud_mode() is True
    assert db.cloud_mode(tmp_path / "x.db") is False      # the workflow passes paths: SQLite
    monkeypatch.setattr(config, "DB_BACKEND", "sqlite")
    assert db.cloud_mode() is False


def test_upload_refuses_unapproved_then_synthetic_brief(synth_db, tmp_path):
    # A person approves before anything is published, and synthetic data never goes up.
    path = tmp_path / "copy.db"
    shutil.copyfile(synth_db[0], path)
    as_of = db.loaded_periods(path)[-1]
    with pytest.raises(ValueError, match="not approved"):
        cloud.plan(as_of, path)
    db.set_brief_status(as_of, "approved", path, decided_by="test")
    with pytest.raises(ValueError, match="synthetic"):
        cloud.plan(as_of, path)


def test_mysql_tables_get_a_primary_key():
    info = [(0, "as_of", "TEXT", 0, None, 0), (1, "evidence", "TEXT", 0, None, 0),
            (2, "rank", "INTEGER", 0, None, 0), (3, "v", "REAL", 0, None, 0)]
    ddl = cloud._ddl("recommendations", info)
    assert "PRIMARY KEY (`_row_id`)" in ddl and "`evidence` TEXT" in ddl
    assert "`rank` BIGINT" in ddl and "`v` DOUBLE" in ddl
    keyed = cloud._ddl("load_log", [(0, "period", "TEXT", 0, None, 1)])
    assert "PRIMARY KEY (`period`)" in keyed and "_row_id" not in keyed


def test_upload_plan_covers_every_named_brief(tmp_path):
    # Several briefs go up together: every one must be approved, and the flights cover
    # the union of their 12-month windows.
    path = tmp_path / "real.db"
    months = [f"{y}-{m:02d}" for y, m in [(2025, 8), (2025, 9), (2025, 10), (2025, 11),
                                          (2025, 12)] + [(2026, m) for m in range(1, 10)]]
    with db.connect(path) as con:
        for p in months:
            con.execute("INSERT INTO load_log (period, synthetic) VALUES (?, 0)", (p,))
    for as_of in ["2026-07", "2026-08"]:
        db.set_brief_status(as_of, "approved", path, decided_by="test")
    with pytest.raises(ValueError, match="2026-09 is not approved"):
        cloud.plan(["2026-07", "2026-09"], path)
    db.set_brief_status("2026-09", "approved", path, decided_by="test")
    parts = cloud.plan(["2026-09", "2026-07", "2026-08"], path)
    assert parts["flights"][1] == ("2025-08", "2026-09")
    assert parts["cell_stats"][1] == ("2026-07", "2026-08", "2026-09")
    db.set_brief_status("2026-06", "approved", path, decided_by="test")
    with pytest.raises(ValueError, match="incomplete"):
        cloud.plan(["2026-06", "2026-07"], path)        # 2025-07 was never loaded
