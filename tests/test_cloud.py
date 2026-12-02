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
