"""Per-run log folder: work/runs/<YYYY-MM-DD_HHMMSS>_<label>/.

Every workflow run (CLI `refresh`/`ingest`/`run`, the dashboard's Load button,
or the /refresh-dashboard skill) gets one folder holding:

  run_log.md        human-readable step log (what ran, status, timing, detail)
  steps.jsonl       the same steps, one JSON object per line
  input.json        the raw file's name, size and SHA-256 before and after the run
  load.json         the Loader's load_log row
  rejected_rows.csv rows the Loader dropped, with the reason (only if any)
  brief_*.md, recommendations_*.csv   copies of the outputs
  verify.json       results of the independent figure checks (`fpp verify`)
  reviewer_report.md, dashboard.png   added by the skill (reviewer agent, MCP)

Agents add their own steps with `python -m fpp runlog <run_dir> <step> <status> <detail>`.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from . import config

STATUSES = ("OK", "WARN", "FAIL", "SKIP", "INFO")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


class RunLog:
    def __init__(self, folder: Path):
        self.dir = Path(folder)
        self.md = self.dir / "run_log.md"
        self.jsonl = self.dir / "steps.jsonl"

    @classmethod
    def start(cls, label: str, command: str, db_path=None, runs_dir: Path | None = None,
              synthetic: bool | None = None) -> "RunLog":
        runs_dir = Path(runs_dir or config.RUNS_DIR)
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        slug = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-")[:60] or "run"
        folder = runs_dir / f"{stamp}_{slug}"
        n = 1
        while folder.exists():                     # two runs in the same second
            n += 1
            folder = runs_dir / f"{stamp}_{slug}_{n}"
        folder.mkdir(parents=True)
        run = cls(folder)
        kind = {None: "unknown", True: "SYNTHETIC", False: "real BTS"}[synthetic]
        run.md.write_text(
            f"# Run {folder.name}\n\n"
            f"- Command: `{command}`\n"
            f"- Database: `{Path(db_path or config.DB_PATH)}` ({kind} data)\n"
            f"- Started: {datetime.now().isoformat(timespec='seconds')}\n\n"
            "## Steps\n\n", encoding="utf-8")
        return run

    @classmethod
    def open(cls, folder: Path) -> "RunLog":
        run = cls(folder)
        if not run.md.exists():
            raise FileNotFoundError(f"{folder} is not a run folder (no run_log.md)")
        return run

    @property
    def run_id(self) -> str:
        return self.dir.name

    def step(self, step: str, status: str = "OK", detail: str = "",
             seconds: float | None = None, files: list[str] | tuple = ()) -> None:
        status = status.upper()
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        now = datetime.now()
        rec = {"time": now.isoformat(timespec="seconds"), "step": step, "status": status,
               "seconds": None if seconds is None else round(seconds, 2),
               "detail": detail, "files": list(files)}
        with open(self.jsonl, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        took = "" if seconds is None else f" ({seconds:.1f} s)"
        line = f"- `{now:%H:%M:%S}` **{step}** - {status}{took}"
        if detail:
            line += f": {detail}"
        if files:
            line += " -> " + ", ".join(f"`{f}`" for f in files)
        with open(self.md, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    def write_json(self, name: str, obj) -> str:
        (self.dir / name).write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
        return name

    def finish(self, outcome: str, summary: str = "") -> None:
        with open(self.md, "a", encoding="utf-8") as fh:
            fh.write(f"\n## Outcome: {outcome}\n\n{summary}\n" if summary
                     else f"\n## Outcome: {outcome}\n")

    def steps(self) -> list[dict]:
        if not self.jsonl.exists():
            return []
        return [json.loads(l) for l in self.jsonl.read_text(encoding="utf-8").splitlines() if l]
