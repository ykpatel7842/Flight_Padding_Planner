"""Build one self-contained presentation file per run: the run log, then every step's output.

    python scripts/build_presentation_runs.py

Reads the run folders in work/runs/ (never changes them) and the database, and writes
presentation/02_run_August-2026.md, 03_run_September-2026.md and 05_run_July-2026.md, plus the
dashboard screenshots in presentation/img/. Called by presentation/open.ps1.
"""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fpp import db  # noqa: E402

OUT = ROOT / "presentation"
RUNS = [  # (output file, month label, YYYY-MM, run folder)
    ("02_run_August-2026.md", "August 2026", "2026-08", "2026-12-01_234446_August-2026"),
    ("03_run_September-2026.md", "September 2026", "2026-09", "2026-12-01_234533_September-2026"),
    ("05_run_July-2026.md", "July 2026", "2026-07", "2026-12-02_140846_refresh_2026-07"),
]
WHO = {  # which agent or check did each logged step
    "input": "Loader", "load": "Loader", "analyst": "Analyst",
    "planner+reviewer": "Planner + Reviewer", "write outputs": "Pipeline",
    "verify": "`fpp verify` script", "raw file unchanged": "Loader (hash check)",
    "awaiting approval": "Pipeline", "reviewer-agent": "Claude reviewer subagent",
    "dashboard-check": "Chrome DevTools MCP", "approval": "A person",
}


def table(df: pd.DataFrame) -> str:
    """Markdown table (no extra dependency)."""
    cell = lambda v: str(v).replace("|", "/").replace("\n", " ")  # noqa: E731
    lines = ["| " + " | ".join(cell(c) for c in df.columns) + " |",
             "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def demote(md: str, levels: int = 3) -> str:
    """Push an embedded document's headings down so they sit under this file's sections."""
    return "\n".join(("#" * levels + line) if line.startswith("#") else line
                     for line in md.splitlines())


def shorten_held_list(brief: str, keep: int, full_path: str) -> str:
    """The brief lists every 'not enough evidence' line (~175). Keep the first few here so the
    evidence section stays reachable; the full list stays in the original brief."""
    out, in_list, shown, hidden = [], False, 0, 0
    for line in brief.splitlines():
        if line.startswith("## "):
            if in_list and hidden:
                out.insert(len(out) - 1 if out and out[-1] == "" else len(out),
                           f"- ... and {hidden} more (full list: `{full_path}`)")
            in_list = line.strip() == "## Not enough evidence"
        elif in_list and line.startswith("- "):
            if shown >= keep:
                hidden += 1
                continue
            shown += 1
        out.append(line)
    return "\n".join(out)


def build(fname, label, month, folder):
    d = ROOT / "work" / "runs" / folder
    steps = [json.loads(l) for l in (d / "steps.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    head = (d / "run_log.md").read_text(encoding="utf-8").split("## Steps")[0]
    head = "\n".join(l for l in head.splitlines()[1:] if l.strip())
    inp = json.loads((d / "input.json").read_text(encoding="utf-8"))
    load = json.loads((d / "load.json").read_text(encoding="utf-8"))
    ver = json.loads((d / "verify.json").read_text(encoding="utf-8"))
    recs = pd.read_csv(d / f"recommendations_{month}.csv")
    brief = (d / f"brief_{month}.md").read_text(encoding="utf-8")
    review = (d / "reviewer_report.md").read_text(encoding="utf-8")
    img = OUT / "img" / f"dashboard_{label.replace(' ', '-')}.png"
    img.parent.mkdir(exist_ok=True)
    shutil.copyfile(d / "dashboard.png", img)
    status = db.read_sql("SELECT status, decided_by, decided_at FROM brief_status WHERE as_of = ?",
                         params=(month,))

    s = []
    s.append(f"# One run, step by step: {label}\n")
    s.append(f"Everything from this run in one file. The original log and files are in "
             f"`work/runs/{folder}/` (unchanged). Source: BTS Reporting Carrier On-Time "
             f"Performance.\n\n{head}\n")

    s.append("## The run log: what each agent did\n")
    s.append(table(pd.DataFrame([{
        "Time": st["time"][11:19], "Step": st["step"], "Who": WHO.get(st["step"], ""),
        "Result": st["status"], "Seconds": "" if st["seconds"] is None else st["seconds"],
        "What happened": st["detail"].replace("|", "/")} for st in steps])))
    s.append(f"\n**Outcome:** {status.iloc[0]['status'].upper()} by {status.iloc[0]['decided_by']}, "
             f"{status.iloc[0]['decided_at']}.\n" if len(status) else "")

    s.append("## Step outputs\n")
    s.append("### 1. Raw input (Loader)\n")
    s.append(table(pd.DataFrame([
        {"": "File", "Before the run": inp["before"]["name"], "After the run": inp["after"]["name"]},
        {"": "Size (bytes)", "Before the run": f"{inp['before']['bytes']:,}", "After the run": f"{inp['after']['bytes']:,}"},
        {"": "SHA-256", "Before the run": inp["before"]["sha256"], "After the run": inp["after"]["sha256"]},
    ])))
    s.append(f"\nUnchanged: **{'yes' if inp['unchanged'] else 'NO'}**. Files in `data/raw/` are never edited.\n")

    s.append("### 2. Load (Loader)\n")
    s.append(table(pd.DataFrame([
        {"Measure": "Rows in the BTS file (all airlines)", "Value": f"{load['rows_in_file']:,}"},
        {"Measure": "American Airlines rows", "Value": f"{load['rows_carrier']:,}"},
        {"Measure": "AA flights touching DFW, loaded", "Value": f"{load['rows_loaded']:,}"},
        {"Measure": "Rows rejected as bad", "Value": f"{load['rows_rejected']:,}"},
        {"Measure": "AA on-time, system-wide", "Value": f"{load['carrier_ontime_pct']}%"},
        {"Measure": "AA on-time at DFW", "Value": f"{load['hub_ontime_pct']}%"},
        {"Measure": "Warnings", "Value": load["warnings"] or "none"},
        {"Measure": "Loaded at", "Value": load["loaded_at"]},
    ])))

    an = next((st for st in steps if st["step"] == "analyst"), None)
    s.append("\n### 3. Analysis (Analyst)\n")
    s.append((an["detail"] if an else "") + "\n")

    s.append("### 4. Recommendations (Planner + Reviewer)\n")
    counts = recs["status"].value_counts().rename_axis("Status").reset_index(name="Lines")
    s.append(table(counts) + "\n")
    s.append("**The recommended changes, ranked by net value** (from "
             f"`recommendations_{month}.csv`; all {len(recs):,} lines are in that file):\n")
    top = recs[recs["status"] == "recommended"].sort_values("rank")
    s.append(table(pd.DataFrame({
        "Rank": top["rank"].astype(int), "Line": top["rec_id"], "Action": top["action"],
        "Scheduled now (min)": top["current_min"], "Proposed (min)": top["proposed_min"],
        "Flights (12 mo)": top["flights"], "On-time now": (top["ontime_rate"] * 100).round(1).astype(str) + "%",
        "On-time after": (top["ontime_rate_after"] * 100).round(1).astype(str) + "%",
        "Net $/month": top["value_per_month_usd"].map(lambda v: f"${v:,.0f}"),
    })))

    s.append("\n### 5. What went into the database (`data/fpp.db`)\n")
    s.append(table(db.read_sql(
        "SELECT 'flights' AS \"Table\", COUNT(*) AS \"Rows for this month\" FROM flights WHERE period = ? "
        "UNION ALL SELECT 'recommendations', COUNT(*) FROM recommendations WHERE as_of = ? "
        "UNION ALL SELECT 'load_log', COUNT(*) FROM load_log WHERE period = ? "
        "UNION ALL SELECT 'brief_status', COUNT(*) FROM brief_status WHERE as_of = ?",
        params=(month, month, month, month))))
    s.append(f"\nLive: `python scripts/show_db.py {month}`\n")

    s.append("### 6. Independent recompute (`fpp verify` script)\n")
    s.append(table(pd.DataFrame([{"Check": c["check"], "Result": c["status"],
                                  "Items checked": f"{c['checked']:,}", "Failures": c["n_failures"]}
                                 for c in ver["checks"]])))
    s.append(f"\nOverall: **{ver['status']}**. Live: `python -m fpp verify --as-of {month}`\n")

    s.append("### 7. Review (Claude reviewer subagent)\n")
    s.append(demote(review) + "\n")

    s.append("### 8. Dashboard check (Chrome DevTools MCP)\n")
    s.append(f"![Dashboard, {label}](img/{img.name})\n")

    s.append("### 9. The brief (what the user reads)\n")
    s.append(demote(shorten_held_list(brief, 8, f"work/runs/{folder}/brief_{month}.md")) + "\n")

    (OUT / fname).write_text("\n".join(s), encoding="utf-8")
    print(f"wrote presentation/{fname}")


if __name__ == "__main__":
    for r in RUNS:
        build(*r)
