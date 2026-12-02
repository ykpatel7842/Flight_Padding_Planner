import pytest

from fpp import loader, synthetic


@pytest.fixture(scope="session")
def synth_db(tmp_path_factory):
    """15 months of synthetic data loaded into a temp DB (enough for one replay)."""
    root = tmp_path_factory.mktemp("synth")
    raw = root / "raw"
    synthetic.generate(raw, end="2026-08", months=15, seed=1)
    db_path = root / "test.db"
    loader.load_dir(raw, db_path, synthetic=True)
    return db_path, raw


@pytest.fixture(autouse=True)
def _runs_in_tmp(tmp_path, monkeypatch):
    """Keep test runs out of the real work/runs/ folder."""
    from fpp import config
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
