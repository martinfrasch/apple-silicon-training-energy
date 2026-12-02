# Measuring training energy on Apple silicon: pre-specification (v4, 2026-11-21)

Scope agreed with the author (2026-11-15): an instrument study of the Apple-silicon approach only. It uses a generic public model on synthetic data. It contains no participant data.

v2 answers the independent methods review of v1 (Fable, 2026-11-15; five blocking items B1–B5, S1–S11). v3 answers the second independent review, made on the first dry run with the external meter (`claudedocs/reviews/ENERGY_FABLE_REVIEW_2026-11-20.md`): per-session clock with a tolerance, GPU contamination rule with spare sessions, interior-based wall measures, thermal sampler, one continuous run, display and indexing settings. The author approved the session count, primary measure, margin, exclusion threshold and temperature-gated cold start on 2026-11-15; items still open are marked **[author]**.

v4 (2026-11-21, before any confirmatory session) answers the two-session rehearsal of 2026-11-20 (non-confirmatory; `<work>/run.noindex/rehearsal_2026-11-20/warmup_analysis.json`). The author approved the changes on 2026-11-21:
- the temperature gate never released: both sessions reached the 2400 s cap at 32.0 and 32.9 °C, against the run-start reference, so the gate made every session a 40 min hold. v4 uses a fixed 1500 s cool-down, with the die temperature recorded every 30 s (reference `meta.starts[0].ref_die_C` = 25.159 °C); <!-- src: <work>/run.noindex/rehearsal_2026-11-20/spans.json -->
- the die temperature at span start rose over the first spans and levelled off at the fourth (session 1: 44.0, 51.3, 56.5, 58.9 °C; session 2: 45.0, 52.3, 57.4, 59.3 °C), so one warm-up span leaves most of the transient in the measured spans. v4 uses three unmeasured warm-up spans; <!-- src: <work>/run.noindex/rehearsal_2026-11-20/spans.json -->
- the Acronis product was uninstalled before the run. Any remaining Acronis Agent daemons are unloaded or reported per span by the `tasks` sampler (top background process).

## 1. Questions

1. Confirmatory: is the warm-up effect seen in the 2026-11-14 pilot real, and do three unmeasured warm-up spans remove it? (v3: one span; changed after the rehearsal, see v4 note)
2. Validation: how do `powermetrics` energy estimates compare with an external AC meter (Shelly Plug US Gen4), span by span?
3. Exploratory: the same protocol on the NVIDIA workstation with the NVML energy counter.

Method requirement (not a question): span energies are computed from `powermetrics` samples whose times are reconstructed from cumulative sample lengths (§7 gives the pass criterion). v1's question on sub-second spans is dropped; all spans here are about 60 s.

## 2. Origin of the warm-up hypothesis

- In the instrument pilot, the first training item in each of 3 sessions was the lowest-energy training span (post hoc). <!-- src: results/energy_pilot_2026-11-15/session_power.json -->
- A fitted first-item term lowered the residual SD of CPU+GPU net energy from 115 J to 45 J, with an effect of −228 J. <!-- src: results/energy_instrument/warmup_power_channels.json -->
- The effect is present in each channel, with different sizes (all post hoc, model with arm, session and first-item terms): <!-- src: results/energy_instrument/warmup_power_channels.json -->
  - GPU only: −103 J (−1.4 % of span energy), residual SD 17 J;
  - CPU+GPU net of the session baseline: −228 J (−3.1 %), residual SD 45 J;
  - CPU+GPU net of the immediately preceding idle gap: −192 J (−2.7 %), residual SD 99 J.
- A large part of the CPU+GPU effect sits in the CPU channel. The idle gaps after later items also drew more CPU power than the gap after the first item, so part of the CPU effect may be a background or idle-state change rather than a property of the training span. <!-- src: results/energy_pilot_2026-11-15/energy_pilot.json -->
- The first training item was C in session 1 and CE in sessions 2 and 3, so the pilot effect is partly aliased with arm. <!-- src: results/energy_pilot_2026-11-15/energy_pilot.json -->

## 3. Pilot facts used in the design

- Samples: median interval 0.153 s at a requested 100 ms; sample end times reconstructed from cumulative sample lengths fit every stamp, with drift 4.27 ppm. <!-- src: results/energy_pilot_2026-11-15/energy_pilot.json -->
- During training, GPU power dominates; background activity in the idle baselines appeared in the CPU channel (session-1 baseline 4.39 W against 2.51–2.56 W). <!-- src: results/energy_pilot_2026-11-15/energy_pilot.json -->

## 4. Design (confirmatory part)

- **Workload:** `torch.nn.TransformerEncoder`, 6 layers, d_model 512, 8 heads, feed-forward 2048, dropout 0, AdamW, seeded synthetic tensors (batch 64 × 256 tokens), MPS fp32. <!-- code: scripts/energy_instrument/warmup_session.py:45 --> <!-- prov:ok design constants -->
- **Identical work per span:** model and optimizer state are restored to the same initial state before every span, so every span runs the same computation; an identical final loss in every span is a determinism check. <!-- code: scripts/energy_instrument/warmup_session.py:164 -->
- **Burn-in:** an unrecorded burn-in at process start keeps first-ever kernel compilation and allocation out of every recorded span. <!-- code: scripts/energy_instrument/warmup_session.py:123 -->
- **Span:** a fixed number of steps, set once from `--calibrate` to about 60 s and then frozen. Calibration on 2026-11-20 with the final runner: 0.1249 and 0.1258 s/step, i.e. 480 and 477 steps. 480 steps **[approved by the author 2026-11-20]**; the rehearsal checks the realised span length.
- **Session:**
  - cold-start idle: fixed 1500 s (v4; §8), with die temperature recorded every 30 s; <!-- prov:ok design constant -->
  - 60 s idle baseline;
  - condition `warmup`: three unmeasured spans (v4), each preceded by the same 20 s gap;
  - K = 8 measured spans. <!-- prov:ok design constant -->
  - Every span (warm-up or measured) is preceded by an identical 20 s gap. Housekeeping (atomic save, recorder check, loss check) runs at the gap start, then the runner sleeps to a fixed deadline, so span 1 and spans 2–8 have the same preceding sequence. <!-- code: scripts/energy_instrument/warmup_session.py:156 -->
- **Order:** blocked randomisation; each consecutive pair of sessions holds one `warmup` and one `none`, in fixed-seed random order. <!-- code: scripts/energy_instrument/warmup_session.py:100 -->
- **Sessions:** 12 per condition (24 sessions **[approved by the author 2026-11-15]**), plus one spare pair (sessions 25–26, same blocked order), run as one continuous run of about 17 h (author, 2026-11-20; length from v4 settings). Spares are used only to replace excluded sessions (§5). <!-- prov:ok design proposal -->
- **Primary measure:** GPU-only energy per span. It has the lowest pilot noise and is the least exposed to background CPU activity. **[approved by the author 2026-11-15]**
- **Secondary measures:** CPU+GPU(+ANE) energy net of the session's idle baseline; CPU+GPU(+ANE) energy net of the immediately preceding 20 s gap (named sensitivity analysis).
- **Primary estimand:** b, the first-span coefficient of the per-session least-squares fit e_k = a + b·[k = 1] + c·k (k = 1..8), as a fraction of the session's mean span energy. It is unbiased under a linear within-session drift. v1's D = (span 1 − mean of spans 2–8) / mean is reported as secondary; it is biased by −4c under a drift of c per span. <!-- code: scripts/energy_instrument/warmup_power_channels.py:67 -->
- **Test 1 (replication):** in `none` sessions, b < 0, one-sided t over sessions, α = 0.05.
- **Test 2 (removal):** in `warmup` sessions, |b| < margin, TOST, α = 0.05. Margin ±1 % of span energy, about 70 % of the pilot GPU effect. **[approved by the author 2026-11-15]** <!-- prov:ok design margin, for author decision -->
- **Between-condition contrast:** b(none) − b(warmup), with its 95 % confidence interval (Welch), reported beside Test 2, since Test 2 alone does not compare conditions.
- **Unit of analysis:** the measurement session.
- **Reported beside the tests:** the full span-by-span curve per condition and measure; the fitted drift c; idle-baseline power per session; per-span loss.

### 4.1 Power (simulation, `warmup_power_channels.py`)

- Noise from the pilot, per channel, under two models: A (arm + session; conservative, since it counts the first-item effect as noise) and B (adds the post hoc first-item term). Assurance draws the SD from its pilot posterior. Test-1 effect: half the pilot model-B effect of the channel. Drift scenarios 0 and ±0.25 % per span; AR(1) span noise ρ 0 and 0.5. <!-- src: results/energy_instrument/warmup_power_channels.json -->
- GPU only, estimand b, no drift, ρ = 0, K = 8: <!-- src: results/energy_instrument/warmup_power_channels.json -->
  - n = 8 per condition: Test 1 0.58 (A) / 0.98 (B); Test 2 at ±1 % 0.61 (A) / 0.99 (B);
  - n = 12 per condition: Test 1 0.73 (A) / 0.99 (B); Test 2 at ±1 % 0.79 (A) / 1.00 (B).
- CPU+GPU net of the session baseline, estimand b, n = 12, model A: Test 2 at ±1 % 0.12; this measure cannot carry the removal test under conservative noise. <!-- src: results/energy_instrument/warmup_power_channels.json -->
- Estimand D under a drift of −0.25 % per span (GPU only, model A, n = 12): Test 1 0.00, Test 2 at ±1 % 0.05; b under the same drift: 0.73 and 0.79. <!-- src: results/energy_instrument/warmup_power_channels.json -->
- Transfer assumption: span noise in the new design (identical work, state reset) is taken to be no larger than the pilot's (different arms, separate processes, about 68 s spans).
- v1's figures (assurance 0.98 / 0.83 at n = 8) used CPU+GPU with model B and estimand D; they are superseded. <!-- src: results/energy_instrument/warmup_power.json -->

## 5. Exclusions, aborted sessions, decisions

- **Baseline contamination:** a session whose 60 s idle-baseline CPU power exceeds 1.5 × the median baseline of all sessions is excluded from the CPU+GPU measures (not from GPU only) and reported. **[approved by the author 2026-11-15]** <!-- prov:ok design threshold -->
- **GPU contamination:** a session in which the interior (first 5 s and last 3 s removed) of the idle baseline or of any pre-span gap has a mean GPU power above 0.2 W is excluded from all measures. Interiors are used because overlap apportioning gives part of a span's boundary sample to the adjacent idle period. Clean idle periods in the dry run drew 0.00–0.04 W; contaminated ones about 1 W, while 1 W during a 60 s span is about 1.1 % of span energy. Sensitivity analysis: the same tests with GPU-contaminated sessions kept. <!-- prov:ok design threshold --> **[author, recommended 2026-11-20]**
- **Replacement:** each excluded planned session (incomplete, clock criterion failed, thermal warning, GPU contamination) is replaced by the first unused, non-excluded spare of the same condition; if none is left, n for that condition is reduced and reported.
- **Thermal:** a session with a recorded thermal or performance warning level above 0 in `pmset -g therm` at start or end is excluded and reported; output the analysis cannot parse stops the analysis for a manual decision. The `thermal` sampler records thermal pressure per sample (reported per span).
- **Background activity:** per span, the `tasks` sampler's top non-workload process CPU time is reported (powermetrics' own CPU time separately); no exclusion on it (descriptive).
- **Aborted sessions:** the runner keeps every aborted attempt under `attempts` and redoes the session from its start; only the redone session is analysed; aborted attempts are reported. <!-- code: scripts/energy_instrument/warmup_session.py:153 -->
- **Determinism:** a span whose final loss differs from the session's other spans is reported; a non-finite loss aborts the session. <!-- code: scripts/energy_instrument/warmup_session.py:170 -->
- **Multiplicity:** one primary measure and two primary tests, each at α = 0.05, read jointly through the decision table; secondary measures are descriptive.
- **Decision table (primary measure):**
  - Test 1 passes, Test 2 passes: warm-up effect replicated and removed by one warm-up span.
  - Test 1 passes, Test 2 fails: effect replicated, removal not shown; report the between-condition contrast.
  - Test 1 fails, Test 2 passes: pilot effect not replicated; removal moot.
  - Test 1 fails, Test 2 fails: inconclusive; report the curves.
  - An effect in the opposite direction (Test 1 fails and b > 0 is significant, one-sided α = 0.05) has no confirmatory reading and is reported descriptively.
- **Consistency check (descriptive):** mean b in `warmup` sessions against the mean second-span deviation from the fit in `none` sessions; a saturating thermal transient would also produce a non-zero b.

## 6. External meter (Shelly Plug US Gen4)

- Device facts from the user manual (2025, ver. 1.0): 120 VAC 60 Hz; max 15 A / 1800 W; own consumption < 1.5 W; built-in voltmeter, ammeter, power and energy meters and internal temperature sensor; 2.4 GHz Wi-Fi; local web interface and API. The manual states no measurement accuracy or update rate. <!-- prov:ok device specification -->
- Interface (Shelly Gen2+ RPC API): `GET http://<ip>/rpc/Switch.GetStatus?id=0` returns `apower` (W), `voltage`, `current`, `pf`, `freq`, `aenergy.total` (Wh), `aenergy.by_minute` (mWh, last three whole minutes, only with a synced clock) and `aenergy.minute_ts`. No refresh interval or rate limit is documented; digest authentication and an HTTP→HTTPS redirect may be enabled on firmware 2.0.0+. <!-- prov:ok API documentation -->
- **Checks on arrival, before the protocol is frozen:** firmware and auth state; the achievable polling rate and request latency; how often `apower` actually changes (refresh interval); NTP sync; agreement of integrated `apower` with `aenergy.total` over 30 min.
- **Logging:** poll `apower` at the highest stable rate; stamp each reading with the Mac's wall and monotonic clocks before and after the request; integrate polled power per span (one span is about 2 Wh, so a 1 % effect is about 0.02 Wh, below what the energy counter is likely to resolve).
- **Arrival checks done (2026-11-20):** firmware 2.2.0, digest authentication on, `apower` register updates about once per second, request latency 0.10 s median; step test: midpoint delay 1.03–2.30 s, 10–90 % within 0–1.18 s. <!-- src: <work>/shelly/shelly_check.json, <work>/step_test/2026-11-20_151803/step_test.json --> The `aenergy` counter moves in steps of about 0.119 Wh (about 430 J), so it serves only as a whole-run check.
- **Analysis:** the register lags and smears edges, so wall measures use interiors (first 5 s and last 3 s removed) of spans and gaps.
  - Wall energy per span (descriptive): (span-interior mean − preceding-gap-interior mean) × span length; estimand b on it is descriptive.
  - Agreement: (wall span-interior mean − gap-interior mean) / (powermetrics CPU+GPU+ANE span-interior mean − gap-interior mean), as the log ratio with repeated-measures limits of agreement (Bland and Altman 2007; session as the cluster); pairs that cannot be formed are counted and reported. Wall power includes fans and power-supply losses, so agreement is reported as a ratio, not as identity.
  - Sensitivity: the span mean shifted by the meter lag (the shift of 0–5 s that maximises the correlation of wall power with powermetrics power; a lag at the search bound is reported), net of the gap interior.
  - A 30 min check of integrated `apower` against `aenergy` under load is part of the rehearsal.

## 7. Clock reconstruction

- The fit is made per session (idle baseline start to the end of the last gap). Pass criterion: every printed sample stamp lies within the reconstructed sample's [start, end] after the drift-aware fit, to a tolerance of 5 ms (fit margin ≥ −5 ms); the margin of a perfect clock shrinks as the number of samples grows (0.28 ms at 4245 samples in the dry run), so the tolerance bounds the edge error, not the fit. A session that fails is excluded and replaced (§5); there is no fallback timing. <!-- src: <work>/dryrun_2026-11-20/warmup_analysis.json -->
- Boundary samples are apportioned by overlap fraction.
- The runner records wall and monotonic time per span, so clock steps are detectable. <!-- code: scripts/energy_instrument/warmup_session.py:166 -->

## 8. Is 600 s enough to restore a cold chip?

- Pilot probe (no `powermetrics`, apps not quit): one session's load, then 30 min idle, with die temperatures from the IOHID sensors at 1 Hz, read without sudo (`scripts/energy_instrument/mac_temps.py`). Criterion fixed before the run: mean die temperature back within 0.5 °C of the pre-load baseline. <!-- code: scripts/energy_instrument/cooldown_probe.py:5 -->
- Result (pilot): the mean die temperature rose from 28.4 °C at baseline to a peak of 70.6 °C; 600 s after the last span it was still 5.0 °C above baseline (2.1 °C at 900 s, 0.6 °C at 1200 s), and it stayed within 0.5 °C only from 1271 s. **600 s does not restore the cold state.** <!-- src: results/energy_instrument/cooldown_probe.json -->
- Consequences:
  - the 2026-11-14 pilot sessions and v1's design did not start from a cold chip, so the pilot effect is the effect of a partly cooled start;
  - the die temperature swings by about 40 °C within one session, so a within-session drift is expected; the trend-adjusted estimand b (§4) is required, not optional. <!-- src: results/energy_instrument/cooldown_probe.json -->
- Adopted **[approved by the author 2026-11-15]**: temperature-gated cold start. Each session idles at least 600 s and then until the mean die temperature is within 0.5 °C of the reference taken at run start (the Mac idle ≥ 30 min beforehand), capped at 2400 s; the cold-idle length is recorded and reported. <!-- code: scripts/energy_instrument/warmup_session.py:177 --> <!-- prov:ok design proposal -->
- Replaced in v4: the rehearsal never released the gate (see the v4 note), so every session now idles a fixed 1500 s, longer than the 1271 s the probe needed to come within 0.5 °C. Identical cool-down times give every session the same history; the per-session die temperature trace and the temperature at baseline are reported as a check on cold-start equivalence, not used as a gate. <!-- prov:ok design constant -->
- v3 cost estimate (superseded): about 21 min of cooling per session instead of 10 (from the probe), about 35 min per session, so 24 sessions take about 14 h, over two nights. <!-- src: results/energy_instrument/cooldown_probe.json --> <!-- prov:ok design arithmetic -->
- Probe limits: one load–cool cycle, apps not quit, analyst light activity, no `powermetrics`.
- Die temperature is also logged in every confirmatory session, so cold-start equivalence is checked per session.
- Limit: the effect is estimated for 20 s gaps; it is the effect of a 600 s against a 20 s preceding idle.

## 9. NVIDIA workstation (exploratory)

- RTX 2080 Ti, driver 580.178.04. The NVML total-energy counter (mJ) is read through the driver library without extra packages. <!-- code: scripts/energy_instrument/warmup_session.py:70 -->
- Idle check at 1 Hz for 30 s: the counter's rate averaged 6.50 W against a reported power of 6.92 W (largest 1-s difference 1.43 W); the counter updated about every 0.10 s. <!-- src: results/energy_instrument/nvml_check.json -->
- Tight polling woke the GPU from its idle state in a first test, so the runner reads the counter only at span edges, and the counter-versus-power gap is checked again under load.
- Same runner with `--device cuda`; a dry run on the workstation passed. The step count is calibrated there separately.

## 10. Contamination control

- Before each run: `scripts/energy_instrument/quiet_mac.py --quit` (Dropbox, Google Drive, OneDrive, Microsoft Teams, IDrive and Acronis apps; author-approved); `--restore` afterwards. The runner refuses to start without the quiet state file. <!-- code: scripts/energy_instrument/warmup_session.py:131 -->
- Root daemons (IDrive engine, Acronis services including Active Protection) are not stopped by the analyst; the author pauses their schedules for the run window and confirms it; the runner refuses to start without `--services-paused`. <!-- code: scripts/energy_instrument/warmup_session.py:130 -->
- `caffeinate -ims` wraps the run (system awake; the display may sleep); static wallpaper, screen saver off, no screen sharing or remote viewing; `pmset -g` and `pmset -g assertions` recorded at each session's start and end.
- Run outputs and the powermetrics file are written to `<work>/run.noindex/` (excluded from Spotlight indexing).
- The runner refuses a quiet state older than 6 h and refuses to start while any app on the quit list runs; the list includes Mail, Messages, Safari, Chrome, Slack, Calendar, News and Music; running listed apps are recorded per session.
- After a crash, a resume within 20 h of the first start reuses the first start's cold reference temperature (the reference is the mean of 12 reads over 60 s).
- Pre-run checklist for the author (requested 2026-11-20), sent with the cloud reminder and the push at start:
  - pause the IDrive and Acronis schedules (root daemons keep running after their apps quit);
  - pause iCloud Drive sync (no app to quit; `bird`/`cloudd` activity is reported by `quiet_mac.py --check` and the `tasks` sampler);
  - Dropbox and Google Drive are quit by `quiet_mac.py --quit`; confirm they are gone;
  - quit apps that receive incoming data and wake the machine (Mail, Messages, browsers, Slack/Teams, calendar and news apps).
- `powermetrics` records the `tasks` sampler. Before freezing, a 10 min idle check confirms the sample interval and idle power with `tasks` on.
- The analyst runs nothing on the Mac during the run window.

## 11. Commands the author runs with sudo

- Start: `sudo powermetrics -i 100 --samplers cpu_power,gpu_power,ane_power,thermal,tasks -f plist -o <work>/run.noindex/pm_<date>.plist` (about 1.2 MB/s, about 65 GB for the run)
- Stop: `sudo pkill powermetrics`
- Optional: `sudo mdutil -a -i off` before and `sudo mdutil -a -i on` after (Spotlight indexing).

## 12. Still to do before freezing

- Done 2026-11-20: analysis script with synthetic self-test (`scripts/energy_instrument/warmup_analyse.py --selftest`); dry run analysed; Shelly arrival checks and step test; independent review.
- Rehearsal (2 sessions, K = 8, 480 steps, all gates, labelled non-confirmatory): span length, span noise, per-session clock, wall plateau ratio, 30 min `apower` against `aenergy`.
- Margin, session count, primary measure, exclusion threshold and cold-start rule approved 2026-11-15; calibrated step count still to be frozen here. **[author]**
