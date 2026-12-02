# Measuring training energy on Apple silicon: pre-specification v5 (FROZEN r5, 2026-11-22)

FROZEN 2026-11-22 13:30 PST, before the first session of the confirmatory run. The analysis code is at commit 2e748bd (`scripts/energy_instrument/warmup_session.py`, `warmup_analyse.py`, `v5_power.py`); the text is frozen at the commit that adds this note. An 8-session mechanical dry run (50 steps per span, 150 s cool-down) preceded the freeze. It checked only that the runner, the gates and the analysis run end to end; its numbers are not part of any result. Any later change to this document or to the analysis code is a deviation and is reported as such.

Same scope as v4: an instrument study of the Apple-silicon approach, with a generic public model on synthetic data; no participant data.

v5 is a new confirmatory experiment. It follows the v4 confirmatory run (2026-11-21/22, 26 sessions) and does not alter v4 or its result. v4 is frozen at commit f2e2c57: `claudedocs/PREREG_APPLE_ENERGY_INSTRUMENT_2026-11-15_DRAFT.md`.

r2 answers the independent review of r1 (`claudedocs/reviews/ENERGY_FABLE_REVIEW_v5_2026-11-22.md`: blocking items B1–B4 and S1–S8). The author approved the changes on 2026-11-22:
- a single condition with 14 load spans, analysed at several warm-up counts;
- baseline die temperature as a covariate, and a test that tolerates correlated sessions;
- a flatness criterion;
- a positive control;
- no `powermetrics` sample limit;
- a stale-reading guard for the wall meter;
- a background-daemon gate;
- a lead-in session.

r3 answers the re-review of r2 (`claudedocs/reviews/ENERGY_FABLE_REVIEW_v5r2_2026-11-22.md`, R1–R3 and S-a to S-e):
- flatness is now the span range;
- the daemon gate is hard only at run start;
- the decision table is complete;
- the temperature is the mean of the last cool-down readings;
- the power section is re-simulated.

r4 records the author's choice on the temperature range a claim covers (2026-11-22):
- the confirmatory tests must pass at both ends of the observed starting-temperature range, with the fixed SE factor of r3 unchanged;
- the run is lengthened to 60 planned sessions to give that test power over a temperature range like v4's (§4.4);
- the same tests at the run-mean temperature are reported as secondary.

r5 answers the review of r4 (`claudedocs/reviews/ENERGY_FABLE_REVIEW_v5r4_2026-11-22.md`, B1–B4, S1–S9):
- the decision table defines each reading under the both-ends rule (§4.3);
- the power statement is limited to the simulated range, and the effect of a wider day–night range is stated (§4.4);
- the SE-factor figures are those of the primary test at n = 60 (§4.2);
- one rule for aborts, resumes and spares (§4);
- 0 W wall readings are kept as measured values, and the r4 rule that voided intervals touching one is withdrawn (§7, B5, post hoc v4 checks);
- descriptive additions: tests at the third-coldest and third-warmest start, pass intervals, a quadratic term.

## 1. What v4 found

Source: `<work>/run.noindex/warmup_2026-11-21/warmup_analysis.json` <!-- src: <work>/run.noindex/warmup_2026-11-21/warmup_analysis.json -->

- All 26 sessions completed. No session failed the clock, thermal or GPU-contamination checks, so the primary set was sessions 1–24 (12 per condition).
- Four sessions (2, 4, 7, 26) carried the baseline-contamination flag. Under the v4 rules this affects only the CPU measures.
- Primary measure (GPU-only energy per span), estimand b (first-span coefficient of e_k = a + b·[k = 1] + c·k): <!-- src: <work>/run.noindex/warmup_2026-11-21/warmup_analysis.json -->
  - Test 1 passed: mean b in `none` sessions −0.0202, p = 4.4e-16;
  - Test 2 failed: mean b in `warmup` sessions (three warm-up spans) −0.0138, TOST p = 1.0;
  - contrast −0.0064 (95 % CI −0.0073 to −0.0056);
  - pre-specified decision: "effect replicated, removal not shown".
- Mean span curves (span energy / session mean, measured spans 1–8): <!-- src: <work>/run.noindex/warmup_2026-11-21/warmup_analysis.json -->
  - `none`: 0.960, 0.977, 0.992, 1.005, 1.015, 1.019, 1.018, 1.015;
  - `warmup`: 0.991, 1.001, 1.005, 1.004, 1.002, 1.000, 0.999, 0.998.
- Reading (descriptive): energy per span rises, peaks about six spans after the session start, then falls slowly, still falling at the last span recorded. The b model assumes a first-span step plus a straight-line trend, and fits neither the rise nor the peak.
- Wall meter: the reported agreement is affected by a meter fault, so it is not quoted here (§7).

## 2. Post hoc analyses of v4 that shape v5

All post hoc, made after the v4 results were seen.

- **The two v4 conditions ran the same load sequence.**
  - Warm-up and measured spans go through the same runner calls. Mean GPU energy by load-span index (spans counted from the session start, warm-up included) agrees between `none` and `warmup` sessions to within 0.00038 (relative) at load spans 1–8. <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
  - So a "warm-up of w spans" is a choice of which load spans to analyse, not a different treatment.
- **First span against the late level.**
  - P = (e1 − mean(e6, e7, e8)) / session mean, GPU only. <!-- src: <work>/run.noindex/warmup_2026-11-21/posthoc_plateau.json -->
  - Without warm-up: mean −0.0579, SD 0.0015 (n = 12). <!-- src: <work>/run.noindex/warmup_2026-11-21/posthoc_plateau.json -->
  - With three warm-up spans: mean −0.0081, SD 0.0027; TOST at ±0.01 p = 0.016. <!-- src: <work>/run.noindex/warmup_2026-11-21/posthoc_plateau.json -->
    - Sessions 1 (−0.0144) and 3 (−0.0120) were outside the margin. <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
  - Three-span sessions still varied by 0.0142 (mean of max − min) across their eight measured spans, so P near zero does not mean the measured spans are flat. <!-- src: <work>/run.noindex/warmup_2026-11-21/posthoc_plateau.json -->
- **P follows the starting die temperature.**
  - The correlation of P with `die_C_at_baseline` is 0.946 in both conditions, with a slope of 0.0034 per °C in three-span sessions. <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
  - The fitted three-span P crosses −0.01 at 25.9 °C, against a mean starting temperature of 26.45 °C in those sessions. <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
  - The lag-1 autocorrelation of raw P in run order is 0.70 (`none`) and 0.88 (`warmup`). <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
  - With the r3 definitions (§4.1: P divided by the late level; temperature as the mean of the last four cool-down readings), the three-span results are: <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
    - P_3 mean −0.0081 and P_0 mean −0.0569 (−0.0579 when divided by the session mean); <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
    - temperature slope 0.0032 per °C;
    - residual SD 0.00091;
    - residual lag-1 −0.27 and Durbin–Watson 2.47. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
  - The correlation between sessions comes mostly from the temperature drift.
  - The fitted P_3 is −0.0151 at the coldest start (24.4 °C, session 1) and −0.0056 at the warmest (27.4 °C). So whether "three spans suffice" holds depends on the starting temperature. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
- **Flatness.** On v4, the largest deviation from the late level (F) equalled |P| in every session for w = 0–2 and in 7 of 12 for w = 3, so F adds little to P. The span range R_3 averaged 0.0142. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
- **The wall meter froze.** Six episodes in which `apower` and `aenergy.total` were both unchanged for ≥ 60 s, 2009 s in all, some during training spans (for example 15.4 W held through a load). <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
- **Background daemons.** The baseline-contamination flags trace to IDriveDaemon, mediaanalysisd, corespotlightd and FPCKService (per-span `top_background` in `warmup_analysis.json`). IDriveDaemon reappeared in sessions 2–3 after it had been unloaded before the run, so a root daemon can return mid-run.

## 3. Questions

1. Confirmatory (primary): after six unmeasured warm-up spans, is the first measured span within ±1 % of the late level, and is the range of the eight measured spans below 1 % of it, at both ends of the observed range of starting temperatures?
2. Confirmatory (secondary): the same for three warm-up spans, testing the post hoc v4 finding on new data.
3. Positive control: without warm-up, is the first span more than 1 % below the late level?
4. Descriptive: P and flatness for every warm-up count from 0 to 6, and the wall-meter agreement after the stale-reading guard.

## 4. Design

Unchanged from v4 §4:
- workload: Transformer encoder, MPS fp32, 480 steps per span;
- state reset before every span;
- burn-in at process start;
- fixed 1500 s cool-down, with the die temperature logged every 30 s;
- 60 s idle baseline;
- an identical 20 s gap before every span.

Changed:
- **One condition.** Every session runs 14 load spans after the baseline, all recorded and none labelled as warm-up by the runner. <!-- prov:ok design constant -->
- **Lead-in.** Session 0 runs the full protocol and is not analysed, so every analysed session follows another session's cool-down (in v4, session 1 started colder than the rest).
- **Sessions:** lead-in, 60 planned, 2 spares (63 in all), as one continuous run. A planned session that is excluded is replaced by a spare; beyond two exclusions, n is reduced and reported. <!-- prov:ok design constants -->
  - One rule for aborts and crashes: the runner exits; on restart it keeps the aborted attempt on record and reruns the interrupted session index from its start. That rerun follows no cool-down of a completed session, so it is a lead-in (`lead-in:resume`): recorded, not analysed, and counted as an excluded session, which a spare replaces. No session is added. The window for reusing the first start's cold reference is 60 h (v4: 20 h).
  - So each abort uses a spare; from the third, n falls below 60 and is reported.
  - If `powermetrics` stopped, it is restarted to a new file named in the resume; the analysis reads all recordings in time order. The quiet-state age limit applies at the first start only; at a resume the runner still checks that none of the quit apps is running.
  - An aborted session 0 is rerun as session 0.
  - The analysed set is planned sessions 1–60 with each excluded one replaced by the next unused, non-excluded spare. Unused spares are not analysed and do not set T_min or T_max.
- **Analysis windows.** For a warm-up count w, the measured spans are load spans w+1 to w+8. Confirmatory w: 6 (Test A), 3 (Test B), 0 (positive control). Descriptive: w = 1, 2, 4, 5. <!-- prov:ok design constants -->
- **Primary measure:** GPU-only energy per span (unchanged).

### 4.1 Estimands, per session and window

- Late level L_w = mean of load spans w+6, w+7, w+8.
- P_w = e_{w+1} / L_w − 1: first measured span against the late level. This changes from r1, which normalised by the session mean; the v4 values in §2 state both.
- R_w = (max − min of load spans w+1..w+8) / L_w: the range of the measured spans (flatness).
- Descriptive, beside these:
  - F_w = largest |e_k / L_w − 1| over the window (on v4 it mostly equals |P_w|, §2);
  - v4's b and D on the same window;
  - P against a common final level (load spans 12–14) for every w;
  - the slope over the last five measured spans;
  - the full 14-span curve.

### 4.2 Model and test

- **Starting temperature:** T_s is the mean of the last four cool-down readings (the 2 min before the baseline), not a single read.
- For each estimand and window: OLS of the per-session value on T_s, centred on the run mean.
- **Correlated sessions:** every SE from this model is multiplied by a fixed factor √((1 + 0.85)/(1 − 0.85)) = 3.51, the AR(1) variance factor at ρ = 0.85. <!-- prov:ok design constant -->
  - Plain OLS, Newey–West (maxlags 3) and iterated GLS AR(1) all pass too often at the margin at n = 24 (r3 simulation, run-mean test). <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
    - At ρ = 0.6 their false-pass rates are 0.227, 0.173 and 0.121.
    - The fixed factor gives 0.008.
  - For the primary test (both ends, n = 60) the simulated false-pass rate at ρ = 0.85 is 0.013 for P and 0.0145 for R; for the secondary run-mean test it is 0.0795 (§4.4). <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
  - Diagnostics reported: residual lag-1 and lag-2 autocorrelation, Durbin–Watson, residuals against T_s, and a quadratic term in T_s (descriptive).
- **Equivalence (TOST) on P_w:** |P_w| < 0.01, t on n − 2 df, α = 0.05. <!-- prov:ok design margin unchanged from v4 -->
- **Flatness on R_w:** one-sided test that R_w < 0.01, same model and SE, α = 0.05. <!-- prov:ok design margin -->
- **Positive control on P_0:** one-sided test that P_0 < −0.01 at the run-mean temperature, same model and SE, α = 0.05. <!-- prov:ok design margin -->
- **Temperature range of a claim (author's choice, r4):** the equivalence and flatness tests are made at both ends of the observed range of T_s, the coldest and the warmest analysed start. Both ends must pass (an intersection–union test, so no further α correction).
  - A claim is worded "for starting temperatures from x to y °C".
  - The same tests at the run-mean temperature are reported as secondary, with no confirmatory weight.
  - The positive control is tested at the run-mean temperature only; it checks that the transient is present, not its range.
  - The ends are the observed extremes. Passing at both ends of a straight-line fit is passing at every temperature between them.
  - Descriptive, beside the primary:
    - the same tests at the third-coldest and third-warmest analysed start, the leverage of the two end sessions and the gap from each end to its neighbour, so that one isolated start can be seen;
    - pass intervals: the starting temperatures at which the 90 % interval of the fitted P lies inside ±0.01, and at which the upper 90 % bound of R lies below 0.01. These are pointwise, with no confirmatory weight.
- Reported beside each test:
  - the estimate and its 95 % interval (inflated SE);
  - the share of sessions within the margin;
  - the sign of P.

### 4.3 Order of tests and decision table

Fixed sequence, each at α = 0.05: positive control, then Test A (w = 6), then Test B (w = 3) only if A's warm-up is declared sufficient.

All intervals use the inflated SE of §4.2. Readings under the both-ends rule:
- "equivalent" (P) and "flat" (R) mean the test passes at both ends;
- "shown" outside a margin means the 90 % interval lies entirely outside it at one end at least; the end, and for P the sign at that end, are reported (the sign can differ between ends);
- anything else, including one end passing and the other undecided, is "inconclusive".

- **Positive control fails:** the transient without warm-up is smaller than the 1 % margin, or not detected. No confirmatory reading; report descriptively.
- **Positive control passes:**
  - **A:** P_6 equivalent and R_6 < 0.01: six warm-up spans suffice across the observed range of starting temperatures.
  - **A:** P_6 equivalent, R_6 not shown below 0.01:
    - R_6 shown above 0.01: the first span is within 1 % of the late level, but the measured spans are shown not to be flat;
    - otherwise: flatness inconclusive.
    - No sufficiency claim, and Test B is not read confirmatorily.
  - **A:** P_6 not equivalent:
    - non-equivalence shown: six spans do not suffice, with the sign stated (below the late level: still warming; above it: past the peak);
    - otherwise: inconclusive.
    - Either way, Test B is not read confirmatorily.
  - **B** (read only after A passes in full):
    - P_3 equivalent and R_3 < 0.01: three warm-up spans also suffice;
    - non-equivalence or non-flatness shown: six suffice, three do not, with the sign stated;
    - otherwise: six suffice, three inconclusive.
- Four and five warm-up spans are descriptive only, so a "six needed" claim is not made.
- Family-wise error: the fixed sequence keeps the probability of a false sufficiency claim at α = 0.05. A "shown" reading can be made at either end and for P or R, so its error bound is 0.05 for each margin on which the truth lies. <!-- prov:ok design alpha -->

### 4.4 Power

Design aid, `scripts/energy_instrument/v5_power.py` (block `power_n60`, 2000 simulated runs per scenario). <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
- Noise and temperature slopes are from the v4 three-span sessions (P: slope 0.0032 per °C, residual SD 0.00091; R: slope −0.0023 per °C, residual SD 0.00057). <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
- Temperatures are those of v4 sessions 2–25 (25.9–27.5 °C), repeated to n = 60, since the lead-in removes the cold first session.
- AR(1) ρ = 0, 0.6 and 0.85; the model and fixed SE factor of §4.2.
- μ is the true value at the run-mean temperature; a "false pass" puts the true line exactly on the margin at the worse (colder) end.

- **Primary, both ends, n = 60:** <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
  - equivalence on P:
    - power 0.949, 0.881 and 0.863 at μ = −0.005 (ρ = 0, 0.6, 0.85);
    - power 1.0 at μ = 0; 0.884, 0.794 and 0.792 at μ = +0.006;
    - false pass 0.0, 0.0 and 0.013;
  - flatness on R:
    - power 1.0, 0.9985 and 0.9955 at μ = 0.006;
    - power at most 0.0045 at μ = 0.008, because the colder end then sits near the margin;
    - false pass 0.0, 0.001 and 0.0145;
  - with the run 1 °C warmer than v4 and μ = −0.005 at v4's mean: power 1.0; 1 °C colder: 0.0, because the true P at the cold end is then beyond −0.01 (a correct failure, not a lack of power); both at ρ = 0.6 only.
- **Sample size** (both ends, μ = −0.005, ρ = 0): power 0.576, 0.772, 0.958 and 0.986 at n = 36, 48, 60 and 72 (the n = 60 value is an independent draw of the 0.949 scenario above). <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
- **Scope of these numbers.** They hold for v4's temperature range (1.63 °C) and the slopes measured at three warm-up spans. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5r4_review_checks.json -->
  - A day–night run can widen the range. In the reviewer's simulation at ρ = 0.6 and n = 60, as the mean range grows to 2.0, 2.8 and 3.5 °C: <!-- src: <work>/run.noindex/warmup_2026-11-21/v5r4_review_checks.json -->
    - power on P at μ = −0.005 is 0.797, 0.113 and 0.0;
    - power on P at μ = +0.006 is 0.192, 0.001 and 0.0;
    - power on R at μ = 0.006 is 0.976, 0.479 and 0.007.
  - Most of that loss is a correct failure: with the three-span slope, the true line crosses the margin inside the wider range.
  - Post hoc, on the part of the six-span window that v4 recorded (load spans 7–11, 12 sessions), the slope was about +0.0004 per °C for both P and the range, an eighth of the three-span slope, and the partial R_6 averaged 0.0056 (a lower bound, spans 12–14 missing). If that holds, a wider range costs little power. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5r4_review_checks.json -->
- **Secondary, run-mean temperature, n = 60:** power 1.0 at μ = −0.005, 0 and +0.006 at every ρ; false pass 0.0, 0.003 and 0.0795. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5_power.json -->
- n = 24 results of r3 (`power` block) are kept in the same file for comparison. The reviewer's checks are in `scripts/energy_instrument/v5r4_review_checks.py`.
- Limits:
  - the noise and slopes come from 12 post hoc sessions with three warm-up spans; after six spans the slopes may differ;
  - repeating v4's temperatures keeps their range; a two-day run will likely span a wider range, which lowers power at the ends;
  - flatness passes only if the true range at the colder end is below about 0.008; v4's three-span range was 0.0142, so R_6 is the likelier test to fail;
  - with six warm-up spans the first measured span may sit near the peak of the v4 curve, so P_6 can be positive; the scenarios include positive values.

## 5. Exclusions

Unchanged from v4 §5:
- GPU contamination at 0.2 W (all measures);
- thermal warning;
- clock criterion (v4 §7, 5 ms);
- aborted sessions rerun from their start (in v5 the rerun is a resume lead-in, §4);
- determinism;
- baseline contamination at 1.5 × the median (CPU measures only).

New:
- **Daemon gate, hard at run start only.** The runner refuses to start if IDriveDaemon or any Acronis process is running, or if Spotlight indexing is enabled on the data volume (`mdutil -s`).
- **At each session start, record and flag.**
  - The same check, and the Spotlight state, are recorded with the session.
  - A session with a gated daemon present, at its start or during it (from the `tasks` sampler), is flagged and excluded from the CPU and wall measures only.
  - It is not aborted, because the runner cannot unload a root daemon, so a redo could repeat until the run fails. GPU-only P was not affected by the v4 cases.
- The author runs `sudo launchctl disable system/<label>` as well as `bootout` for the IDrive and Acronis daemons before the run, and re-enables them afterwards.
- Other system daemons (mediaanalysisd, corespotlightd, FPCKService) cannot be stopped by the analyst. They are reported per span from the `tasks` sampler, without exclusion.

## 6. Recorder

- `sudo powermetrics -i 100 --samplers cpu_power,gpu_power,ane_power,thermal,tasks -f plist -o …/pm_<date>.plist`, with **no `-n` limit**.
  - In v4 the realised interval was longer than the requested 0.1 s, so a sample limit is not a reliable stop time.
  - The author stops `powermetrics` as soon as the runner exits (push notification).
- The v4 file was 55,839,409,834 bytes. It is compressed with zstd `--long=27` after the analysis, and the original is deleted only after a sha256 round-trip check. <!-- src: <work>/MANIFEST_2026-11-21.md --> <!-- prov:ok approximate duration -->
  - At the v4 rate, a run of about 47 h writes about 135 GB (estimate, not checked). The runner refuses to start with less than 300 GB free on the data volume. <!-- prov:ok design arithmetic and threshold -->
- Run length: 63 sessions of a 1500 s cool-down, a 60 s baseline and 14 span-plus-gap pairs of about 79 s each, about 46.7 h. A resume adds no session (§4), only the restart time. <!-- prov:ok design arithmetic from v4 span timings -->

## 7. Wall meter

As v4 §6, with a stale-reading guard:
- a stretch in which `apower` and `aenergy.total` both stay unchanged for ≥ 30 s is stale (the register normally updates about once a second; v4 stale episodes were ≥ 198 s); <!-- prov:ok design threshold -->
- 0 W readings are kept as measured values; only frozen stretches are voided.
  - Post hoc on v4, 0 W readings came in 6710 runs (longest 60.6 s): 23.5 % of baseline readings, 9.5 % of gap readings and 0.25 % of span readings. <!-- src: <work>/run.noindex/warmup_2026-11-21/review_checks.json -->
  - They agree with the meter's own counter, so they are low idle readings rather than missing values (internal consistency of one meter, not accuracy at about 8 W): over the last 1200 s of the v4 cool-downs, the meter's own energy counter gave 7.99 W, the held-power mean 7.98 W with zeros kept and 11.43 W with them dropped. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5r4_review_checks.json -->
  - So neither voiding nor dropping them is used; the reading-gap rule applies to the readings as logged.
- Per session, the counter-derived mean power of the cool-down is reported beside the held-power mean, as a check that needs no rule for zeros.
- A Shelly log line cut off when the logger stops is counted and skipped.
- a span or gap interior that overlaps a stale stretch has no wall value; such spans, the stale stretches and the 0 W readings are counted and reported.

The v4 wall analysis is re-run with the guard and reported beside the original as a labelled correction of an instrument fault.

## 8. Unchanged from v4

- §6 external meter (except the guard above).
- §7 clock reconstruction.
- §10 contamination control, plus the daemon gate and Spotlight off, the Acronis and IDrive daemons unloaded with `launchctl bootout`, and a Shelly `--check` passed before the run.
- §11 sudo commands, with no `-n` and `sudo mdutil -a -i off` required before the run (`-i on` afterwards).

## 9. Code changes (after approval, before the run)

- Runner `warmup_session.py`:
  - a single condition (`--design single --k 14`);
  - 63 sessions (lead-in, 60 planned, 2 spares);
  - a free-disk gate (300 GB) at run start;
  - lead-in session 0;
  - the daemon and Spotlight gate, hard at start, recorded per session;
  - a new lead-in after a resume;
  - every load span recorded as `span:k`, k = 1..14 (with one condition there is no randomisation, so no block seed).
- Analyser `warmup_analyse.py`:
  - windows, P_w, R_w and F_w;
  - T_s from the cool-down trace;
  - the temperature model with the fixed SE factor, and its diagnostics;
  - the tests at both ends of the T_s range (primary) and at the run mean (secondary), and the decision table of §4.3;
  - `tests`, `decide` and `run_set` no longer hard-code `none` and `warmup`;
  - the Shelly stale guard in `Wall.mean_w`.
- Self-test: synthetic sessions with the observed rise–peak–decline curve and a temperature dependence, with K = 14. Checks that P_w, R_w and F_w recover known values, that b is biased on that curve, and that the stale guard drops a frozen stretch.
- Code state: the changes were written while r4 and r5 were reviewed, and are committed with the frozen pre-specification. The analyser imports `window`, `fit` and `tost_p` from `v5_power.py`, so the confirmatory test is the one whose size was simulated.
- No room-temperature sensor is available; the Shelly plug's internal temperature is logged with every reading and reported as a rough proxy.
- Independent review of the code changes, then a two-session dry run, before the run.

## 10. Limits

- The estimands and the window choice were made after the v4 data were seen; v5 is their first confirmatory test.
- The late level is not a true plateau: in v4 the curve was still falling slowly at the last span recorded. R_w and the slope over the last five spans are reported for this reason.
- The warm-up effect depends on the starting die temperature. A claim covers the observed range of starting temperatures only; a run lasting about two days will include day and night room temperatures, and a colder room can make the cold end fail.
- Results hold for this workload, this machine, 20 s gaps, a 1500 s cool-down and the observed range of starting temperatures.
- T_s is a point on a cooling curve that is still falling (by 0.24 °C over the last 90 s in v4), so a stated range is specific to the 1500 s cool-down and the four-reading definition. <!-- src: <work>/run.noindex/warmup_2026-11-21/v5r4_review_checks.json -->
- With one condition there is no randomised comparison. The comparison between warm-up counts is within sessions, by window. This is valid because the load sequence is identical (§2), but the windows overlap and are not independent.
