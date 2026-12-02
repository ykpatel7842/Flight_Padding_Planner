# Methodology

All numbers referenced here are set in `src/fpp/config.py`.

## Scope and window

- AA flights with origin or destination DFW.
- Each monthly brief uses the trailing 12 months ending at the brief month (`WINDOW_MONTHS`).
- History target: 36 months (`HISTORY_MONTHS`), which allows replays across 2 years.

## Definitions

| Term | Definition |
|---|---|
| Completed flight | not cancelled, not diverted, has actual elapsed time and arrival delay |
| On time | arrival delay < 15 min (BTS, gate arrival) |
| Block time | gate-to-gate minutes. Scheduled = `CRSElapsedTime`, actual = `ActualElapsedTime` |
| Block gap | actual - scheduled block (positive = schedule too tight) |
| Cell | (origin, dest, bucket) at one of three levels |
| Bucket | `route_hour`: scheduled departure hour (local). `route_daypart`: early 00-08, midday 09-13, afternoon 14-17, evening 18-23. `route`: all |
| Current scheduled block | median scheduled block in the cell's latest month (the schedule may have changed during the window) |
| Controllable share | (carrier + late-aircraft minutes) / all cause minutes, as reported |

## Planner

**Add block.** Proposed block = 70th percentile of actual block time in the cell
(`TARGET_PERCENTILE`). If proposed - current >= 3 min (`MIN_ADJUSTMENT_MIN`),
recommend adding the difference, capped at 30 min (`MAX_ADD_MIN`).

**Trim block.** If current - 90th percentile actual >= 3 min *and* on-time rate
>= 85% (`TRIM_PERCENTILE`, `TRIM_MIN_ONTIME`), recommend trimming. Trimming
uses a higher percentile than adding because cutting too much causes delays.

**Turn buffer** (DFW, by outbound departure hour). Each flight into DFW is paired
with the same tail's next scheduled DFW departure that day. Pairs are kept only if
both legs operated (not cancelled or diverted) and the scheduled ground time is
1-240 min (`MAX_TURN_MIN`); longer gaps are layovers. A turn has *propagated* if
the inbound was late (>= 15) and the outbound shows late-aircraft delay. If
propagated turns / late inbounds >= 40% (`TURN_MIN_PROPAGATION`), recommend a
buffer equal to the 70th percentile of late-aircraft minutes on propagated turns,
capped at 15 min (`TURN_MAX_BUFFER`).

**Impact simulation.** Adding X minutes to the scheduled block moves the scheduled
arrival X minutes later, so each completed flight's arrival delay drops by X:

- late flights avoided = #(d >= 15) - #(d - X >= 15)
- delay minutes avoided = sum(max(d, 0)) - sum(max(d - X, 0))
- scheduled minutes added = X * flights

All are reported per month.

**Worth adding?** An addition (block or turn buffer) is only recommended if the
delay minutes it avoids are at least equal to the scheduled minutes it adds, so it pays
for itself (`MIN_PAD_UTILIZATION` = 1.0). Otherwise it becomes "no change". Until 1 Dec 2026
the bar was 25%; at that bar ~98% of recommended fixes lost money and recommendations
from Mar 2026 lost $1.26M over Apr-Sep 2026 flights, against +$974k at 1.0
(`decisions.md`).

**Value** ($/month, at $98.41/min). One formula covers every kind:
`net = (delay minutes avoided - scheduled minutes added) * cost`, stored as
`delay_value_usd`, `sched_cost_usd` and `value_per_month_usd`. For trims both
terms are negative: minutes freed, delay added. Net counts every added
scheduled minute as full aircraft cost (and every freed minute as full saving), so
most possible delay fixes are net negative and are not recommended.

**Ranking.** All recommended lines (trims, fixes, turn buffers) in one list, ranked
by net value per month, highest first. `fpp verify` checks the order and that no
recommended line has a negative net value. Cause codes are *not* used to rank,
because the airline picks them itself. The ranking rests on the time gap, and
the controllable share is shown as evidence.

**Coarse lines.** When flights are kicked back and regrouped, the new line covers
only the departure hours that failed (column `hours`, e.g. `block:DFW-LGA:afternoon[14]`).
It never covers hours that already passed at a finer level. Evaluation uses
`hours` to match flights.

**Cells no longer flown.** A cell with no flights in the brief month gets "no
change", since the route or time is out of the current schedule.

## Reviewer loop

```
round 1: Planner builds route_hour cells from all flights
         Reviewer: pass if months_covered >= 12 and flights >= 100 and numbers sane
round 2: flights from failed cells regrouped at route_daypart -> review
round 3: still-failed flights regrouped at route -> review
leftover: status = "not enough evidence"
```

Every flight lands in exactly one final line (tested). Set `REVIEW_MAX_ROUNDS = 2`
to use the proposal's fallback for reduced scope.

Statuses: `recommended`, `no change` (passed review, change below 3 min), `not enough evidence`.

## Evaluation

**Replay accuracy** (`evaluate.replay`). For each month M with 12 months behind it
and 3 ahead: take our top 10 *add block* lines using data <= M. A line is a *hit*
if its flights in M+1..M+3 have a higher late rate than all hub flights in those
months. The baseline is the 10 route x hour cells with the worst on-time rate in
month M alone (>= 20 completed flights), scored the same way. Report the mean hit
rate for each. The target will be set after the first real replay.

First real replay (22 months, 2024-08..2026-05, `output/replay_real.txt`): model
86.8% vs baseline 91.4%. The baseline wins on this measure. That is not
surprising: the replay scores *late rate*, which is exactly what the baseline
sorts on, while the Planner ranks by *delay minutes a block change removes*
(volume x size of the gap). The two months where the model dropped to 60%
(2026-04, 2026-05) are worth a look before setting a target.

**Simulated value** (`evaluate.simulated_value`). Recommendations come from the
window ending 6 months before the last loaded month. They are applied to the
following 6 months of flights (out-of-sample), and adds and trims are reported
separately. `net_value_usd` counts every scheduled minute as cost, which is the
most pessimistic view of adding time.

**Time to brief.** Total run time is in every brief and `run_log`. Target: < 15 minutes.

**ATCR cross-check.** Enter DOT's AA on-time % per month in
`data/reference/atcr_aa_ontime.csv`. The dashboard's Data loads tab compares it with
`load_log.carrier_ontime_pct` (AA system-wide, before the DFW filter) and warns
on differences over 1 point.

## Delay prediction (dashboard Predict tab, `src/fpp/predictor.py`)

This goes beyond the proposal. It adds forward-looking use of the same data.
Train it with `python -m fpp train`. Both models are scikit-learn
gradient-boosted trees, trained on all months except the last 6 and tested on
those 6.

| Model | Predicts | Inputs | Baseline |
|---|---|---|---|
| Plan ahead | P(arrival >= 15 min late) | route, departure hour, day of week, month, scheduled block, distance, from-hub flag | route x hour historical late rate (training months) |
| Day of | departure delay (minutes) and P(departure >= 15 late) | the above + previous leg's departure delay, scheduled ground time, previous leg's scheduled block | `max(0, inbound delay - (ground time - 40))`, and "always on time" |

**Previous leg** = same tail, same day, landing at this flight's origin, not
cancelled, with ground time 1-240 min.

**Lead time** = scheduled departure - the moment the inbound actually pushed
back. Both are on the origin airport's clock: inbound pushback = inbound
scheduled arrival + arrival delay - actual block. This is how much earlier
passengers could be told once the inbound's delay is known.

**Warning threshold.** A warning goes out when P(late) >= threshold or the
predicted delay is >= 15 min. The metrics list recall, precision and median
lead time at thresholds 0.2-0.7, so the team can pick its own trade-off.

**Next-month outlook** (`predictor.forecast`, `python -m fpp forecast`, Predict ->
Next-month outlook). The plan-ahead model scores every route x departure hour
flown in the last 3 loaded months, on every day of the target month. Per cell it
reports the mean chance of arriving late, the worst day, and expected late
flights = mean chance x average flights per month over those 3 months (assumes
the recent schedule repeats). The dashboard marks cells already covered by a
delay fix in the selected brief, so the outlook and the brief can be read together.

**Model checks** (stored in the model file, shown under "How good are the models?"):
- *Calibration*: test flights in 10 equal-count bins by predicted chance;
  predicted vs observed late share per bin.
- *Monthly tracking*: mean predicted vs actual late share per test month.
- *Permutation importance*: drop in AUC when one input is shuffled, on a
  20,000-flight sample of the test months.

**Limits.** BTS data is monthly and historical, so live use needs a real-time
source for the inbound's pushback (airline ops system or a flight-status API).
The model needs only that one number. Weather forecasts and ATC programs are
not inputs.

## Evidence rule note

`REVIEW_MIN_MONTHS` (12) equals `WINDOW_MONTHS` (12), so seasonal routes and
routes started within the last year can never pass review at any level. They
always end as "not enough evidence". This matches the proposal and is meant to
be revisited during testing.

## Known simplifications

- Turn buffers are not yet included in the simulated-value evaluation (block changes only).
- Turn buffers assume all late-aircraft minutes on a turn can be absorbed by ground time.
- Hub turn pairs with a scheduled ground time of 0 or less are dropped. These are
  almost always tail swaps (the aircraft's next departure was scheduled before it
  landed). In the 2026-08 window that is about 7,200 pairs, against 110,873 kept.
  Swaps happen most on disrupted days, so propagation rates may be understated.

- A block change only shifts the scheduled arrival. Knock-on effects on the
  aircraft's next flight and on crew legality are not modelled.
- Turn analysis only looks at DFW (the hub), not outstation turns.
- Synthetic data puts all airports in one time zone. Real BTS elapsed times are
  already time-zone corrected.
