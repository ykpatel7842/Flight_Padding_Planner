"""Streamlit dashboard: streamlit run dashboard/app.py

Layout: a plain-English summary and headline numbers on top, then one tab per
question a schedule planner would ask. Every number, column and chart carries
its own explanation (hover the "?" icons, or open the "What do these columns
mean?" boxes). All wording for columns lives in COLS so tables and guides
never disagree.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import io                           # noqa: E402
import html                         # noqa: E402

import pandas as pd                 # noqa: E402
import plotly.express as px         # noqa: E402
import plotly.graph_objects as go   # noqa: E402
import plotly.io as pio             # noqa: E402
import streamlit as st              # noqa: E402

from fpp import config, db, export  # noqa: E402

# Hosted copy (Streamlit Cloud + class MySQL database): read-only. New months are loaded,
# checked and approved on the planner's computer, then copied up with `fpp cloud-upload`.
READ_ONLY = db.cloud_mode()
HUB, CARRIER = config.HUB, config.CARRIER
COST = config.COST_PER_MINUTE
LATE = config.ON_TIME_THRESHOLD_MIN
TARGET_PCT = int(config.TARGET_PERCENTILE * 100)
TRIM_PCT = int(config.TRIM_PERCENTILE * 100)

st.set_page_config(page_title="Schedule Padding Planner", page_icon=":material/flight_takeoff:",
                   layout="wide", initial_sidebar_state="expanded")
PRODUCT = "Schedule Padding Planner"
MARK_SVG = ('<svg class="mark" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">'
            '<rect width="32" height="32" rx="8" fill="#1f5fbf"/>'
            '<path d="M7 21.5h18" stroke="#9cc2f5" stroke-width="2" stroke-linecap="round"/>'
            '<path d="M7 16.5h11" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>'
            '<path d="M7 11.5h14" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>'
            '<circle cx="23.5" cy="16.5" r="2.4" fill="#ffb547"/></svg>')

# ---------------------------------------------------------------- colours
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
MUTED = "#898781"
INK, NAVY = "#18212e", "#0f2a4f"

# One look for every chart: same font, quiet grid, colours in a fixed order.
pio.templates["fpp"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, Segoe UI, system-ui, sans-serif", size=12.5, color="#475467"),
    colorway=[BLUE, ORANGE, AQUA, YELLOW, MAGENTA, MUTED],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(gridcolor="#eef0f3", zerolinecolor="#d0d5dd", linecolor="#d0d5dd",
               title=dict(font=dict(size=12, color="#667085")), ticks="", showline=True),
    yaxis=dict(gridcolor="#eef0f3", zerolinecolor="#d0d5dd", linecolor="rgba(0,0,0,0)",
               title=dict(font=dict(size=12, color="#667085")), ticks=""),
    legend=dict(font=dict(size=12, color="#344054")),
    hoverlabel=dict(bgcolor="white", font=dict(size=12.5, color="#101828"),
                    bordercolor="#d0d5dd"),
))
pio.templates.default = "plotly_white+fpp"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root { --ink:#101828; --ink2:#475467; --ink3:#667085; --line:#e4e7ec; --bg:#f5f6f8;
  --navy:#0b1f3a; --navy2:#13305a; --accent:#1f5fbf; --card:#ffffff; }
html, body, [class*="css"], .stMarkdown, .stDataFrame, button, input, textarea, select {
  font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }
.stApp { background: var(--bg); }
.block-container { padding-top: 3.9rem; padding-bottom: 2rem; max-width: 1480px; }
p, li { color: var(--ink); }
h1, h2, h3, h4, h5 { color: var(--ink); letter-spacing: -.012em; }
h3 { font-size: 1.12rem !important; font-weight: 650 !important; padding-top: 1.1rem !important; }
h4 { font-size: 1rem !important; font-weight: 650 !important; }
[data-testid="stCaptionContainer"], .stCaption { color: var(--ink3) !important; }

/* app bar replaces Streamlit's toolbar */
header[data-testid="stHeader"] { background: var(--navy) !important; height: 3.1rem;
  box-shadow: 0 1px 0 rgba(255,255,255,.06), 0 2px 10px rgba(11,31,58,.18); }
header[data-testid="stHeader"] * { color: #fff; }
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], [data-testid="stDecoration"],
#MainMenu, footer { display: none !important; }
[data-testid="stStatusWidget"] { opacity: .85; }
.fpp-appbar { position: fixed; top: 0; left: 0; right: 0; height: 3.1rem; z-index: 999990;
  display: flex; align-items: center; gap: 12px; padding: 0 22px; pointer-events: none; }
.fpp-appbar .mark { width: 26px; height: 26px; }
.fpp-appbar .name { color: #fff; font-weight: 650; font-size: .98rem; letter-spacing: -.01em; }
.fpp-appbar .sep { width: 1px; height: 18px; background: rgba(255,255,255,.25); }
.fpp-appbar .ctx { color: #b9c6da; font-size: .85rem; }

/* report header */
.fpp-hero { background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  padding: 22px 26px 18px; margin-bottom: 14px; position: relative; overflow: hidden;
  box-shadow: 0 1px 2px rgba(16,24,40,.04); }
.fpp-hero:before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px;
  background: linear-gradient(180deg, var(--accent), var(--navy)); }
.fpp-eyebrow { font-size: .72rem; font-weight: 650; letter-spacing: .09em; text-transform: uppercase;
  color: var(--accent); margin-bottom: 6px; }
.fpp-hero h1 { color: var(--ink); font-size: 1.7rem; font-weight: 700; margin: 0 0 4px; padding: 0;
  letter-spacing: -.02em; }
.fpp-hero p { color: var(--ink2); margin: 0 0 14px; font-size: .95rem; }
.fpp-meta { display: flex; flex-wrap: wrap; gap: 6px 22px; border-top: 1px solid var(--line);
  padding-top: 12px; }
.fpp-meta div { font-size: .8rem; color: var(--ink3); }
.fpp-meta b { display: block; font-size: .9rem; color: var(--ink); font-weight: 600; }
.fpp-chip { display: inline-block; border-radius: 999px; padding: 3px 10px; font-size: .74rem;
  font-weight: 650; letter-spacing: .02em; vertical-align: middle; margin-left: 8px; }
.fpp-chip.ok { background: #e7f6ee; color: #0d6b48; border: 1px solid #bfe6d1; }
.fpp-chip.warn { background: #fff4d6; color: #7a5300; border: 1px solid #f3d98a; }

/* KPI tiles */
.fpp-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(148px, 1fr)); gap: 12px;
  margin: 4px 0 14px; }
.fpp-kpi { background: var(--card); border: 1px solid var(--line); border-radius: 12px;
  padding: 14px 16px 13px; box-shadow: 0 1px 2px rgba(16,24,40,.04); cursor: default; }
.fpp-kpi .lab { font-size: .72rem; font-weight: 650; letter-spacing: .06em; text-transform: uppercase;
  color: var(--ink3); margin-bottom: 6px; }
.fpp-kpi .val { font-size: 1.6rem; font-weight: 700; color: var(--navy); line-height: 1.15;
  letter-spacing: -.02em; font-variant-numeric: tabular-nums; }
.fpp-kpi .sub { font-size: .8rem; color: var(--ink2); margin-top: 5px; }
.fpp-kpi .up { color: #0d6b48; font-weight: 600; } .fpp-kpi .down { color: #b42318; font-weight: 600; }

/* executive summary */
.fpp-summary { background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  padding: 18px 22px 8px; margin-bottom: 18px; box-shadow: 0 1px 2px rgba(16,24,40,.04); }
.fpp-summary h4 { margin: 0 0 12px; padding: 0; font-size: .78rem !important; letter-spacing: .08em;
  text-transform: uppercase; color: var(--ink3) !important; }
.fpp-findings { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px 36px; }
@media (max-width: 760px) { .fpp-findings { grid-template-columns: 1fr; } }
.fpp-find { display: flex; gap: 12px; padding: 0 0 12px; }
.fpp-find .n { flex: 0 0 26px; height: 26px; border-radius: 7px; background: #eef3fb; color: var(--accent);
  font-weight: 700; font-size: .82rem; display: flex; align-items: center; justify-content: center; }
.fpp-find .t { font-size: .92rem; color: var(--ink2); line-height: 1.5; }
.fpp-find .t b { color: var(--ink); }

/* footer */
.fpp-footer { margin-top: 36px; padding: 16px 2px 4px; border-top: 1px solid var(--line);
  display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px;
  font-size: .78rem; color: var(--ink3); }
.fpp-footer b { color: var(--ink2); font-weight: 600; }

/* metric cards (secondary KPIs inside tabs) */
div[data-testid="stMetric"] { background: #fff; border: 1px solid var(--line) !important;
  border-radius: 12px; padding: 12px 16px; box-shadow: 0 1px 2px rgba(16,24,40,.04); }
[data-testid="stMetricLabel"] p { font-size: .74rem; color: var(--ink3); font-weight: 650;
  letter-spacing: .05em; text-transform: uppercase; }
[data-testid="stMetricValue"] { font-weight: 700; color: var(--navy); letter-spacing: -.02em;
  font-size: clamp(1.3rem, 1.7vw, 1.7rem) !important; line-height: 1.25; }
[data-testid="stMetricDelta"] { font-size: .8rem; }
/* never truncate KPI text to "7..." on narrower screens: wrap at word breaks */
[data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] > div,
[data-testid="stMetricDelta"] > div {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
  word-break: normal !important; overflow-wrap: normal !important; }
[data-testid="stMetricLabel"] { height: auto !important; min-height: 1.2rem; }
/* responsive columns: rows of cards flow onto a second line instead of squeezing */
[data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; row-gap: .75rem; }
[data-testid="stColumn"] { min-width: min(170px, 100%) !important; }

/* bordered containers become cards */
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 12px; }
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  background: var(--card); }
[data-testid="stExpander"] details { background: var(--card); border-radius: 10px;
  border-color: var(--line) !important; }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
[data-testid="stPlotlyChart"] { background: var(--card); border: 1px solid var(--line);
  border-radius: 12px; padding: 8px 6px 2px; }
.stDownloadButton button, .stButton button { border-radius: 8px; font-weight: 600; }
[data-testid="stAlert"] { border-radius: 10px; }

/* tabs: product-style underlined navigation */
.stTabs [data-baseweb="tab-list"] { gap: 2px; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { padding: 10px 16px; font-weight: 550; color: var(--ink2);
  background: transparent; }
.stTabs [data-baseweb="tab"] p { font-size: .92rem; }
.stTabs [data-baseweb="tab"]:hover { color: var(--ink); }
.stTabs [aria-selected="true"] { color: var(--accent) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--accent); height: 3px; border-radius: 3px 3px 0 0; }
.stTabs [data-baseweb="tab-border"] { display: none; }
.stTabs .stTabs [data-baseweb="tab-list"] { background: #eceff3; border: none; border-radius: 10px;
  padding: 4px; width: fit-content; max-width: 100%; }
.stTabs .stTabs [data-baseweb="tab"] { padding: 6px 14px; border-radius: 7px; }
.stTabs .stTabs [aria-selected="true"] { background: #fff; box-shadow: 0 1px 2px rgba(16,24,40,.08); }
.stTabs .stTabs [data-baseweb="tab-highlight"] { display: none; }

/* sidebar */
section[data-testid="stSidebar"] { background: #fff !important; border-right: 1px solid var(--line);
  top: 3.1rem !important; height: calc(100vh - 3.1rem) !important; }
[data-testid="stSidebarHeader"] { height: 2.4rem; padding-top: .6rem; }
.stApp:has(section[data-testid="stSidebar"][aria-expanded="false"]) .fpp-appbar { padding-left: 70px; }
[data-testid="stSidebarCollapsedControl"] svg { fill: #fff; color: #fff; }
.stApp:has(section[data-testid="stSidebar"][aria-expanded="true"]) [data-testid="stSidebarCollapsedControl"] { display: none; }
.fpp-side-title { font-size: .72rem; font-weight: 650; letter-spacing: .08em; text-transform: uppercase;
  color: var(--ink3); margin: 6px 0 2px; }

/* little coloured action badges used in cards */
.fpp-badge { display: inline-block; border-radius: 6px; padding: 1px 8px; font-size: .78rem;
  font-weight: 600; margin-right: 6px; vertical-align: middle; }
.fpp-add  { background: #fde7dd; color: #a8401a; }
.fpp-turn { background: #fff1cc; color: #7a5300; }
.fpp-trim { background: #d9f3e8; color: #0d6b48; }
.fpp-rank { color: #5b6473; font-weight: 600; margin-right: 4px; }
.fpp-foot { color: #5b6473; font-size: .82rem; }
</style>
""", unsafe_allow_html=True)
DIVERGING = [[0.0, BLUE], [0.5, "#f0efec"], [1.0, "#d03b3b"]]      # early / on plan / late
SEQUENTIAL = [[0.0, "#cde2fb"], [0.5, "#3987e5"], [1.0, "#0d366b"]]
CAUSE_COLORS = {                    # fixed order, colour follows the cause
    "Air carrier": BLUE,
    "Late-arriving aircraft": ORANGE,
    "National Aviation System": AQUA,
    "Extreme weather": YELLOW,
    "Security": MAGENTA,
}
CAUSE_HELP = {
    "Air carrier": "Within the airline's control: maintenance, crew, cleaning, baggage "
                   "loading, fuelling.",
    "Late-arriving aircraft": "The aircraft's previous flight arrived late, so this one left "
                              "late. This is the knock-on delay that turnaround buffers absorb.",
    "National Aviation System": "Air traffic control, heavy traffic, airport operations and "
                                "non-extreme weather.",
    "Extreme weather": "Significant weather (storms, blizzards, hurricanes) that prevents flying.",
    "Security": "Terminal evacuations, re-boarding after a security breach, long screening lines.",
}

# ---------------------------------------------------------------- wording
ACTION_LABEL = {"add block": "Add flight time", "add turn buffer": f"Add ground time at {HUB}",
                "trim block": "Trim flight time", "no change": "No change"}
LEVEL_LABEL = {"route_hour": "Route + hour", "route_daypart": "Route + part of day",
               "route": "Whole route"}

# column -> (label shown in tables, explanation shown on hover and in the guides)
COLS = {
    "rank": ("Priority", "1 = do this first. Every recommended change is ranked by net value per "
             "month, highest first; a change is only recommended if it pays for itself."),
    "what": ("Action", "Add flight time = lengthen the scheduled gate-to-gate (block) time. "
             f"Add ground time at {HUB} = more time between an aircraft's arrival and its next "
             "departure. Trim flight time = shorten a schedule that has more padding than it needs."),
    "where": ("Route", f"Origin → destination. '{HUB} turnarounds' means all aircraft turning "
              f"around at {HUB} in that departure hour."),
    "when": ("Departure hours", "Scheduled local departure hour(s) the line covers, 24-hour "
             "clock. '18–20' means flights scheduled to leave between 18:00 and 20:59."),
    "change_min": ("Change (min)", "Minutes to add (+) or remove (−) from today's schedule."),
    "current_min": ("Scheduled now (min)", "Today's scheduled time: block minutes "
                    "(gate to gate) for flights, or the median scheduled ground time for turnarounds."),
    "proposed_min": ("Proposed (min)", "Scheduled time after the change."),
    "ontime_rate": ("On time now", f"Share of flights that arrived less than {LATE} minutes late "
                    "over the trailing window (the official DOT definition). For turnaround "
                    "lines: share of inbound aircraft that arrived on time."),
    "ontime_rate_after": ("On time after", "What the on-time share would have been if the "
                          "proposed schedule had been in place for the same flights. Blank for "
                          "turnaround lines."),
    "late_flights_avoided_per_month": ("Late flights avoided / mo", "Flights per month that would "
                                       "flip from late to on time. Negative for trims (a few more "
                                       "flights become late)."),
    "delay_min_avoided_per_month": ("Delay avoided (min / mo)", "Minutes of arrival delay removed "
                                    "per month. This is what delay fixes are ranked on."),
    "sched_min_added_per_month": ("Schedule time added (min / mo)", "Extra scheduled aircraft "
                                  "minutes per month: the change × number of flights. Negative for trims."),
    "delay_value_usd": ("Delay value ($ / mo)", f"Delay minutes avoided × ${COST} per minute."),
    "sched_cost_usd": ("Schedule cost ($ / mo)", f"Scheduled minutes added × ${COST} per minute."),
    "value_per_month_usd": ("Net value ($ / mo)", f"(Delay minutes avoided − scheduled minutes "
                            f"added) × ${COST}. Usually negative for delay fixes: adding time buys "
                            "reliability, it does not save money. Positive for trims."),
    "flights": ("Flights", "Flights behind this line in the trailing window, including "
                f"cancelled and diverted ones. For {HUB} turnaround lines this counts "
                "turnarounds (inbound + outbound pairs), not single flights."),
    "months_covered": ("Months of data", f"How many of the last {config.WINDOW_MONTHS} months had "
                       f"flights here. The Reviewer needs {config.REVIEW_MIN_MONTHS}."),
    "grouping": ("Grouping", "How finely the flights were grouped. The Planner starts at "
                 "route + hour; if there is not enough evidence the Reviewer widens it to "
                 "route + part of day, then the whole route."),
    "controllable_share": ("Controllable share", "Share of reported delay minutes blamed on the "
                           "airline itself or a late incoming aircraft (as reported by the "
                           "airline). Shown as context only; it does not affect the ranking."),
    "evidence": ("Evidence", "The numbers behind the line, in one sentence."),
    "would_be": ("Would have suggested", "What the Planner would have proposed if there had "
                 "been enough data."),
    "review_notes": ("Why it was held back", "Which evidence rule failed."),
    "review_round": ("Review rounds", f"How many times the Reviewer widened the grouping "
                     f"(max {config.REVIEW_MAX_ROUNDS})."),
    # route x hour cells
    "route": ("Route", "Origin → destination."),
    "hour": ("Departure hour", "Scheduled local departure hour, 24-hour clock."),
    "current_sched_block": ("Scheduled block (min)", "Today's scheduled gate-to-gate time "
                            "(median of the most recent month)."),
    "actual_block_median": ("Typical actual (min)", "Median actual gate-to-gate time: half of "
                            "flights were quicker, half slower."),
    "actual_block_target": (f"{TARGET_PCT}th-percentile actual (min)", f"{TARGET_PCT}% of flights "
                            "finished within this many minutes. The Planner aims the schedule here."),
    "shortfall": ("Short of target (min)", f"{TARGET_PCT}th-percentile actual minus scheduled. "
                  "Positive = the schedule is too tight to fit that share of flights."),
    "mean_gap": ("Average gap (min)", "Average of actual minus scheduled block time. "
                 "Negative = flights usually beat the schedule."),
    "late_pct": ("Late arrivals", f"Share of completed flights arriving {LATE}+ minutes late."),
    "cancel_rate": ("Cancelled", "Share of flights cancelled."),
    # airports
    "airport": ("Airport", f"The airport at the other end of the {HUB} route (both directions combined)."),
    # hub turns
    "turns": ("Turnarounds", f"Aircraft that landed at {HUB} and departed again within "
              f"{config.MAX_TURN_MIN} minutes, counted by the hour of the outbound departure."),
    "median_sched_turn": ("Typical ground time (min)", "Median scheduled minutes between the "
                          "inbound's scheduled arrival and the outbound's scheduled departure."),
    "tight_share": ("Tight turns", f"Share of turnarounds scheduled under {config.SHORT_TURN_MIN} minutes."),
    "inbound_late_rate": ("Inbound late", f"Share of inbound aircraft arriving {LATE}+ minutes late."),
    "propagation_rate": ("Lateness passed on", "Of the late inbound aircraft, the share whose "
                         "next departure was also delayed by it. The Planner only suggests a "
                         f"buffer when this is at least {config.TURN_MIN_PROPAGATION:.0%}."),
    "late_aircraft_minutes": ("Knock-on delay (min)", "Total 'late-arriving aircraft' delay "
                              "minutes on the outbound flights over the window."),
    "buffer": ("Buffer suggested (min)", "Extra ground time the Planner recommends for this hour, if any."),
    # data loads
    "period": ("Month", "Calendar month of the BTS file."),
    "rows_in_file": ("Flights in BTS file", "All carriers, whole U.S."),
    "rows_carrier": (f"{CARRIER} flights", f"All {CARRIER} flights system-wide."),
    "carrier_ontime_pct": (f"{CARRIER} on time, system-wide (%)", "Compare this with DOT's Air "
                           "Travel Consumer Report to confirm the file loaded correctly."),
    "rows_loaded": (f"{CARRIER} flights at {HUB}", f"Flights kept for analysis: {CARRIER} flights "
                    f"departing from or arriving at {HUB}."),
    "rows_rejected": ("Rows rejected", "Rows dropped by the Loader's value checks (blank or "
                      "impossible values, or text where a code belongs). The run folder in "
                      "work/runs/ lists each one with the reason."),
    "hub_ontime_pct": (f"{CARRIER} on time at {HUB} (%)", f"On-time arrival share for the {HUB} flights."),
    "atcr_aa_ontime_pct": ("DOT ATCR on time (%)", "The official figure you typed into the reference file."),
    "atcr_diff_pts": ("Difference (points)", "Ours minus DOT's. More than 1 point either way is flagged."),
    "warnings": ("Warnings", "Anything unusual the Loader noticed, such as a row count far from normal."),
    "loaded_at": ("Loaded at", "When this month was loaded."),
}


# ---------------------------------------------------------------- helpers
@st.cache_data(ttl=60)
def q(sql, params=()):
    return db.read_sql(sql, params=params)


def month_label(period: str) -> str:
    return pd.Period(period, freq="M").strftime("%B %Y")


def compact_hours(hours) -> str:
    """'18,19,20,22' -> '18–20, 22'."""
    hs = sorted({int(h) for h in str(hours or "").split(",") if h.strip().isdigit()})
    if not hs:
        return "all"
    runs, start, prev = [], hs[0], hs[0]
    for h in hs[1:] + [None]:
        if h is not None and h == prev + 1:
            prev = h
            continue
        runs.append(f"{start:02d}" if start == prev else f"{start:02d}–{prev:02d}")
        start = prev = h
    return ", ".join(runs)


def hours_sentence(hours) -> str:
    c = compact_hours(hours)
    if c == "all":
        return "at any hour"
    if "," not in c:
        a, _, b = c.partition("–")
        return f"scheduled to depart {a}:00–{b or a}:59"
    return f"scheduled to depart in hours {c}"


def money(x) -> str:
    return "n/a" if pd.isna(x) else f"{'−' if x < 0 else ''}${abs(x):,.0f}"


def table(df, cols, fmt=None, **kw):
    """Dataframe with friendly headers and a hover explanation on every column."""
    cfg = {c: st.column_config.Column(COLS[c][0], help=COLS[c][1]) for c in cols if c in COLS}
    data = df[cols]
    if fmt:
        data = data.style.format({k: v for k, v in fmt.items() if k in cols}, na_rep="—")
    st.dataframe(data, hide_index=True, use_container_width=True, column_config=cfg, **kw)


def column_guide(cols, label="What do these columns mean?"):
    with st.expander(label):
        st.markdown("\n".join(f"- **{COLS[c][0]}**: {COLS[c][1]}" for c in cols if c in COLS))


def chart(fig, height=None, legend=True):
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=height,
                      showlegend=legend,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None))
    # No floating toolbar (it covered legends); drag still zooms, double-click resets.
    st.plotly_chart(fig, use_container_width=True,
                    config={"displaylogo": False, "displayModeBar": False})


BADGE = {"add block": "fpp-add", "add turn buffer": "fpp-turn", "trim block": "fpp-trim"}


def badge(action) -> str:
    return (f'<span class="fpp-badge {BADGE.get(action, "")}">'
            f'{html.escape(ACTION_LABEL.get(action, action))}</span>')


@st.cache_data(ttl=600)
def route_months():
    return export.route_month_summary()


@st.cache_data(ttl=600)
def brief_history():
    """One row per brief month: how many lines passed and what they add up to."""
    return q("""SELECT as_of,
                SUM(status='recommended' AND action!='trim block') AS fixes,
                SUM(status='recommended' AND action='trim block')  AS trims,
                SUM(status='not enough evidence' AND action!='no change') AS held,
                SUM(CASE WHEN status='recommended' AND action!='trim block'
                         THEN delay_min_avoided_per_month END) AS delay_avoided,
                SUM(CASE WHEN status='recommended' AND action='trim block'
                         THEN value_per_month_usd END) AS trim_value
             FROM recommendations GROUP BY as_of ORDER BY as_of""")


def prep_recs(df):
    d = df.copy()
    d["what"] = d["action"].map(ACTION_LABEL).fillna(d["action"])
    d["where"] = (d["origin"] + " → " + d["dest"]).where(d["kind"] != "turn",
                                                         f"{HUB} turnarounds")
    d["when"] = d["hours"].map(compact_hours)
    d["grouping"] = d["level"].map(LEVEL_LABEL).fillna(d["level"])
    return d


def rec_sentence(r) -> str:
    """One plain-English instruction for a recommendation line."""
    n = abs(r["change_min"])
    when = hours_sentence(r["hours"])
    if r["kind"] == "turn":
        return (f"Give aircraft **{n:.0f} more minutes on the ground at {HUB}** before "
                f"departures {when} (typical turnaround {r['current_min']:.0f} → "
                f"{r['proposed_min']:.0f} min).")
    verb = "Lengthen" if r["change_min"] > 0 else "Shorten"
    return (f"{verb} the scheduled flight time on **{r['origin']} → {r['dest']}** by "
            f"**{n:.0f} minutes** for flights {when} "
            f"({r['current_min']:.0f} → {r['proposed_min']:.0f} min).")


REC_FMT = {"change_min": "{:+.0f}", "current_min": "{:.0f}", "proposed_min": "{:.0f}",
           "ontime_rate": "{:.0%}", "ontime_rate_after": "{:.0%}",
           "late_flights_avoided_per_month": "{:+.1f}",
           "delay_min_avoided_per_month": "{:,.0f}", "sched_min_added_per_month": "{:,.0f}",
           "value_per_month_usd": "${:,.0f}", "flights": "{:,}",
           "controllable_share": "{:.0%}"}
REC_COLS = ["rank", "what", "where", "when", "change_min", "current_min", "proposed_min",
            "ontime_rate", "ontime_rate_after", "late_flights_avoided_per_month",
            "delay_min_avoided_per_month", "sched_min_added_per_month", "value_per_month_usd",
            "flights", "months_covered", "grouping", "controllable_share", "evidence"]

# ---------------------------------------------------------------- load a new month
INCOMING = ROOT / "data" / "incoming"       # staging only; files move to data/raw/ once loaded


@st.dialog("Load a new month of data", width="large")
def load_month_dialog():
    if READ_ONLY:       # backstop: the hosted copy never writes
        st.error("This hosted copy is read-only.")
        return
    from fpp import downloader, loader, pipeline
    from fpp.periods import add_months
    synth = pipeline.db_is_synthetic() if config.DB_PATH.exists() else None
    loaded = db.loaded_periods() if config.DB_PATH.exists() else []
    st.markdown(
        f"Adds one month of BTS On-Time Performance data, keeps the {CARRIER} flights "
        f"touching {HUB}, checks the row counts, and builds that month's brief (Analyst → "
        "Planner → Reviewer). Re-loading a month that is already in the database replaces it.")
    if loaded:
        st.caption(f"Database holds {len(loaded)} months: {month_label(loaded[0])} – "
                   f"{month_label(loaded[-1])}"
                   + (" · SYNTHETIC data" if synth else "") + ".")
    src = st.radio("Source", ["Upload a BTS file", "Download from BTS"], horizontal=True,
                   help="Upload: the zip or CSV from the TranStats Download page, or one "
                        "already downloaded. Download: fetches the month's file straight "
                        "from BTS (about 25-30 MB; BTS posts each month about 2 months late).")
    up, month = None, None
    if src.startswith("Upload"):
        up = st.file_uploader("BTS monthly file (.zip or .csv, one month, all carriers)",
                              type=["zip", "csv"])
    else:
        nxt = add_months(loaded[-1], 1) if loaded else pd.Timestamp.today().strftime("%Y-%m")
        choices = [add_months(nxt, -i) for i in range(0, 13)]
        month = st.selectbox("Month to download", choices, format_func=month_label,
                             help="Defaults to the month after the newest one loaded.")
    retrain = st.checkbox("Also retrain the forecast models (adds a few minutes)",
                          help="Recommended once a quarter, or whenever several new months "
                               "have been added.")
    ready = up is not None or month is not None
    if not st.button("Load and build brief", type="primary", disabled=not ready,
                     use_container_width=True):
        return
    INCOMING.mkdir(parents=True, exist_ok=True)
    path = None
    with st.status("Working…", expanded=True) as stat:
        try:
            if up is not None:
                path = INCOMING / Path(up.name).name
                path.write_bytes(up.getbuffer())
                stat.write(f"Received **{path.name}** ({path.stat().st_size / 1e6:,.1f} MB).")
            else:
                stat.write(f"Downloading {month_label(month)} from BTS…")
                path = downloader.fetch(month, INCOMING, overwrite=True)
                if path is None:
                    raise loader.LoadError(f"BTS has not posted {month_label(month)} yet. "
                                           "Try an earlier month, or upload the file by hand.")
            stat.write("Checking the file, loading flights and building the brief"
                       + (", then retraining the models" if retrain else "") + "…")
            res = pipeline.ingest(path, retrain=retrain)
        except Exception as e:                       # show any failure inside the dialog
            if path is not None and path.exists() and path.parent == INCOMING:
                path.unlink()
            stat.update(label="Load failed", state="error")
            st.error(f"{type(e).__name__}: {e}" if not isinstance(e, loader.LoadError) else str(e))
            return
        log = res["log"]
        stat.update(label=f"{month_label(log['period'])} loaded", state="complete")
    st.cache_data.clear()
    st.cache_resource.clear()
    st.session_state["_goto_as_of"] = res["as_of"]
    st.session_state["_loaded_msg"] = (
        f"Loaded {month_label(log['period'])}: {log['rows_loaded']:,} {CARRIER} flights at {HUB}, "
        f"on time {log['hub_ontime_pct']:.1f}%. Brief built in {res['seconds']:.0f}s"
        + (" and models retrained." if res["retrained"] else ".")
        + (f" Loader warning: {log['warnings']}" if log["warnings"] else ""))
    st.rerun()


# ---------------------------------------------------------------- data
if not db.available():
    st.info("No data yet. Load a first month to get started (12 months are needed for a "
            "full brief), or run `python -m fpp fetch --start 2023-09 --end 2026-08`.")
    if st.button("Load a month", type="primary"):
        load_month_dialog()
    st.stop()

# In the cloud only the uploaded brief has its tables and flights; older briefs are
# there only as history-chart rows.
as_ofs = q("SELECT DISTINCT as_of FROM " + ("cell_stats" if READ_ONLY else "recommendations")
           + " ORDER BY as_of DESC")["as_of"].tolist()
if not as_ofs:
    st.warning("Data is loaded but no brief has been run. Run `python -m fpp run`.")
    if not READ_ONLY and st.button("Load a month", type="primary"):
        load_month_dialog()
    st.stop()

# A person signs off each new brief (python -m fpp approve, the /refresh-dashboard
# workflow, or the Approve button below). Drafts are hidden unless asked for.
status_df = q("SELECT * FROM brief_status")
STATUS = {r["as_of"]: r for _, r in status_df.iterrows()}
drafts = [a for a in as_ofs if a in STATUS and STATUS[a]["status"] in ("pending", "rejected")]
if "_goto_as_of" in st.session_state:                # jump to a month just loaded
    st.session_state["show_drafts"] = True
show_drafts = st.session_state.get("show_drafts", False)
if not show_drafts:
    as_ofs = [a for a in as_ofs if a not in drafts]
if not as_ofs:
    st.info(f"{len(drafts)} brief(s) are waiting for a person to approve them, and none is "
            "approved yet. Turn on **Show briefs awaiting approval** to review them.")
    st.toggle("Show briefs awaiting approval", key="show_drafts")
    st.stop()
if "_goto_as_of" in st.session_state:
    st.session_state["as_of"] = st.session_state.pop("_goto_as_of")
if st.session_state.get("as_of") not in as_ofs:
    st.session_state.pop("as_of", None)
if msg := st.session_state.pop("_loaded_msg", None):
    st.toast(msg, icon=":material/check_circle:")
    st.success(msg)

with st.sidebar:
    st.markdown('<div class="fpp-side-title">Report</div>', unsafe_allow_html=True)
    as_of = st.selectbox("Brief month", as_ofs, format_func=month_label, key="as_of",
                         help="Each brief looks back over the 12 months ending in this month.")
    st.toggle("Show briefs awaiting approval", key="show_drafts",
              help=f"{len(drafts)} brief(s) not yet approved by a person. Off: only approved "
                   "briefs (and older ones from before sign-off existed) are listed.")
    if READ_ONLY:
        st.caption("Hosted read-only copy (class MySQL database). New months are loaded, "
                   "checked and approved on the planner's computer, then published here.")
    elif st.button("Load new month", icon=":material/upload:", use_container_width=True,
                   help="Upload or download a new month of BTS data and build its brief."):
        load_month_dialog()
    st.markdown('<div class="fpp-side-title">About</div>', unsafe_allow_html=True)
    st.markdown(
        f"A monthly reliability review of {CARRIER} flights at {HUB}: where the "
        "published schedule is too tight (flights keep arriving late) or too loose (aircraft "
        "sit idle), and what should change.")
    with st.expander("Key terms"):
        st.markdown(
            f"- **Block time**: scheduled gate-to-gate minutes for a flight.\n"
            f"- **Padding**: extra block time built in so flights still arrive on time.\n"
            f"- **On time**: arrives less than {LATE} min after schedule (DOT rule).\n"
            f"- **Turnaround**: an aircraft's ground time at {HUB} between landing and its "
            "next departure.\n"
            f"- **Delay fix**: add time where flights run late.\n"
            f"- **Padding trim**: remove time where flights are reliably early.")
    with st.expander("Assumptions"):
        st.markdown(
            f"- Looks back **{config.WINDOW_MONTHS} months** per brief.\n"
            f"- Schedules are aimed at the **{TARGET_PCT}th percentile** of actual flight "
            f"time ({TARGET_PCT}% of flights fit).\n"
            f"- Trims only where on-time is already ≥ {config.TRIM_MIN_ONTIME:.0%}, and only "
            f"down to the {TRIM_PCT}th percentile.\n"
            f"- Changes under {config.MIN_ADJUSTMENT_MIN} min are ignored; capped at "
            f"{config.MAX_ADD_MIN} min.\n"
            f"- A line needs **{config.REVIEW_MIN_MONTHS} months** and "
            f"**{config.REVIEW_MIN_FLIGHTS} flights** of evidence.\n"
            f"- One aircraft minute costs **${COST}** (A4A 2025, from DOT Form 41).")
    st.caption("Source: BTS Reporting Carrier On-Time Performance. Class project; "
               "not affiliated with American Airlines.")

loads = q("SELECT * FROM load_log ORDER BY period")
recs = prep_recs(q("SELECT * FROM recommendations WHERE as_of = ?", (as_of,)))
cells = q("SELECT * FROM cell_stats WHERE as_of = ?", (as_of,))
turns = q("SELECT * FROM turn_stats WHERE as_of = ?", (as_of,))
runs = q("SELECT * FROM run_log WHERE as_of = ? AND step = 'total' ORDER BY run_at DESC",
         (as_of,))

passed = recs[recs["status"] == "recommended"].copy()
passed["rank"] = passed["rank"].astype(int)
passed = passed.sort_values("rank")
fixes = passed[passed["action"] != "trim block"]
trims = passed[passed["action"] == "trim block"]
held = recs[recs["status"] == "not enough evidence"]
held_actionable = held[held["action"] != "no change"]

win_start = str(pd.Period(as_of, freq="M") - (config.WINDOW_MONTHS - 1))
route_cells = cells[cells["level"] == "route"]
n_flights = int(route_cells["flights"].sum())

# ---------------------------------------------------------------- header
is_synth = bool(len(loads) and loads["synthetic"].max())
esc = html.escape
st.markdown(
    f'<div class="fpp-appbar">{MARK_SVG}<span class="name">{PRODUCT}</span>'
    f'<span class="sep"></span><span class="ctx">{CARRIER} · {HUB} hub · '
    f'{esc(month_label(as_of))} brief</span></div>', unsafe_allow_html=True)

last_run = (pd.to_datetime(runs["run_at"].iloc[0]).strftime("%d %b %Y")
            if len(runs) and pd.notna(runs["run_at"].iloc[0]) else "n/a")
sign = STATUS.get(as_of)
sign_status = sign["status"] if sign is not None else None
status_chip = {
    "approved": '<span class="fpp-chip ok">APPROVED</span>',
    "pending": '<span class="fpp-chip warn">AWAITING APPROVAL</span>',
    "rejected": '<span class="fpp-chip warn">REJECTED</span>',
}.get(sign_status, '<span class="fpp-chip">NO SIGN-OFF RECORD</span>')
if is_synth:
    status_chip += ' <span class="fpp-chip warn">SYNTHETIC DATA</span>'
signed = ("n/a" if sign is None or sign_status == "pending" else
          f"{sign['decided_by']} · {pd.to_datetime(sign['decided_at']):%d %b %Y}")
meta = [("Analysis window", f"{month_label(win_start)} – {month_label(as_of)}"),
        ("Flights analysed", f"{n_flights:,}"),
        ("Scope", f"{CARRIER} flights touching {HUB}"),
        ("History loaded", f"{len(loads)} months"),
        ("Data source", "U.S. DOT · BTS TranStats"),
        ("Generated", last_run),
        ("Signed off", signed)]
st.markdown(
    f'<div class="fpp-hero"><div class="fpp-eyebrow">Monthly schedule reliability brief</div>'
    f'<h1>{CARRIER} at {HUB} · {esc(month_label(as_of))}{status_chip}</h1>'
    f'<p>Where the published schedule is too tight or too loose, what to change, and the '
    f'evidence behind every line. Hover any ⓘ icon or column header for a definition.</p>'
    f'<div class="fpp-meta">'
    + "".join(f"<div>{esc(k_)}<b>{esc(v_)}</b></div>" for k_, v_ in meta)
    + '</div></div>', unsafe_allow_html=True)

if is_synth:
    st.warning("SYNTHETIC DATA - for testing the pipeline only, not real AA performance.")
if sign_status in ("pending", "rejected") and not READ_ONLY:
    with st.container(border=True):
        if sign_status == "pending":
            st.warning("**Draft - not yet approved.** These figures were built by the workflow "
                       "and checked by the Reviewer, but no planner has signed them off. Do not "
                       "act on them until they are approved.")
        else:
            st.error(f"**Rejected** by {sign['decided_by']}"
                     + (f": {sign['note']}" if sign["note"] else "") + ". Shown for reference only.")
        ac1, ac2, ac3 = st.columns([2, 1, 1])
        who = ac1.text_input("Your name", key="approver", placeholder="Who is signing off?")
        note = ac1.text_input("Note (optional)", key="approve_note")
        if ac2.button("Approve", type="primary", disabled=not who.strip(),
                      use_container_width=True):
            from fpp import pipeline as _pl
            _pl.approve(as_of, who, note=note)
            st.cache_data.clear()
            st.rerun()
        if sign_status == "pending" and ac3.button("Reject", disabled=not who.strip(),
                                                   use_container_width=True):
            from fpp import pipeline as _pl
            _pl.approve(as_of, who, note=note, reject=True)
            st.cache_data.clear()
            st.rerun()

n_block_fix = int((fixes["kind"] == "block").sum())
n_turn_fix = int((fixes["kind"] == "turn").sum())
delay_avoided = fixes["delay_min_avoided_per_month"].sum()
sched_added = fixes["sched_min_added_per_month"].sum()
late_avoided = fixes["late_flights_avoided_per_month"].sum()
trim_value = trims["value_per_month_usd"].sum()
total_value = fixes["value_per_month_usd"].sum() + trim_value
# net change in late arrivals per month from all flight-time changes (trims add some)
late_change = -(fixes["late_flights_avoided_per_month"].fillna(0).sum()
                + trims["late_flights_avoided_per_month"].fillna(0).sum())
if len(trims):
    _w = trims["flights"]
    trim_ot_now = (trims["ontime_rate"] * _w).sum() / _w.sum()
    trim_ot_after = (trims["ontime_rate_after"] * _w).sum() / _w.sum()


def _oos_test():
    """Out-of-sample value test (fpp simulate), if it has been run for this DB."""
    import json as _json
    if READ_ONLY:
        from fpp import cloud
        p = cloud.fetch_file("simulate_real.json")
    else:
        p = config.output_dir_for(config.DB_PATH) / "simulate_real.json"
    try:
        return _json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


oos = _oos_test()


def kpi_tiles(items):
    """Row of KPI tiles: (label, value, sub-line html, hover definition)."""
    st.markdown('<div class="fpp-kpis">' + "".join(
        f'<div class="fpp-kpi" title="{esc(tip)}"><div class="lab">{esc(lab)}</div>'
        f'<div class="val">{esc(val)}</div><div class="sub">{sub}</div></div>'
        for lab, val, sub, tip in items) + "</div>", unsafe_allow_html=True)


this_load = loads[loads["period"] == as_of]
prev_load = loads[loads["period"] < as_of].tail(1)
if len(this_load):
    cur = this_load["hub_ontime_pct"].iloc[0]
    if len(prev_load):
        dlt = cur - prev_load["hub_ontime_pct"].iloc[0]
        ot_sub = (f'<span class="{"up" if dlt >= 0 else "down"}">{"▲" if dlt >= 0 else "▼"} '
                  f'{abs(dlt):.1f} pts</span> vs prior month')
    else:
        ot_sub = "first month loaded"
    ot_val = f"{cur:.1f}%"
else:
    ot_val, ot_sub = "n/a", "month not loaded"
kpi_tiles([
    ("Value of this month's changes", f"{money(total_value)}", "per month, net",
     f"Net value of every recommended change at ${config.COST_PER_MINUTE}/min: scheduled "
     "minutes freed or added, minus delay minutes added or removed. A change is only "
     "recommended if it pays for itself."),
    (f"On-time arrivals · {HUB}", ot_val, ot_sub,
     f"Share of {CARRIER} flights touching {HUB} in {month_label(as_of)} that arrived less "
     f"than {LATE} minutes late (DOT definition)."),
    ("Padding trims", f"{len(trims)}", f"{money(trim_value)} / month of aircraft time",
     f"Places where scheduled flight time can be shortened without dropping below the "
     f"{TRIM_PCT}th percentile of actual flight times."),
    ("Delay fixes", f"{len(fixes)}",
     f"{n_block_fix} block-time · {n_turn_fix} hub turn",
     "Places where adding flight or ground time pays for itself (removes at least as many "
     "delay minutes as it adds) and the Reviewer confirmed there is enough evidence."),
    ("Late arrivals", f"{late_change:+,.0f}", "flights per month",
     "Change in late arrivals per month if every recommended flight-time change is made, "
     "simulated on the same 12 months. Trims make a few more flights late; fixes make "
     "fewer late. Turnaround buffers are not counted here."),
    ("Held for evidence", f"{len(held_actionable)}",
     f"need {config.REVIEW_MIN_MONTHS} mo · {config.REVIEW_MIN_FLIGHTS} flights",
     "Possible changes that failed the evidence rule even after widening the grouping. "
     "Listed at the bottom of the Recommendations tab."),
])

findings = []
if len(trims):
    findings.append(
        f"<b>{len(trims)} places carry more padding than needed.</b> Trimming them frees about "
        f"<b>{money(trim_value)} a month</b> of aircraft time. On those flights on-time falls "
        f"from {trim_ot_now:.0%} to {trim_ot_after:.0%}; each one stays at or above the "
        f"{TRIM_PCT}th percentile of actual flight times.")
else:
    findings.append("<b>No padding trims this month.</b> No route/time group is reliably early "
                    "enough to shorten safely.")
if len(fixes):
    findings.append(
        f"<b>{len(fixes)} places where adding time pays for itself.</b> Adding time on "
        f"{n_block_fix} route/time groups and at {n_turn_fix} {HUB} departure hour(s) removes "
        f"about <b>{delay_avoided:,.0f} delay minutes a month</b>, more than the "
        f"{sched_added:,.0f} scheduled minutes it adds.")
else:
    findings.append(
        "<b>No added time pays for itself this month.</b> Some routes run late (see Routes "
        "&amp; times), but lengthening their schedule would add more aircraft minutes than "
        f"the delay it removes, at ${config.COST_PER_MINUTE} a minute, so none is recommended.")
if oos:
    findings.append(
        f"<b>Tested on months it had not seen.</b> Changes recommended as of "
        f"{month_label(oos['recs_from'])}, applied to flights from "
        f"{' to '.join(month_label(p) for p in oos['test_months'].split('..'))}, "
        f"would have been worth <b>{money(oos['net_value_usd'])}</b> net "
        f"({oos['all_flights']['late_after'] - oos['all_flights']['late_before']:+,} late "
        f"arrivals out of {oos['flights_tested']:,} flights).")
findings.append(
    f"<b>{len(held_actionable)} further candidates were held back</b> because there were too "
    "few flights or months to be confident. They are re-checked every month.")
st.markdown(
    '<div class="fpp-summary"><h4>Executive summary</h4><div class="fpp-findings">'
    + "".join(f'<div class="fpp-find"><div class="n">{i}</div><div class="t">{t_}</div></div>'
              for i, t_ in enumerate(findings, 1))
    + "</div></div>", unsafe_allow_html=True)
st.info(
    f"**What this data can't tell you:** *why* a flight ran long (the delay causes are the "
    f"airline's own report to BTS), whether a change fits crews, gates or connections, or "
    f"anything after {month_label(as_of)} (BTS publishes about two months late). The effects "
    "shown are simulated on past flights, not promised for future ones.",
    icon=":material/info:")

(tab_start, tab_recs, tab_routes, tab_causes, tab_turns, tab_pred, tab_explore,
 tab_data) = st.tabs(
    ["Overview", "Recommendations", "Routes & times", "Delay causes",
     "Hub turnarounds", "Forecast", "Data explorer", "Data quality"])

# ---------------------------------------------------------------- start here
with tab_start:
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("Priority actions")
        if passed.empty:
            st.info("No recommendations passed review this month.")
        for _, r in passed.head(5).iterrows():
            with st.container(border=True):
                st.markdown(f'<span class="fpp-rank">#{r["rank"]}</span>{badge(r["action"])}'
                            f'<b>{html.escape(r["where"])}</b>', unsafe_allow_html=True)
                st.markdown(rec_sentence(r))
                if r["action"] == "trim block":   # trims free schedule time, add some delay
                    bits = [f"worth ~{money(r['value_per_month_usd'])} / month",
                            f"frees ~{-r['sched_min_added_per_month']:,.0f} scheduled min, "
                            f"adds ~{-r['delay_min_avoided_per_month']:,.0f} delay min / month"]
                else:
                    bits = [f"removes ~{r['delay_min_avoided_per_month']:,.0f} delay min / month",
                            f"net {money(r['value_per_month_usd'])} / month"]
                if pd.notna(r["ontime_rate_after"]):
                    bits.append(f"on time {r['ontime_rate']:.0%} → {r['ontime_rate_after']:.0%}")
                bits.append(f"based on {r['flights']:,} flights")
                st.caption(" · ".join(bits))
        st.caption("The full list, with filters and a line-by-line explanation, is in the "
                   "**Recommendations** tab.")
    with right:
        st.subheader("How to use this report")
        st.markdown(
            f"| Tab | Question it answers |\n|---|---|\n"
            f"| **Recommendations** | What exactly should change, and what is the evidence? |\n"
            f"| **Routes & times** | Which routes and departure hours run long or short? |\n"
            f"| **Delay causes** | What do the airline's own delay reports blame? |\n"
            f"| **Hub turnarounds** | When does a late arrival at {HUB} make the next flight late? |\n"
            f"| **Forecast** | Which flights look risky next month, and how likely is one "
            f"specific flight to be late? |\n"
            f"| **Data explorer** | Slice the raw flights any way you like and download "
            f"them, or take every table to Excel. |\n"
            f"| **Data quality** | Is the underlying data complete and trustworthy? |")
        st.subheader("How a recommendation is made")
        st.markdown(
            f"1. **Analyst** compares scheduled and actual flight time for every route and "
            "departure hour.\n"
            f"2. **Planner** proposes a schedule that fits {TARGET_PCT}% of flights and "
            "simulates the effect.\n"
            f"3. **Reviewer** rejects anything without {config.REVIEW_MIN_MONTHS} months and "
            f"{config.REVIEW_MIN_FLIGHTS} flights of evidence, widening the grouping up to "
            f"{config.REVIEW_MAX_ROUNDS} times before giving up.")

    if len(loads) > 1:
        st.subheader(f"On-time trend at {HUB}")
        st.caption(f"Share of {CARRIER} flights arriving less than {LATE} minutes late, by "
                   "month. The shaded band is the 12 months this brief is based on.")
        t = loads.assign(month=pd.to_datetime(loads["period"] + "-01"))
        fig = go.Figure()
        fig.add_scatter(x=t["month"], y=t["carrier_ontime_pct"], name=f"{CARRIER} system-wide",
                        mode="lines", line=dict(color=MUTED, width=2, dash="dot"),
                        hovertemplate="%{x|%b %Y}: %{y:.1f}%<extra>" + CARRIER + " system-wide</extra>")
        fig.add_scatter(x=t["month"], y=t["hub_ontime_pct"], name=f"{CARRIER} at {HUB}",
                        mode="lines+markers", line=dict(color=BLUE, width=2),
                        marker=dict(size=7),
                        hovertemplate="%{x|%b %Y}: %{y:.1f}%<extra>" + f"{CARRIER} at {HUB}</extra>")
        fig.add_vrect(x0=pd.Timestamp(win_start + "-01") - pd.Timedelta(days=15),
                      x1=pd.Timestamp(as_of + "-01") + pd.Timedelta(days=15),
                      fillcolor=BLUE, opacity=0.07, line_width=0)
        fig.update_yaxes(title="On-time arrivals (%)", ticksuffix="%")
        fig.update_xaxes(title=None)
        fig.update_layout(hovermode="x unified")
        chart(fig, height=320)

    hist = brief_history()
    if len(hist) > 1:
        st.subheader("How the brief has changed month to month")
        st.caption("Each point is one monthly brief (each looks back 12 months). Falling delay "
                   "fixes mean the schedule is catching up with how flights really run. "
                   "Pick any of these months in the sidebar to open that brief. Briefs "
                   "before August 2026 used an earlier rule (add time if it removes at least "
                   "25% of the minutes it adds), so they show many more delay fixes; from "
                   "August 2026 a change must pay for itself.")
        hh = hist.assign(month=pd.to_datetime(hist["as_of"] + "-01"))
        h1, h2 = st.columns(2, gap="large")
        with h1:
            fig = go.Figure()
            fig.add_bar(x=hh["month"], y=hh["fixes"], name="Delay fixes", marker_color=ORANGE,
                        hovertemplate="%{x|%b %Y}: %{y} delay fixes<extra></extra>")
            fig.add_bar(x=hh["month"], y=hh["trims"], name="Padding trims", marker_color=AQUA,
                        hovertemplate="%{x|%b %Y}: %{y} trims<extra></extra>")
            fig.update_layout(barmode="stack", bargap=0.3)
            fig.update_yaxes(title="Lines that passed review")
            chart(fig, height=300)
        with h2:
            fig = go.Figure()
            fig.add_scatter(x=hh["month"], y=hh["delay_avoided"], mode="lines+markers",
                            line=dict(color=BLUE, width=2), name="Delay avoidable",
                            hovertemplate="%{x|%b %Y}: %{y:,.0f} min / month<extra></extra>")
            fig.update_yaxes(title="Delay min / month the fixes remove", tickformat=",")
            chart(fig, height=300, legend=False)

# ---------------------------------------------------------------- recommendations
with tab_recs:
    st.markdown(
        "Every row is one proposed schedule change that passed the evidence check. "
        "**Start at priority 1.** Use the filters to narrow the list, then pick a line "
        "under *Explain one recommendation* to see it in plain English.")
    f1, f2, f3 = st.columns([2, 2, 1])
    kinds = f1.multiselect("Type of change", sorted(passed["what"].unique()),
                           placeholder="All types")
    airports = sorted((set(passed["origin"]) | set(passed["dest"])) - {HUB})
    pick_ap = f2.multiselect("Airport", airports, placeholder="All airports",
                             help=f"The non-{HUB} end of the route.")
    top_n = f3.number_input("Show top", 5, max(len(passed), 5), max(len(passed), 5), 5,
                            help="Limit each table to the highest-priority lines.")
    view = passed
    if kinds:
        view = view[view["what"].isin(kinds)]
    if pick_ap:
        view = view[view["origin"].isin(pick_ap) | view["dest"].isin(pick_ap)]
    v_fix = view[view["action"] != "trim block"].head(int(top_n))
    v_trim = view[view["action"] == "trim block"].head(int(top_n))

    st.subheader(f"Delay fixes: add time ({len(v_fix)})")
    st.caption("The schedule is too tight here, and adding time pays for itself: it removes "
               "at least as many delay minutes as the schedule minutes it adds. Ranked by net "
               "value. Hub turnaround lines are capped at "
               f"{config.TURN_MAX_BUFFER} min of extra ground time and touch every departure "
               "in that hour, so they rank high on delay removed but also carry the largest "
               "schedule cost. Their 'On time now' is the inbound aircraft's on-time share.")
    if v_fix.empty:
        st.info("No delay fixes match the filters.")
    else:
        table(v_fix, REC_COLS, REC_FMT, height=min(420, 38 * (len(v_fix) + 1) + 3))

    st.subheader(f"Padding trims: remove time ({len(v_trim)})")
    st.caption(f"These flights already arrive on time at least {config.TRIM_MIN_ONTIME:.0%} of "
               "the time and are scheduled longer than they need. Ranked by dollars saved per "
               "month. On-time drops slightly, which is the trade-off.")
    if v_trim.empty:
        st.info("No padding trims match the filters.")
    else:
        table(v_trim, REC_COLS, REC_FMT)
    column_guide(REC_COLS)

    st.subheader("Explain one recommendation")
    if view.empty:
        st.info("Nothing to explain with the current filters.")
    else:
        labels = {int(r["rank"]): f"#{r['rank']}  {r['what']}  ·  {r['where']}  ·  hours {r['when']}"
                  for _, r in view.iterrows()}
        pick = st.selectbox("Choose a line", list(labels), format_func=labels.get)
        r = view[view["rank"] == pick].iloc[0]
        with st.container(border=True):
            st.markdown(f"##### {rec_sentence(r)}")
            m = st.columns(4)
            unit = "ground time" if r["kind"] == "turn" else "flight time"
            m[0].metric(f"Scheduled {unit}", f"{r['proposed_min']:.0f} min",
                        f"{r['change_min']:+.0f} min vs {r['current_min']:.0f} now",
                        delta_color="off", help=COLS["proposed_min"][1])
            if pd.notna(r["ontime_rate_after"]):
                m[1].metric("On-time arrivals", f"{r['ontime_rate_after']:.0%}",
                            f"{(r['ontime_rate_after'] - r['ontime_rate']) * 100:+.0f} pts vs "
                            f"{r['ontime_rate']:.0%} now", help=COLS["ontime_rate_after"][1])
            else:
                m[1].metric("Inbound aircraft on time", f"{r['ontime_rate']:.0%}",
                            help=COLS["ontime_rate"][1])
            m[2].metric("Delay removed", f"{r['delay_min_avoided_per_month']:,.0f} min / mo",
                        help=COLS["delay_min_avoided_per_month"][1])
            m[3].metric("Net value", f"{money(r['value_per_month_usd'])} / mo",
                        help=COLS["value_per_month_usd"][1])
            st.markdown(
                f"**The evidence.** {r['evidence']}.\n\n"
                f"**The money.** {r['delay_min_avoided_per_month']:,.0f} delay minutes avoided "
                f"× ${COST} = {money(r['delay_value_usd'])}. "
                f"{r['sched_min_added_per_month']:,.0f} scheduled minutes added × ${COST} = "
                f"{money(r['sched_cost_usd'])}. Net **{money(r['value_per_month_usd'])} per "
                f"month**.\n\n"
                f"**The review.** Passed at the *{r['grouping'].lower()}* level "
                f"(round {int(r['review_round'])} of {config.REVIEW_MAX_ROUNDS}) with "
                f"{r['flights']:,} flights over {int(r['months_covered'])} months.")
            if r["kind"] == "block":
                st.caption("Simulated by shifting the scheduled arrival of the same past "
                           "flights; it assumes flights would have flown exactly as they did.")

    with st.expander(f"Held back: not enough evidence ({len(held_actionable)} possible changes)"):
        st.caption("These looked like they needed a change but did not have enough flights "
                   "or months of data, even after grouping by the whole route. Revisit them "
                   "as more months load.")
        h = held_actionable.assign(would_be=held_actionable["what"] + " ("
                                   + held_actionable["change_min"].map("{:+.0f}".format) + " min)")
        table(h.sort_values("flights", ascending=False),
              ["where", "when", "would_be", "flights", "months_covered", "review_notes"],
              {"flights": "{:,}"})
    st.download_button("Download every line as CSV (includes unchanged and held-back lines)",
                       recs.to_csv(index=False), f"recommendations_{as_of}.csv")

# ---------------------------------------------------------------- routes & times
with tab_routes:
    st.markdown(
        "Each square is one route at one departure hour. **Red means flights there run "
        "longer than the schedule allows; blue means the schedule has room to spare.** "
        "Hover a square for the numbers.")
    hour = cells[cells["level"] == "route_hour"].copy()
    hour["route"] = hour["origin"] + " → " + hour["dest"]
    hour["hour"] = hour["bucket"] + ":00"
    hour["shortfall"] = hour["actual_block_target"] - hour["current_sched_block"]
    hour["late_pct"] = 1 - hour["ontime_rate"]

    METRICS = {
        "Minutes short of target": ("shortfall", "min", True,
            f"{TARGET_PCT}th-percentile actual flight time minus scheduled. This is what the "
            "Planner acts on: above zero, the schedule cannot fit "
            f"{TARGET_PCT}% of flights."),
        "Average gap": ("mean_gap", "min", True,
            "Average actual minus scheduled flight time. Negative means the average flight "
            "beats the schedule."),
        "Late arrivals": ("late_pct", "%", False,
            f"Share of flights arriving {LATE}+ minutes late. Darker = later."),
    }
    c1, c2, c3, c4 = st.columns([2, 1.3, 1.3, 1.4])
    metric = c1.radio("Colour squares by", list(METRICS), horizontal=True,
                      help="  \n".join(f"**{k_}**: {v[3]}" for k_, v in METRICS.items()))
    direction = c2.radio("Direction", ["All", f"From {HUB}", f"To {HUB}"], horizontal=True)
    order = c3.radio("Show", ["Busiest routes", "Worst routes"], horizontal=True,
                     help="Busiest = most flights. Worst = highest value of the chosen measure.")
    n_routes = c4.slider("Number of routes", 10, 60, 25, 5)
    solid = st.checkbox(f"Hide squares with fewer than {config.REVIEW_MIN_FLIGHTS} flights "
                        "(too few to trust)", True)
    col, unit, diverging, _ = METRICS[metric]
    hv = hour
    if direction != "All":
        hv = hv[hv["origin" if direction.startswith("From") else "dest"] == HUB]
    if solid:
        hv = hv[hv["flights"] >= config.REVIEW_MIN_FLIGHTS]
    if hv.empty:
        st.info("No route/hour groups match these settings.")
    else:
        by_route = hv.groupby("route").agg(flights=("flights", "sum"), worst=(col, "max"))
        keep = by_route.nlargest(n_routes, "flights" if order.startswith("Busiest") else "worst")
        hv = hv[hv["route"].isin(keep.index)]
        pivot = hv.pivot_table(index="route", columns="hour", values=col)
        pivot = pivot.loc[pivot.max(axis=1).sort_values(ascending=False).index]
        if unit == "%":
            pivot = pivot * 100
        n_fl = hv.pivot_table(index="route", columns="hour", values="flights") \
                 .reindex(index=pivot.index, columns=pivot.columns)
        lim = float(pivot.abs().stack().quantile(0.98)) or 1.0
        heat = go.Heatmap(
            z=pivot.values, x=list(pivot.columns), y=list(pivot.index), customdata=n_fl.values,
            xgap=2, ygap=2, hoverongaps=False,
            colorscale=DIVERGING if diverging else SEQUENTIAL,
            zmin=-lim if diverging else 0, zmax=lim,
            colorbar=dict(title=f"{metric} ({unit})", ticksuffix="%" if unit == "%" else ""),
            hovertemplate="<b>%{y}</b>, departing %{x}<br>" + metric
                          + ": %{z:.1f}" + (" %" if unit == "%" else " min")
                          + "<br>Flights: %{customdata:,.0f}<extra></extra>")
        fig = go.Figure(heat)
        fig.update_yaxes(autorange="reversed", title=None)
        fig.update_xaxes(title="Scheduled departure hour (local, 24-hour clock)", side="top")
        st.caption(f"{len(pivot)} routes, worst at the top. Blank = no flights at that hour"
                   + (" or too few to trust." if solid else "."))
        chart(fig, height=max(420, 24 * len(pivot) + 130), legend=False)

    st.subheader("By airport")
    st.caption(f"Both directions of each {HUB} route combined, worst on-time first. Useful "
               "for spotting a problem airport rather than a problem hour.")
    r = route_cells.copy()
    r["airport"] = r["origin"].where(r["origin"] != HUB, r["dest"])
    r["late"] = (1 - r["ontime_rate"]) * r["completed"]
    r["gap_x"] = r["mean_gap"] * r["completed"]
    ap = r.groupby("airport", as_index=False).agg(
        flights=("flights", "sum"), completed=("completed", "sum"),
        late=("late", "sum"), gap_x=("gap_x", "sum"))
    ap["late_pct"] = ap["late"] / ap["completed"]
    ap["mean_gap"] = ap["gap_x"] / ap["completed"]
    table(ap.sort_values("late_pct", ascending=False),
          ["airport", "flights", "late_pct", "mean_gap"],
          {"flights": "{:,}", "late_pct": "{:.1%}", "mean_gap": "{:+.1f}"}, height=300)

    st.subheader("Look up a route")
    st.caption("Every departure hour for one route (or all routes), tightest schedule first.")
    all_routes = sorted(hour["route"].unique())
    one = st.selectbox("Route", ["All routes"] + all_routes)
    detail = hour if one == "All routes" else hour[hour["route"] == one]
    if one != "All routes":
        o_, d_ = [s.strip() for s in one.split("→")]
        rm = route_months()
        rm = rm[(rm["origin"] == o_) & (rm["dest"] == d_)].copy()
        if len(rm) > 1:
            rm["month"] = pd.to_datetime(rm["period"] + "-01")
            st.markdown(f"**{one}: every month in the database**")
            fig = go.Figure()
            fig.add_bar(x=rm["month"], y=rm["flights"], name="Flights", marker_color="#cdd9ea",
                        yaxis="y2", hovertemplate="%{x|%b %Y}: %{y:,} flights<extra></extra>")
            fig.add_scatter(x=rm["month"], y=rm["ontime_rate"] * 100, name="On time",
                            mode="lines+markers", line=dict(color=BLUE, width=2),
                            hovertemplate="%{x|%b %Y}: %{y:.1f}% on time<extra></extra>")
            fig.add_scatter(x=rm["month"], y=rm["mean_block_gap"], name="Avg block gap (min)",
                            mode="lines", line=dict(color=ORANGE, width=2, dash="dot"), yaxis="y3",
                            hovertemplate="%{x|%b %Y}: %{y:+.1f} min vs schedule<extra></extra>")
            fig.update_layout(
                yaxis=dict(title="On time (%)", ticksuffix="%"),
                yaxis2=dict(overlaying="y", side="right", showgrid=False, showticklabels=False),
                yaxis3=dict(overlaying="y", side="right", title="Block gap (min)",
                            showgrid=False, zeroline=True),
                hovermode="x unified")
            chart(fig, height=300)
    cell_cols = ["route", "hour", "flights", "months_covered", "current_sched_block",
                 "actual_block_median", "actual_block_target", "shortfall", "mean_gap",
                 "late_pct"]
    table(detail.sort_values("shortfall", ascending=False), cell_cols,
          {"flights": "{:,}", "current_sched_block": "{:.0f}", "actual_block_median": "{:.0f}",
           "actual_block_target": "{:.0f}", "shortfall": "{:+.0f}", "mean_gap": "{:+.1f}",
           "late_pct": "{:.0%}"})
    column_guide(["airport"] + cell_cols)

# ---------------------------------------------------------------- delay causes
with tab_causes:
    st.markdown(
        f"When a flight arrives {LATE}+ minutes late, the airline tells BTS how many of "
        "those minutes fall under each of five causes. This tab adds those minutes up.")
    st.info("Causes are **as reported by the airline**, so treat them as context. The "
            "recommendations are ranked on scheduled-versus-actual time, not on these codes.",
            icon=":material/info:")
    cause_cols = list(config.CAUSE_COLUMNS)
    route = route_cells.copy()
    route["route"] = route["origin"] + " → " + route["dest"]
    totals = route[cause_cols].sum().rename(config.CAUSE_COLUMNS)
    grand = totals.sum() or 1
    st.subheader(f"All {HUB} flights, last {config.WINDOW_MONTHS} months")
    tiles = st.columns(len(CAUSE_COLORS))
    for tile, name in zip(tiles, CAUSE_COLORS):
        tile.metric(name, f"{totals.get(name, 0) / grand:.0%}",
                    f"{totals.get(name, 0):,.0f} min", delta_color="off", border=True,
                    help=CAUSE_HELP[name])
    st.caption("Percent = share of all reported delay minutes. Hover the ? on each tile "
               "for what the cause covers.")

    st.subheader("By route")
    a, b_ = st.columns([2, 1])
    as_share = a.radio("Show", ["Total delay minutes", "Share of each route's delay"],
                       horizontal=True,
                       help="Total minutes shows where the most delay is. Share shows what "
                            "kind of delay each route has, regardless of size.") \
        .startswith("Share")
    n_top = b_.slider("Routes shown", 10, 40, 20, 5, key="cause_n")
    route["total"] = route[cause_cols].sum(axis=1)
    top = route.nlargest(n_top, "total")
    long = top.melt(id_vars=["route", "total"], value_vars=cause_cols,
                    var_name="cause", value_name="minutes")
    long["cause"] = long["cause"].map(config.CAUSE_COLUMNS)
    long["share"] = long["minutes"] / long["total"].where(long["total"] > 0)
    fig = px.bar(long, x="share" if as_share else "minutes", y="route", color="cause",
                 orientation="h", color_discrete_map=CAUSE_COLORS,
                 category_orders={"route": list(top["route"]), "cause": list(CAUSE_COLORS)},
                 custom_data=["cause", "minutes", "share"])
    fig.update_traces(marker_line_width=0,
                      hovertemplate="<b>%{y}</b><br>%{customdata[0]}: %{customdata[1]:,.0f} min "
                                    "(%{customdata[2]:.0%} of this route)<extra></extra>")
    fig.update_xaxes(title="Share of the route's reported delay minutes" if as_share
                     else f"Reported delay minutes, last {config.WINDOW_MONTHS} months",
                     tickformat=".0%" if as_share else ",")
    fig.update_yaxes(title=None)
    fig.update_layout(bargap=0.25)
    st.caption(f"The {len(top)} routes with the most reported delay minutes, largest first. "
               "Each direction is a separate route.")
    chart(fig, height=28 * len(top) + 140)

# ---------------------------------------------------------------- hub turns
with tab_turns:
    st.markdown(
        f"A **turnaround** is the time an aircraft spends on the ground at {HUB} between "
        "arriving and leaving again. If it is scheduled too short, a late arrival makes the "
        "next departure late too, and the delay spreads through the day. This tab shows "
        "**at which departure hours that knock-on effect is worst**.")
    if turns.empty:
        st.info("No turn data.")
    else:
        t = turns.copy()
        t["hour"] = t["bucket"] + ":00"
        buf = fixes[fixes["kind"] == "turn"].set_index("bucket")["change_min"]
        t["buffer"] = t["bucket"].map(buf)
        t["status"] = t["buffer"].notna().map({True: "Buffer recommended", False: "No change"})
        worst = t.loc[t["late_aircraft_minutes"].idxmax()]
        m = st.columns(4)
        m[0].metric("Turnarounds analysed", f"{t['turns'].sum():,}", border=True,
                    help=COLS["turns"][1])
        m[1].metric("Worst departure hour", worst["hour"], border=True,
                    help="The hour with the most knock-on (late-arriving aircraft) delay minutes.")
        tot_late = (t["inbound_late_rate"] * t["turns"]).sum()
        m[2].metric("Lateness passed on", f"{(t['propagation_rate'] * t['inbound_late_rate'] * t['turns']).sum() / tot_late:.0%}"
                    if tot_late else "n/a", border=True,
                    help="Across all hours: of the aircraft that arrived late, the share "
                         "whose next departure was delayed because of it.")
        m[3].metric("Hours with a buffer suggested", int(t["buffer"].notna().sum()), border=True,
                    help=COLS["buffer"][1])

        g1, g2 = st.columns(2, gap="large")
        with g1:
            st.markdown("**Knock-on delay by departure hour**")
            st.caption("Total minutes of delay blamed on a late-arriving aircraft, by the "
                       "hour the next flight was due out. Taller = more delay being passed on.")
            fig = px.bar(t, x="hour", y="late_aircraft_minutes", color="status",
                         color_discrete_map={"Buffer recommended": ORANGE, "No change": BLUE},
                         category_orders={"hour": list(t["hour"])},
                         custom_data=["turns", "median_sched_turn", "tight_share"])
            fig.update_traces(hovertemplate="<b>%{x}</b><br>Knock-on delay: %{y:,.0f} min<br>"
                              "Turnarounds: %{customdata[0]:,}<br>Typical ground time: "
                              "%{customdata[1]:.0f} min<br>Tight turns: %{customdata[2]:.0%}"
                              "<extra></extra>")
            fig.update_yaxes(title=f"Minutes, last {config.WINDOW_MONTHS} months", tickformat=",")
            fig.update_xaxes(title="Outbound departure hour", type="category")
            chart(fig, height=360)
        with g2:
            st.markdown("**How often a late arrival makes the next flight late**")
            st.caption("Of the aircraft that arrived late, the share whose next departure was "
                       f"delayed by it. Above the dashed line "
                       f"({config.TURN_MIN_PROPAGATION:.0%}) the Planner considers a buffer.")
            fig = px.bar(t, x="hour", y="propagation_rate", color="status",
                         color_discrete_map={"Buffer recommended": ORANGE, "No change": BLUE},
                         category_orders={"hour": list(t["hour"])},
                         custom_data=["inbound_late_rate", "turns"])
            fig.update_traces(hovertemplate="<b>%{x}</b><br>Lateness passed on: %{y:.0%}<br>"
                              "Inbound late: %{customdata[0]:.0%}<br>Turnarounds: "
                              "%{customdata[1]:,}<extra></extra>")
            fig.add_hline(y=config.TURN_MIN_PROPAGATION, line_dash="dash", line_color=MUTED)
            fig.update_yaxes(title="Share of late arrivals", tickformat=".0%")
            fig.update_xaxes(title="Outbound departure hour", type="category")
            chart(fig, height=360)
        st.caption("Hours with very few turnarounds (for example 06:00 and 23:00) can show "
                   "extreme percentages; check the Turnarounds column before reading into them.")

        st.subheader("The numbers by hour")
        turn_cols = ["hour", "turns", "months_covered", "median_sched_turn", "tight_share",
                     "inbound_late_rate", "propagation_rate", "late_aircraft_minutes", "buffer"]
        table(t, turn_cols,
              {"turns": "{:,}", "median_sched_turn": "{:.0f}", "tight_share": "{:.0%}",
               "inbound_late_rate": "{:.0%}", "propagation_rate": "{:.0%}",
               "late_aircraft_minutes": "{:,.0f}", "buffer": "{:+.0f}"})
        column_guide(turn_cols)

# ---------------------------------------------------------------- predict
FEATURE_LABEL = {
    "origin": "Origin airport", "dest": "Destination airport", "dep_hour": "Departure hour",
    "dow": "Day of week", "month": "Month of year", "crs_elapsed": "Scheduled block time",
    "distance": "Distance", "from_hub": f"Departs {HUB}",
    "prev_dep_delay": "Inbound aircraft's departure delay",
    "sched_turn": f"Scheduled ground time at the airport",
    "prev_crs_elapsed": "Inbound flight's scheduled block",
}

with tab_pred:
    from fpp import predictor
    from fpp.periods import add_months

    @st.cache_resource
    def _models(path, mtime):
        return predictor.load(path)

    @st.cache_data(show_spinner="Scoring every route and hour for the month...")
    def _outlook(path, mtime, period):
        f = predictor.forecast(_models(path, mtime), period)
        return f["cells"], f["days"]

    if READ_ONLY:
        from fpp import cloud
        mpath = cloud.fetch_file("fpp_models.joblib")
    else:
        mpath = predictor.model_path_for()
    if mpath is None or not mpath.exists():
        st.info("No trained model yet. Run `python -m fpp train` (add `--db` to match the "
                "dashboard's database).")
    else:
        mtime = mpath.stat().st_mtime
        b = _models(str(mpath), mtime)
        m = b["metrics"]
        a_m, d_m = m["advance"], m["day_of"]
        if b["synthetic"]:
            st.warning("Model trained on SYNTHETIC data.")
        st.markdown(
            "Two models learned from every loaded month. **Plan ahead** uses only schedule "
            "facts (route, hour, date), so it can look at next month before it happens. "
            "**Day of operation** also knows how late the incoming aircraft is running, so "
            "it can warn passengers hours sooner. Both were tested on "
            f"**{m['test_months']}**, months they never saw.")
        p_out, p_one, p_q = st.tabs(["Next-month outlook", "Single flight",
                                     "Model performance"])

        # ---------------- outlook
        with p_out:
            last = b["defaults"].get("last_period") or loads["period"].max()
            months = [add_months(last, i) for i in range(1, 7)]
            o1, o2, o3 = st.columns([1.2, 1, 1.4])
            target = o1.selectbox("Month to forecast", months, format_func=month_label,
                                  help="Months after the newest one loaded. The model knows "
                                       "seasonality and day-of-week, not that month's weather.")
            direction_o = o2.radio("Direction", ["All", f"From {HUB}", f"To {HUB}"],
                                   horizontal=True, key="out_dir")
            n_out = o3.slider("Routes in the heatmap", 10, 50, 25, 5, key="out_n")
            if "cell_flights" not in b["defaults"]:
                st.info("This model file predates the outlook. Run `python -m fpp train` once "
                        "to add flight volumes.")
            cells_f, days_f = _outlook(str(mpath), mtime, target)
            cf = cells_f.copy()
            if direction_o != "All":
                cf = cf[cf["origin" if direction_o.startswith("From") else "dest"] == HUB]
            cf = cf[cf["per_month"].fillna(0) >= 1]

            # cross-reference with this brief: is the risky cell already covered by a fix?
            covered = set()
            for _, r in fixes[fixes["kind"] == "block"].iterrows():
                for h in str(r["hours"]).split(","):
                    if h.strip().isdigit():
                        covered.add((r["origin"], r["dest"], int(h)))
            cf["in_brief"] = [(o, d, int(h)) in covered
                              for o, d, h in zip(cf["origin"], cf["dest"], cf["dep_hour"])]

            exp_total = cf["expected_late_flights"].sum()
            vol = cf["per_month"].sum()
            top_cell = cf.iloc[0] if len(cf) else None
            worst_day = days_f.loc[days_f["p_late"].idxmax()] if len(days_f) else None
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Expected late arrivals", f"{exp_total:,.0f}",
                      f"of ~{vol:,.0f} flights" if vol else None, delta_color="off",
                      help=f"Sum over every route x hour of (chance of arriving {LATE}+ min "
                           "late) x (flights per month it ran over the last 3 months).")
            ly = loads[loads["period"] == add_months(target, -12)]
            ly_late = (100 - ly["hub_ontime_pct"].iloc[0]) / 100 if len(ly) else None
            k2.metric("Average chance of arriving late", f"{exp_total / vol:.0%}" if vol else "n/a",
                      f"{(exp_total / vol - ly_late) * 100:+.1f} pts vs "
                      f"{month_label(add_months(target, -12))} actual"
                      if vol and ly_late is not None else None, delta_color="inverse",
                      help="Volume-weighted across all route x hours. Compared with what "
                           "really happened in the same month a year earlier.")
            if top_cell is not None:
                k3.metric("Most late flights expected",
                          f"{top_cell['route']} · {int(top_cell['dep_hour']):02d}h",
                          f"{top_cell['expected_late_flights']:.0f} late of "
                          f"{top_cell['per_month']:.0f} ({top_cell['p_late']:.0%})",
                          delta_color="off",
                          help="The route x hour where the most late arrivals are expected: "
                               "high chance and lots of flights.")
            if worst_day is not None:
                k4.metric("Riskiest day", f"{worst_day['date']:%a} {worst_day['date'].day} "
                                          f"{worst_day['date']:%b}",
                          f"{worst_day['p_late']:.0%} average chance", delta_color="off",
                          help="Day of the month with the highest volume-weighted chance.")

            g1, g2 = st.columns([3, 2], gap="large")
            with g1:
                st.markdown("**Chance of arriving late, by route and departure hour**")
                st.caption("Routes with the most expected late arrivals at the top. Darker = "
                           "riskier. Hover for flights per month and whether this brief "
                           "already proposes a fix there.")
                if cf.empty:
                    st.info("No routes match.")
                else:
                    keep = (cf.groupby("route")["expected_late_flights"].sum()
                              .nlargest(n_out).index)
                    hv = cf[cf["route"].isin(keep)].copy()
                    hv["hour"] = hv["dep_hour"].map(lambda h: f"{int(h):02d}:00")
                    piv = hv.pivot_table(index="route", columns="hour", values="p_late") * 100
                    piv = piv.loc[list(keep)]
                    piv = piv[sorted(piv.columns)]
                    vol_p = hv.pivot_table(index="route", columns="hour", values="per_month") \
                              .reindex(index=piv.index, columns=piv.columns)
                    fix_p = hv.assign(f=hv["in_brief"].map({True: "yes", False: "no"})) \
                              .pivot_table(index="route", columns="hour", values="f",
                                           aggfunc="first") \
                              .reindex(index=piv.index, columns=piv.columns)
                    custom = pd.concat([vol_p, fix_p], axis=0).to_numpy().reshape(
                        2, *piv.shape).transpose(1, 2, 0)
                    fig = go.Figure(go.Heatmap(
                        z=piv.values, x=list(piv.columns), y=list(piv.index),
                        customdata=custom, xgap=2, ygap=2, hoverongaps=False,
                        colorscale=[[0, "#fff4e8"], [0.5, "#f08a4b"], [1, "#9c2a12"]],
                        zmin=max(0, float(piv.stack().quantile(0.02))),
                        zmax=float(piv.stack().quantile(0.98)),
                        colorbar=dict(title="Chance late", ticksuffix="%"),
                        hovertemplate="<b>%{y}</b>, departing %{x}<br>Chance late: %{z:.0f}%"
                                      "<br>Flights / month: %{customdata[0]:.0f}"
                                      "<br>Fix in this brief: %{customdata[1]}<extra></extra>"))
                    fig.update_yaxes(autorange="reversed", title=None)
                    fig.update_xaxes(title="Scheduled departure hour (local)", side="top")
                    chart(fig, height=max(380, 22 * len(piv) + 120), legend=False)
            with g2:
                st.markdown("**Day by day**")
                st.caption("Average chance across all flights on each date. Weekends shaded "
                           "lighter. Holidays are not modelled.")
                dd = days_f.copy()
                dd["weekend"] = dd["date"].dt.dayofweek >= 5
                fig = go.Figure(go.Bar(
                    x=dd["date"], y=dd["p_late"] * 100,
                    marker_color=[ "#9bbbe6" if w else BLUE for w in dd["weekend"]],
                    hovertemplate="%{x|%a %d %b}: %{y:.1f}%<extra></extra>"))
                fig.add_hline(y=a_m["late_rate"] * 100, line_dash="dash", line_color=MUTED,
                              annotation_text="test-month actual", annotation_position="top left")
                lo = float(dd["p_late"].min() * 100)
                fig.update_yaxes(title="Chance late (%)", ticksuffix="%",
                                 range=[max(0, lo - 5), float(dd["p_late"].max() * 100) + 3])
                fig.update_xaxes(title=None, tickformat="%d %b")
                chart(fig, height=300, legend=False)
                share = (cf.head(50)["in_brief"].mean()) if len(cf) else 0
                st.metric("Top-50 risky slots already covered by a fix", f"{share:.0%}",
                          help="Of the 50 route x hours with the most expected late "
                               "arrivals, the share that a delay fix in this month's brief "
                               "already addresses. The rest are late for reasons a block-time "
                               "change may not fix (weather, ATC, inbound delays).")

            st.markdown("**Watch list: the route x hours with the most expected late arrivals**")
            show = cf.head(30).copy()
            show["hour"] = show["dep_hour"].map(lambda h: f"{int(h):02d}:00")
            show["in_brief"] = show["in_brief"].map({True: "Fix proposed", False: "—"})
            st.dataframe(
                show[["route", "hour", "p_late", "p_worst_day", "per_month",
                      "expected_late_flights", "in_brief"]]
                .style.format({"p_late": "{:.0%}", "p_worst_day": "{:.0%}",
                               "per_month": "{:.0f}", "expected_late_flights": "{:.1f}"}),
                hide_index=True, use_container_width=True, height=360,
                column_config={
                    "route": st.column_config.Column("Route"),
                    "hour": st.column_config.Column("Departs"),
                    "p_late": st.column_config.Column(
                        "Chance late", help=f"Average over the month of the chance of arriving "
                        f"{LATE}+ min late."),
                    "p_worst_day": st.column_config.Column(
                        "Worst day", help="The highest daily chance in the month."),
                    "per_month": st.column_config.Column(
                        "Flights / month", help="Average over the last 3 loaded months."),
                    "expected_late_flights": st.column_config.Column(
                        "Expected late", help="Chance late x flights per month."),
                    "in_brief": st.column_config.Column(
                        "In this brief?", help="Whether this month's brief proposes adding "
                        "flight time for this route and hour."),
                })
            st.download_button(f"Download the full outlook for {month_label(target)} (CSV)",
                               cells_f.to_csv(index=False), f"outlook_{target}.csv",
                               key="dl_outlook")
            st.caption(f"Plan-ahead model, score (AUC) {a_m['auc']:.2f} on held-out months. It "
                       "ranks risk well enough to set priorities and expectations, not to "
                       "promise any single flight. Volumes assume the recent schedule repeats.")

        # ---------------- one flight
        with p_one:
            with st.container(border=True):
                st.markdown("**1. Choose the flight**")
                routes = b["defaults"]["routes"]
                labels = [f"{o}-{d}" for o, d in routes]
                c1, c2, c3 = st.columns(3)
                route = c1.selectbox("Route", labels, index=labels.index("DFW-LGA")
                                     if "DFW-LGA" in labels else 0,
                                     help="Origin-destination. Type to search.")
                o, d = route.split("-")
                hrs = b["defaults"]["hours"].get((o, d), list(range(5, 23)))
                hour = c2.selectbox("Scheduled departure hour", hrs, index=len(hrs) // 2,
                                    format_func=lambda h: f"{int(h):02d}:00",
                                    help="Local time, 24-hour clock. Only hours this route "
                                         "actually flies are listed.")
                date = c3.date_input("Flight date", pd.Timestamp.today() + pd.Timedelta(days=14),
                                     help="Used for the month and day of week.")

            st.subheader("2. Plan ahead")
            st.caption(f"Chance of arriving {LATE}+ min late, from schedule facts only (route, "
                       "hour, month, day of week). Useful for planning and for setting "
                       "expectations when passengers book.")
            p = predictor.predict_advance(b, o, d, hour, date)
            base = a_m["late_rate"]
            x1, x2, x3 = st.columns([1, 1, 2])
            x1.metric(f"Chance of arriving {LATE}+ min late", f"{p:.0%}",
                      f"{(p - base) * 100:+.0f} pts vs average", delta_color="inverse",
                      border=True, help="The model's estimate for this route, hour and date.")
            x2.metric("Average flight", f"{base:.0%}", border=True,
                      help="Share of all flights that arrived late in the test months. The "
                           "comparison point for the number on the left.")
            verdict = ("riskier than" if p > base + 0.03 else
                       "safer than" if p < base - 0.03 else "about the same as")
            x3.info(f"This flight is **{verdict}** a typical {CARRIER} flight at {HUB}: roughly "
                    f"{round(p * 10)} in 10 like it arrive late, against {round(base * 10)} in "
                    "10 overall.")
            # the same flight across the day: which hour is safest?
            if len(hrs) > 1:
                by_h = pd.DataFrame({"hour": hrs, "p": [predictor.predict_advance(b, o, d, h, date)
                                                        for h in hrs]})
                by_h["label"] = by_h["hour"].map(lambda h: f"{int(h):02d}:00")
                fig = go.Figure(go.Bar(
                    x=by_h["label"], y=by_h["p"] * 100,
                    marker_color=[ORANGE if h == hour else "#9bbbe6" for h in by_h["hour"]],
                    hovertemplate="%{x}: %{y:.0f}% chance late<extra></extra>"))
                fig.add_hline(y=base * 100, line_dash="dash", line_color=MUTED)
                fig.update_yaxes(title="Chance late (%)", ticksuffix="%")
                fig.update_xaxes(title=f"Departure hour on {route}, {pd.Timestamp(date):%a %d %b}",
                                 type="category")
                st.caption("The same route and date at every hour it flies. Orange = your "
                           "pick; dashed line = average flight. Later departures usually "
                           "inherit more of the day's delay.")
                chart(fig, height=260, legend=False)

            st.subheader("3. Day of operation: warn passengers sooner")
            st.caption("Once the aircraft's previous flight pushes back, its delay is known. "
                       "Enter it to predict this departure's delay. In live use this number "
                       "would come from the airline's ops feed or a flight-status API.")
            y1, y2, y3, y4 = st.columns(4)
            prev_delay = y1.slider("Inbound departed late by (min)", -10, 180, 30, 5,
                                   help="How late the aircraft's previous flight left its gate. "
                                        "Negative = it left early.")
            typ_turn = b["defaults"]["sched_turn"].get((o, d))   # NaN for routes never turned
            typ_turn = 50 if typ_turn is None or pd.isna(typ_turn) else int(
                min(max(typ_turn, 20), 240))
            turn = y2.number_input("Scheduled ground time (min)", 20, 240, typ_turn,
                help=f"Planned minutes between that aircraft arriving and this flight "
                     "departing. Pre-filled with the route's typical value.")
            prev_block = y3.number_input("Inbound scheduled block (min)", 30, 400, 150,
                                         help="Scheduled gate-to-gate length of the inbound "
                                              "flight. Longer flights have more room to make "
                                              "up time.")
            thr = y4.select_slider("Warn when chance >=", [0.2, 0.3, 0.4, 0.5, 0.6, 0.7], 0.5,
                                   format_func=lambda v: f"{v:.0%}",
                                   help="Lower = warn more often and earlier, with more false "
                                        "alarms. See the trade-off table in 'Model performance'.")
            r = predictor.predict_day_of(b, o, d, hour, date, prev_delay, turn, prev_block, thr)
            z1, z2, z3 = st.columns([1, 1, 2])
            z1.metric(f"Chance of departing {LATE}+ min late", f"{r['p_dep_late']:.0%}",
                      border=True, help="Compared with your warning threshold to decide "
                                        "whether to notify.")
            z2.metric("Expected departure delay", f"{max(r['expected_dep_delay'], 0):.0f} min",
                      border=True, help="The model's best single guess, in minutes after "
                                        "schedule.")
            if r["notify"]:
                new_dep = (pd.Timestamp(date) + pd.Timedelta(hours=int(hour))
                           + pd.Timedelta(minutes=max(r["expected_dep_delay"], 0)))
                z3.error(f"**Notify passengers now.** Expected departure about "
                         f"{new_dep:%H:%M} (scheduled in the {int(hour):02d}:00 hour).")
            else:
                z3.success(f"**No notification needed.** The chance is below your "
                           f"{thr:.0%} warning threshold.")
            # how the answer moves with the inbound delay
            sweep = list(range(-10, 181, 10))
            sw = pd.DataFrame([{**predictor.predict_day_of(b, o, d, hour, date, v, turn,
                                                           prev_block, thr), "inbound": v}
                               for v in sweep])
            fig = go.Figure()
            fig.add_scatter(x=sw["inbound"], y=sw["p_dep_late"] * 100, mode="lines",
                            name="Chance departing late", line=dict(color=BLUE, width=2),
                            hovertemplate="Inbound %{x} min late: %{y:.0f}%<extra></extra>")
            fig.add_hline(y=thr * 100, line_dash="dash", line_color=ORANGE,
                          annotation_text="your warning threshold",
                          annotation_position="bottom right")
            fig.add_vline(x=prev_delay, line_color=MUTED, line_dash="dot")
            fig.update_yaxes(title="Chance (%)", ticksuffix="%", range=[0, 100])
            fig.update_xaxes(title="Inbound aircraft departed late by (min)")
            st.caption(f"With {turn} min of scheduled ground time, this is how the warning "
                       "would change as the inbound runs later. The dotted line is your "
                       "input; where the blue line crosses the orange one is when to notify.")
            chart(fig, height=260, legend=False)

        # ---------------- quality
        with p_q:
            st.caption(f"Trained on {m['train_months']}, then tested on {m['test_months']}, "
                       "months the models never saw. Testing on later months is the honest "
                       "way to check a forecast (a random split would leak the future).")
            q1, q2, q3, q4 = st.columns(4)
            q1.metric("Plan-ahead score (AUC)", f"{a_m['auc']:.3f}",
                      f"{a_m['auc'] - a_m['auc_baseline_cell_rate']:+.3f} vs simple rule",
                      help="How well the model ranks late flights above on-time ones. 0.5 = "
                           "coin flip, 1.0 = perfect. Simple rule = each route x hour's past "
                           "late rate.")
            q2.metric("Plan-ahead error (Brier)", f"{a_m['brier']:.3f}",
                      f"{a_m['brier'] - a_m['brier_baseline_cell_rate']:+.3f} vs simple rule",
                      delta_color="inverse",
                      help="Average squared gap between predicted chance and what happened. "
                           "Lower is better.")
            q3.metric("Day-of score (AUC)", f"{d_m['auc']:.3f}",
                      help="Ranks late departures above on-time ones once the inbound "
                           "aircraft's delay is known.")
            q4.metric("Day-of delay error", f"{d_m['mae_min']:.1f} min",
                      f"{d_m['mae_min'] - d_m['mae_naive_min']:+.1f} vs rule of thumb",
                      delta_color="inverse",
                      help=f"Average miss in minutes. Rule of thumb = inbound delay minus "
                           f"spare ground time: {d_m['mae_naive_min']:.1f} min. Always "
                           f"guessing on time: {d_m['mae_zero_min']:.1f} min.")

            c_a, c_b = st.columns(2, gap="large")
            with c_a:
                cal = pd.DataFrame(a_m.get("calibration", []))
                st.markdown("**Can you trust the percentages?**")
                if cal.empty:
                    st.info("Retrain (`python -m fpp train`) to add the calibration check.")
                else:
                    st.caption("Test flights split into 10 equal groups by predicted chance. "
                               "If the dots sit on the diagonal, '30%' really means about 3 "
                               "in 10 were late.")
                    fig = go.Figure()
                    fig.add_scatter(x=[0, 100], y=[0, 100], mode="lines", name="Perfect",
                                    line=dict(color=MUTED, dash="dash"), hoverinfo="skip")
                    fig.add_scatter(x=cal["predicted"] * 100, y=cal["observed"] * 100,
                                    mode="lines+markers", name="Model",
                                    marker=dict(size=9, color=BLUE), line=dict(color=BLUE),
                                    customdata=cal["flights"],
                                    hovertemplate="Predicted %{x:.0f}% → actually %{y:.0f}% "
                                                  "late<br>%{customdata:,} flights<extra></extra>")
                    hi = float(max(cal["predicted"].max(), cal["observed"].max()) * 100) + 5
                    fig.update_xaxes(title="Predicted chance late (%)", range=[0, hi],
                                     ticksuffix="%")
                    fig.update_yaxes(title="Actually late (%)", range=[0, hi], ticksuffix="%")
                    chart(fig, height=320)
            with c_b:
                mon = pd.DataFrame(a_m.get("monthly", []))
                st.markdown("**Does it track month-to-month swings?**")
                if mon.empty:
                    st.info("Retrain to add the monthly check.")
                else:
                    st.caption("Average predicted chance vs the real late share, per test "
                               "month. Schedule facts can't see a stormy month coming, so "
                               "gaps here are mostly weather and traffic.")
                    mon["month"] = pd.to_datetime(mon["period"] + "-01")
                    fig = go.Figure()
                    fig.add_bar(x=mon["month"], y=mon["observed"] * 100, name="Actually late",
                                marker_color="#cdd9ea",
                                hovertemplate="%{x|%b %Y}: %{y:.1f}% late<extra></extra>")
                    fig.add_scatter(x=mon["month"], y=mon["predicted"] * 100,
                                    mode="lines+markers", name="Predicted",
                                    line=dict(color=ORANGE, width=2),
                                    hovertemplate="%{x|%b %Y}: %{y:.1f}% predicted<extra></extra>")
                    fig.update_yaxes(title="Late arrivals (%)", ticksuffix="%")
                    fig.update_xaxes(title=None, tickformat="%b %Y")
                    chart(fig, height=320)

            imp_cols = st.columns(2, gap="large")
            for col_, (name, imp) in zip(imp_cols, [("Plan ahead", a_m.get("importance")),
                                                    ("Day of operation", d_m.get("importance"))]):
                with col_:
                    st.markdown(f"**What the {name.lower()} model leans on**")
                    if not imp:
                        st.info("Retrain to add feature importance.")
                        continue
                    st.caption("Drop in score when that input is scrambled. Bigger = "
                               "more important.")
                    fi = (pd.DataFrame({"feature": list(imp), "value": list(imp.values())})
                            .assign(feature=lambda t: t["feature"].map(FEATURE_LABEL)
                                    .fillna(t["feature"]))
                            .sort_values("value"))
                    fig = go.Figure(go.Bar(x=fi["value"], y=fi["feature"], orientation="h",
                                           marker_color=BLUE,
                                           hovertemplate="%{y}: %{x:.3f}<extra></extra>"))
                    fig.update_xaxes(title="Drop in AUC")
                    fig.update_yaxes(title=None)
                    chart(fig, height=40 + 28 * len(fi), legend=False)

            st.markdown("**Warning trade-off (day-of model)**")
            st.caption("Each row is one choice of warning threshold, measured on the test months.")
            th = pd.DataFrame(d_m["thresholds"])
            st.dataframe(
                th.style.format({"threshold": "{:.0%}", "warnings": "{:,}", "recall": "{:.0%}",
                                 "precision": "{:.0%}", "median_lead_min": "{:.0f}"}, na_rep="—"),
                hide_index=True, use_container_width=True,
                column_config={
                    "threshold": st.column_config.Column(
                        "Warn when chance ≥", help="The threshold slider in 'Single flight'."),
                    "warnings": st.column_config.Column(
                        "Warnings sent", help="Flights that would have triggered a warning."),
                    "recall": st.column_config.Column(
                        "Late flights caught", help="Of flights that really departed late, "
                        "the share that got a warning (recall)."),
                    "precision": st.column_config.Column(
                        "Warnings that were right", help="Of warnings sent, the share where "
                        "the flight really departed late (precision)."),
                    "median_lead_min": st.column_config.Column(
                        "Typical advance notice (min)", help="Median minutes between the "
                        "inbound pushing back and this flight's scheduled departure, for "
                        "correctly warned flights."),
                })

# ---------------------------------------------------------------- data explorer
EXPLORE_MAX_ROWS = 250_000
FLIGHT_COLS = ["flight_date", "flight_number", "tail_number", "origin", "dest",
               "crs_dep_time", "dep_time", "dep_delay", "crs_arr_time", "arr_time",
               "arr_delay", "crs_elapsed", "actual_elapsed", "distance", "cancelled",
               "cancellation_code", "diverted", "carrier_delay", "weather_delay",
               "nas_delay", "security_delay", "late_aircraft_delay"]


@st.cache_data(ttl=600, show_spinner="Querying flights...")
def explore_flights(start, end, origins, dests, h0, h1, status):
    where = ["period BETWEEN ? AND ?", "crs_dep_time BETWEEN ? AND ?"]
    params = [start, end, h0 * 100, h1 * 100 + 59]
    if origins:
        where.append(f"origin IN ({','.join('?' * len(origins))})")
        params += list(origins)
    if dests:
        where.append(f"dest IN ({','.join('?' * len(dests))})")
        params += list(dests)
    if status == "Completed only":
        where.append("cancelled = 0 AND diverted = 0")
    elif status == f"Late only ({LATE}+ min)":
        where.append(f"cancelled = 0 AND diverted = 0 AND arr_delay >= {LATE}")
    elif status == "Cancelled or diverted":
        where.append("(cancelled = 1 OR diverted = 1)")
    sql = (f"SELECT period, {', '.join(FLIGHT_COLS)} FROM flights WHERE {' AND '.join(where)} "
           f"ORDER BY flight_date, crs_dep_time LIMIT {EXPLORE_MAX_ROWS + 1}")
    return db.read_sql(sql, params=tuple(params))


@st.cache_data(ttl=600, show_spinner=False)
def explore_csv(*filters) -> bytes:
    """CSV bytes for the explorer download, cached on the same filters as the query."""
    return explore_flights(*filters).head(EXPLORE_MAX_ROWS).to_csv(index=False).encode("utf-8")


@st.cache_data(ttl=600, show_spinner="Building the workbook...")
def workbook_bytes(as_of_):
    tables = export.tables_for(as_of_)
    buf = io.BytesIO()
    export.write_workbook(tables, export.dictionary_for(tables), buf, is_synth)
    return buf.getvalue()


with tab_explore:
    st.markdown(
        "Every flight the pipeline loaded, ready to slice and take away. Pick filters, check "
        "the summary, then **download exactly the rows you need**. The tables behind this "
        "brief are one click away as an Excel workbook at the bottom.")
    periods_all = loads["period"].tolist()
    rm_all = route_months()
    with st.container(border=True):
        e1, e2, e3 = st.columns([2, 1.4, 1.4])
        rng = e1.select_slider("Months", periods_all,
                               value=(periods_all[max(0, len(periods_all) - 3)], periods_all[-1]),
                               format_func=lambda p_: pd.Period(p_, freq="M").strftime("%b %Y"))
        orig_opts = sorted(rm_all["origin"].unique())
        dest_opts = sorted(rm_all["dest"].unique())
        e_or = e2.multiselect("From", orig_opts, placeholder="Any origin")
        e_de = e3.multiselect("To", dest_opts, placeholder="Any destination")
        e4, e5 = st.columns([2, 2.8])
        hrs_sel = e4.slider("Scheduled departure hour", 0, 23, (0, 23),
                            help="Local time at the origin airport.")
        status = e5.radio("Flights", ["All", "Completed only", f"Late only ({LATE}+ min)",
                                      "Cancelled or diverted"], horizontal=True)

    ex_filters = (rng[0], rng[1], tuple(e_or), tuple(e_de), hrs_sel[0], hrs_sel[1], status)
    ex = explore_flights(*ex_filters)
    truncated = len(ex) > EXPLORE_MAX_ROWS
    ex = ex.head(EXPLORE_MAX_ROWS)
    if ex.empty:
        st.info("No flights match these filters.")
    else:
        done_ = ex[(ex["cancelled"] == 0) & (ex["diverted"] == 0) & ex["arr_delay"].notna()]
        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric("Flights", f"{len(ex):,}" + ("+" if truncated else ""))
        s2.metric("On time", f"{(done_['arr_delay'] < LATE).mean():.1%}" if len(done_) else "n/a",
                  help=f"Completed flights arriving less than {LATE} min late.")
        s3.metric("Median arrival delay", f"{done_['arr_delay'].median():+.0f} min"
                  if len(done_) else "n/a", help="Negative = early.")
        s4.metric("Avg block vs schedule", f"{(done_['actual_elapsed'] - done_['crs_elapsed']).mean():+.1f} min"
                  if len(done_) else "n/a", help="Actual minus scheduled gate-to-gate time.")
        s5.metric("Cancelled", f"{ex['cancelled'].mean():.1%}")
        if truncated:
            st.warning(f"Showing and downloading the first {EXPLORE_MAX_ROWS:,} rows. Narrow "
                       "the filters (fewer months or routes) to get everything.")

        v1, v2 = st.columns([3, 2], gap="large")
        with v1:
            st.markdown("**Arrival delay distribution**")
            dl = done_["arr_delay"].clip(-60, 240)
            fig = go.Figure(go.Histogram(x=dl, xbins=dict(start=-60, end=240, size=5),
                                         marker_color=BLUE,
                                         hovertemplate="%{x} min: %{y:,} flights<extra></extra>"))
            fig.add_vline(x=LATE, line_dash="dash", line_color=ORANGE,
                          annotation_text=f"late ({LATE}+ min)", annotation_position="top right")
            fig.update_xaxes(title="Arrival delay (min, clipped to −60…240)")
            fig.update_yaxes(title="Flights", tickformat=",")
            fig.update_layout(bargap=0.05)
            chart(fig, height=280, legend=False)
        with v2:
            st.markdown("**Reported delay causes**")
            cz = (ex[list(config.CAUSE_COLUMNS)].apply(pd.to_numeric, errors="coerce").fillna(0).sum()
                    .rename(config.CAUSE_COLUMNS).reindex(list(CAUSE_COLORS)))
            if cz.sum() > 0:
                share_ = cz / cz.sum()
                fig = go.Figure(go.Pie(labels=cz.index, values=cz.values, hole=0.55, sort=False,
                                       text=[f"{s:.0%}" if s >= 0.04 else "" for s in share_],
                                       textinfo="text",
                                       marker=dict(colors=[CAUSE_COLORS[c] for c in cz.index]),
                                       hovertemplate="%{label}: %{value:,.0f} min (%{percent})"
                                                     "<extra></extra>"))
                chart(fig, height=280)
                st.caption("As reported by the airline.")
            else:
                st.info("No reported delay minutes in this selection.")

        st.markdown("**Flights**")
        st.dataframe(ex.head(2000), hide_index=True, use_container_width=True, height=320,
                     column_config={
                         "crs_dep_time": st.column_config.NumberColumn("Sched dep", format="%04d"),
                         "dep_time": st.column_config.NumberColumn("Dep", format="%04d"),
                         "crs_arr_time": st.column_config.NumberColumn("Sched arr", format="%04d"),
                         "arr_time": st.column_config.NumberColumn("Arr", format="%04d"),
                         "flight_number": st.column_config.NumberColumn("Flight", format="%d"),
                     })
        st.caption(f"Previewing {min(len(ex), 2000):,} of {len(ex):,} rows. Times are local "
                   "HHMM; delays and block times are in minutes. The download has every row.")
        d1_, d2_ = st.columns(2)
        csv_key = ("csv_ready",) + tuple(map(str, ex_filters))
        if st.session_state.get("csv_ready") == csv_key:
            d1_.download_button(f"Download these {len(ex):,} flights (CSV)",
                                explore_csv(*ex_filters),
                                f"flights_{rng[0]}_{rng[1]}.csv", "text/csv",
                                icon=":material/download:", type="primary",
                                use_container_width=True)
        elif d1_.button(f"Prepare CSV of these {len(ex):,} flights", icon=":material/description:",
                        use_container_width=True):
            st.session_state["csv_ready"] = csv_key
            st.rerun()
        rm_sel = rm_all[rm_all["period"].between(rng[0], rng[1])]
        if e_or:
            rm_sel = rm_sel[rm_sel["origin"].isin(e_or)]
        if e_de:
            rm_sel = rm_sel[rm_sel["dest"].isin(e_de)]
        d2_.download_button(f"Route × month summary ({len(rm_sel):,} rows, CSV)",
                            rm_sel.to_csv(index=False).encode("utf-8"),
                            f"route_by_month_{rng[0]}_{rng[1]}.csv", "text/csv",
                            use_container_width=True,
                            help="One row per route per month: flights, on-time, cancellations, "
                                 "average block gap and reported cause minutes. Ignores the "
                                 "hour and status filters.")

    st.divider()
    st.subheader(f"Take the whole brief for {month_label(as_of)} to Excel")
    st.caption("One workbook: recommendations, every line (including held-back ones), route x "
               "hour and route statistics, hub turns, route x month trends, data loads, and a "
               "dictionary sheet explaining every column. Same as `python -m fpp export`.")
    w1, w2 = st.columns([1, 2])
    try:
        if st.session_state.get("wb_ready") == as_of:
            w1.download_button("Download Excel workbook", workbook_bytes(as_of),
                               f"padding_planner_{as_of}.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               icon=":material/download:", use_container_width=True,
                               type="primary")
        elif w1.button("Prepare Excel workbook", icon=":material/table_view:",
                       use_container_width=True, type="primary"):
            st.session_state["wb_ready"] = as_of
            st.rerun()
    except ImportError:
        w1.info("Install `openpyxl` (`pip install -r requirements.txt`) for Excel export.")
    with w2.expander("Data dictionary: what every exported column means"):
        st.dataframe(pd.DataFrame({"column": list(export.DICTIONARY),
                                   "description": list(export.DICTIONARY.values())}),
                     hide_index=True, use_container_width=True, height=300)

# ---------------------------------------------------------------- data loads
with tab_data:
    lc1, lc2 = st.columns([4, 1], vertical_alignment="center")
    lc1.markdown(f"**Newest month loaded: {month_label(loads['period'].max())}.** BTS posts "
                 "each month about two months late. "
                 + ("This hosted copy holds the 12 months behind the published brief; new "
                    "months are loaded, checked and approved on the planner's computer first."
                    if READ_ONLY else
                    "Add the next one by uploading the BTS file or downloading it straight "
                    "from BTS; the brief is rebuilt automatically."))
    if not READ_ONLY and lc2.button("Load new month", icon=":material/upload:",
                                    key="load_from_data_tab", type="primary",
                                    use_container_width=True):
        load_month_dialog()
    st.markdown(
        "One row per month of BTS data loaded. Use this tab to confirm **nothing is missing "
        "and the numbers match the official source** before trusting the brief.")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Months loaded", len(loads), border=True,
              help=f"The brief needs at least {config.WINDOW_MONTHS}; the delay models use all of them.")
    d2.metric("Range", f"{loads['period'].min()} to {loads['period'].max()}" if len(loads)
              else "n/a", border=True, help="First and last month in the database.")
    d3.metric(f"{CARRIER} flights at {HUB}", f"{int(loads['rows_loaded'].sum()):,}", border=True,
              help="Total flights kept for analysis across all loaded months.")
    d4.metric("Brief run time", f"{runs['seconds'].iloc[0]:.0f} s" if len(runs) else "n/a",
              border=True, help="How long the Analyst, Planner and Reviewer took to produce "
                                "this month's brief.")
    n_warn = int((loads["warnings"].fillna("") != "").sum())
    if n_warn:
        st.warning(f"{n_warn} month(s) loaded with warnings. See the Warnings column.")
    else:
        st.success("No load warnings: every month's row counts looked normal.")

    atcr_path = ROOT / "data" / "reference" / "atcr_aa_ontime.csv"
    data_cols = ["period", "rows_in_file", "rows_carrier", "carrier_ontime_pct", "rows_loaded",
                 "rows_rejected", "hub_ontime_pct"]
    if atcr_path.exists():
        atcr = pd.read_csv(atcr_path, dtype={"period": str})
        loads = loads.merge(atcr, on="period", how="left")
        if loads["atcr_aa_ontime_pct"].notna().any():
            loads["atcr_diff_pts"] = loads["carrier_ontime_pct"] - loads["atcr_aa_ontime_pct"]
            data_cols += ["atcr_aa_ontime_pct", "atcr_diff_pts"]
            bad = loads[loads["atcr_diff_pts"].abs() > 1.0]
            if not bad.empty:
                st.warning(f"{len(bad)} month(s) differ from ATCR by more than 1 point: "
                           + ", ".join(bad["period"]))
        else:
            st.info(f"**Optional cross-check not filled in yet.** Type {CARRIER}'s system-wide "
                    "on-time % from DOT's Air Travel Consumer Report into "
                    f"`{atcr_path.relative_to(ROOT)}` and this tab will compare it with our "
                    f"'{COLS['carrier_ontime_pct'][0]}' column.")
    data_cols += ["warnings", "loaded_at"]
    table(loads.sort_values("period", ascending=False), data_cols,
          {"rows_in_file": "{:,}", "rows_carrier": "{:,}", "rows_loaded": "{:,}",
           "rows_rejected": "{:,.0f}", "carrier_ontime_pct": "{:.1f}", "hub_ontime_pct": "{:.1f}",
           "atcr_aa_ontime_pct": "{:.1f}", "atcr_diff_pts": "{:+.1f}"}, height=320)
    column_guide(data_cols)

    st.subheader("Flights loaded per month")
    st.caption("A sudden drop would mean a partial or broken file.")
    fig = px.bar(loads, x="period", y="rows_loaded", color_discrete_sequence=[BLUE])
    fig.update_traces(hovertemplate="%{x}: %{y:,} flights<extra></extra>")
    fig.update_yaxes(title=f"{CARRIER} flights at {HUB}", tickformat=",")
    fig.update_xaxes(title=None, type="category")
    chart(fig, height=280, legend=False)

st.markdown(
    '<div class="fpp-footer"><div><b>Source:</b> U.S. Bureau of Transportation Statistics, '
    'Reporting Carrier On-Time Performance (TranStats). Delay causes are as reported by the '
    f'airline.</div><div><b>Cost basis:</b> ${COST} per aircraft minute (A4A 2025, from DOT '
    'Form 41).</div><div>' + PRODUCT + ' · independent analysis; not affiliated with '
    'American Airlines.</div></div>', unsafe_allow_html=True)
