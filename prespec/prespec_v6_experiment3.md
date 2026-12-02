# Measuring training energy on Apple silicon: pre-specification v6, Experiment 3 (DRAFT r2, 2026-11-24)

FROZEN on 2026-11-25 at commit 0df09ea (r2 with the amendments of 2026-11-25).

r2 answers the independent review of r1 (`claudedocs/reviews/ENERGY_FABLE_REVIEW_v6_2026-11-24.md`, B1–B6). It also takes in operating advice from the v5 run and the author's decisions of 2026-11-24:
- B1: the splitter sets `meta.args.design` to `single` and every condition label to `single`; the run's lead-in goes into neither file. There is no "spare role" (r1 wrongly said the splitter copies one): spares are the sessions numbered above `--planned`.
- B2: `--design alt` takes every v5 branch of the runner; both workloads get a burn-in; each has its own reset state.
- B3: before the freeze, the dry run uses full-length spans.
- B4 (author-approved): the Shelly relay power-on state is set to on; the author turns off macOS automatic update installs for the window.
- B5 (author-approved): `powermetrics` runs in a root restart loop that writes a new numbered file on each start; the supervisor resumes the runner on the newest file; a watchdog kills a runner whose `spans.json` has not changed for 2400 s; up to 10 attempts. The cause of the v5 `powermetrics` exit (2026-11-24 12:22:55) is unknown, and the author did not stop it.
- B6: before each resume, the supervisor quits listed apps that relaunched and pauses 60 s. The daemon and Spotlight gate now applies at the first start only, as v5 §5 states; at a resume the daemons are recorded per session.
- The lead-in runs the CNN, so session 1 (Transformer) follows a session of the other workload.
- Alerts (author's choice): a Claude session sends e-mail status. If that session dies, the run continues and is checked on the author's return.

Amendments of 2026-11-25, before the freeze, from the dry run and an overnight plug test. They change the setup only; the analysis is unchanged. The records are in `claudedocs/ENERGY_V6_DRYRUN_2026-11-24.md`.
- The Shelly plug crash-reboots on its own (`reset_reason` 4). Each reboot resets its energy counter, and most are preceded by a frozen reading of several minutes. The relay stays on, and the Mac has not lost power.
- The author approved turning off the plug's Matter and cloud connections, which this setup does not use. Both were turned off on 2026-11-25 at 07:48, followed by one deliberate plug restart; the Mac stayed powered.
- The Shelly logger polls at 2 Hz instead of 5 Hz. The plug's register updates about once per second, so 2 Hz still reads every value with fewer requests to the plug. The frozen analyser's wall guard is defined in seconds (unchanged readings for 30 s or more, or a gap between readings of over 2 s), so it does not depend on the polling rate. <!-- code: scripts/energy_instrument/warmup_analyse.py:74 --> <!-- code: scripts/energy_instrument/warmup_analyse.py:162 -->
- Wall data lost around a plug reboot is reported as a reduced wall n. The on-chip measures, including the GPU-only primary, do not use the plug.
- No interactive work on the Mac during the run. In the dry run, a baseline that crossed the contamination rule coincided with interactive work on the Mac. Status checks are kept brief.

Scope:
- instrument study, as in v4 and v5;
- public or synthetic data only, with no participant data.

v6 does not alter v4 or v5. v5 is frozen as r5 at 93944f9 (`claudedocs/PREREG_APPLE_ENERGY_INSTRUMENT_v5_2026-11-22_DRAFT.md`). Its result is in `claudedocs/ENERGY_V5_RESULT_2026-11-24.md`.

## 1. Why a third experiment

v5 found the following on one workload (a synthetic Transformer encoder) at starting die temperatures of 26.03–28.24 °C:
- six unmeasured warm-up spans removed the transient at both ends of that range;
- three did not.
<!-- src: <work>/run.noindex/v5_2026-11-22/analysis_v5.json -->

Two questions remain open:
1. Does the six-span result hold for a different kind of network, trained on real data?
2. Does it replicate, on the same workload, on new days and over a wider room-temperature range?

The run has an unattended window of about 90 h.

## 2. Questions

Each question is answered separately for each workload W (Transformer and CNN), with the v5 estimands, model and decision table unchanged.

1. Confirmatory, primary for W = CNN: after six unmeasured warm-up spans:
   - is the first measured span within ±1 % of the late level;
   - is the range of the eight measured spans below 1 % of it;
   - and do both hold at both ends of the observed starting-temperature range?
2. Confirmatory, W = Transformer: the same test, as a replication of the v5 primary.
3. Positive control for each W: without warm-up, is the first span more than 1 % below the late level?
4. Secondary for each W: three warm-up spans, read only if six pass in full (the v5 fixed sequence).
5. Descriptive:
   - warm-up counts 1, 2, 4 and 5;
   - the 14-span curves of the two workloads compared;
   - wall-meter agreement per workload;
   - room temperature (Eve sensor), now pre-specified as a descriptive covariate.

Error control: the fixed sequence of v5 runs within each workload at α = 0.05. The two workloads are separate claims, each reported with its own decision. A claim that six spans suffice "for both workloads" requires both primaries to pass, an intersection–union test with no further correction. <!-- prov:ok design alpha -->

## 3. Workloads

- **Transformer (T):** as in v5, unchanged.
  - `torch.nn.TransformerEncoder` with 6 layers, d_model 512, 8 heads and feed-forward 2048;
  - AdamW;
  - seeded synthetic tensors (batch 64, sequence 256);
  - 480 steps per span.
- **CNN (C):** a ResNet-18 of the usual CIFAR form, written in plain PyTorch (torchvision is not in the measurement environment and is not added):
  - a 3×3 stem, four stages of two basic blocks (64, 128, 256 and 512 channels), global average pooling and a linear head with 10 classes;
  - SGD with learning rate 0.1, momentum 0.9 and weight decay 5e-4, in fp32 on MPS.
- **CNN data:** the CIFAR-10 training images, read from the official binary release, which is not pickled. The md5 checksum was checked by hand against the published value at download.
  - All 50,000 images are held on the GPU as normalised float tensors.
  - Each span runs the same fixed, seeded sequence of batches of 128, with no augmentation, so every span does identical work.
- **CNN steps per span:** 2320. On 2026-11-24 the CNN calibrated at 0.0255 s per step and the Transformer at 0.1231 s per step, so 2320 steps match the 480 Transformer steps (about 59 s). A full-length CNN span took 58.7 s, and its loss was finite and bit-identical after a reset (0.6647965312004089). A Transformer span after the v5 burn-in and reset gave exactly the v5 loss (0.6258939504623413). These are calibration measurements from interactive checks in this session; the dry run repeats them inside the runner. <!-- prov:ok calibration values printed in the session, repeated by the dry run -->
- **State reset before every span:** for both workloads, the model and optimiser are restored to their initial state.
- **Loading:** both workloads are built once at process start. A session runs only its own workload.

## 4. Design

Unchanged from v5:
- the fixed 1500 s cool-down, with the die temperature logged every 30 s;
- the 60 s baseline;
- 14 load spans per session, each preceded by an identical 20 s gap;
- the analysis windows, the estimands P_w and R_w, T_s as the mean of the last four cool-down readings, the OLS model on centred T_s with the fixed SE factor of 3.51, and the both-ends rule;
- the decision table (v5 §4.1–§4.3);
- the exclusions (v5 §5) and the abort and resume rule (v5 §4).

Changed:
- **Alternation.** The sessions alternate T, C, T, C… after the lead-in. Each session therefore follows a cool-down after a session of the other workload, and both workloads see the same drift in room temperature.
- **Sessions:**
  - lead-in session 0 (CNN, not analysed);
  - 55 planned sessions per workload, 110 in all;
  - 2 spares per workload, run after the planned sessions and also alternating;
  - 115 sessions in all, about 86 h at the v5 median session length.
  - **Early end:** if the run stops before all planned sessions, each workload is analysed with the sessions completed, provided at least 40 are complete; it is reported as a reduced n. Below 40, the workload is reported descriptively only. <!-- prov:ok design threshold -->
  - An excluded session is replaced by the first unused spare of the same workload.
  - Beyond two exclusions in a workload, that workload's n is reduced and reported.
- **Claim wording.** Each claim holds for sessions that start after the 1500 s cool-down following a session of the other workload. The die is still cooling when the cool-down ends.
- **Replication criterion (Transformer):** v5 is replicated if the positive control passes and six spans suffice at both ends. The three-span reading is reported against v5's, with its expected dependence on the cold end.
- **CNN positive control fails:** the CNN has no transient larger than the margin. Six spans are then not tested confirmatorily for the CNN, and its curve is reported descriptively.
- **Room temperature:** the Eve sensor's 10-min record is exported after the run and analysed with the v5 post hoc script (`v5_room_posthoc.py`, a1b2f33), as a descriptive covariate only.
- **SE factor:** the factor 3.51 was set for consecutive v5 sessions. Within a workload, sessions are now two apart, so it is conservative. The residual lag-1 autocorrelation is reported per workload.
- **Analysis.** The frozen v5 analyser `warmup_analyse.py` (at 2e748bd) runs once per workload, on a per-workload spans file, one pass after the other (peak memory scales with the recording).
  - `split_spans_by_condition.py` writes each file. It keeps only the sessions of one workload, including that workload's resume lead-ins, renumbered 1..n in run order. It sets the design and condition labels to `single`, and leaves the run's lead-in out of both files.
  - The splitter records the mapping and checks that the session start and end times are unchanged.
  - `--planned 55`.
- **Disk.** At the v5 rate, the `powermetrics` recording grows to about 270 GB over 85 h (estimate, not checked). The free-disk gate is raised to 500 GB; 1.5 TB is free now. <!-- prov:ok design arithmetic -->
- **End of run.** `powermetrics` keeps writing after the run ends until the author stops it, at about 3 GB per hour. Those extra samples are not analysed.

## 5. Power and sample size

- For the six-span primary, the v5 90 % intervals were narrow relative to the margin: P_6 at the cold end was 0.0051 (0.0045 to 0.0058), against a margin of ±0.01. At n = 55 and with a similar noise level, the primary is not limited by n.
<!-- src: <work>/run.noindex/v5_2026-11-22/analysis_v5.json -->
- The CNN's curve, noise and temperature slope are unknown. If its transient is longer, six spans may fail, which is a valid finding and not a lack of power.
- A wider room range over four days lowers the power of the three-span secondary (v5 §4.4), but it is the point of the replication.
- No new simulation is run before the freeze (time limit). This is stated as a limitation.

## 6. Unattended operation

- The author's steps before leaving:
  - `sudo bash v5_prep_sudo.sh` (daemons unloaded and disabled, Spotlight indexing off);
  - turn off macOS automatic update installs. iCloud Drive is left on: macOS has no supported way to pause it, and turning it off can remove local files. Its daemons (`bird`, `cloudd`) are recorded per process; neither was among the most active background processes in v5;
  - `sudo screen -dmS pm bash pm_loop.sh <run>/pm` (`powermetrics` restart loop, numbered files, no `-n`).
- The analyst checks the Shelly plug (`--check`), then starts the Shelly logger in `screen` in an auto-restart loop (the fixed `shelly_log.py`, 2804248), then the supervisor `run_v6.sh` detached in `screen`. The supervisor quits the apps (`quiet_mac.py --quit`).
- A Claude session sends e-mail status.
- On return, the author stops `powermetrics` with `touch <run>/pm/STOP_PM` (no sudo), runs `v5_restore_sudo.sh`, and restores the apps (`quiet_mac.py --restore`).

## 7. Before freezing (in order)

1. Code (§8) and its self-test.
2. Download CIFAR-10 and check its md5.
3. Calibrate the CNN steps per span on the idle machine.
4. Independent review of this document and of the code diff.
5. Dry run (author's choice: the evening of 2026-11-24). It checks the mechanics only, and its numbers are not used.
   - 7 sessions: the lead-in plus 3 per workload, with full-length spans (480 and 2320 steps) and a 150 s cool-down.
   - One `powermetrics` restart is forced during the lead-in, to test the loop and the resume.
   - Then the splitter and the frozen analyser are run on each workload (`--planned 3`).
   - It must show:
     - finite loss, and a loss that is bit-identical across spans for each workload, with the Transformer equal to v5 (0.6258939504623413);
     - idle GPU power under 0.2 W;
     - no thermal warning;
     - the resume recorded as specified.
6. Freeze: record the commit in this file. Done: frozen at 0df09ea on 2026-11-25, before the main run.

## 8. Code changes

- `warmup_session.py`:
  - `--design alt` (lead-in, then alternating T/C, with spares that also alternate);
  - a `build_cnn()` workload;
  - `--steps-cnn`;
  - the workload is stored as each session's condition (`transformer`, `cnn`);
  - the reset restores the session's own workload;
  - a v6 run window of 100 h for the cold reference.
- `split_spans_by_condition.py`: new; writes the per-workload spans files and checks them.
- `warmup_analyse.py`: unchanged.

## 9. Limits

- One machine.
- Two workloads, both run in fp32 on MPS.
- The room temperature is measured but not controlled.
- CNN calibration and the steps per span are chosen before the run but after v5, by the same analyst.
- The analyser is frozen at v5. The splitter is new code on the analysis path, and is checked against the run file.

## Deviation after the freeze, before the launch (2026-11-25 09:03, author's request)

- The plug sends its debug log (level 2) over UDP to this Mac. `scripts/energy_instrument/shelly_udp_log.py` timestamps each line into `<run>/shelly_udp/`, so a crash message is kept if the plug reboots. This adds one UDP message per plug request. It is logging only and does not feed the analysis.

## Deviation after the run, before the room analysis (2026-11-29)

- §6 names the room script `v5_room_posthoc.py` at a1b2f33. That version reads `analysis_v5.json` and expects 60 sessions, so it cannot read the v6 per-workload files.
- The script now also accepts the analysis file, the spans file and the expected session count as arguments. The method is unchanged.
- Check: run in its v5 form on the v5 run and the 2026-11-24 Eve export, it reproduces the v5 room result exactly, apart from the metadata block.
- The Eve export of 2026-11-29 (15:09) is kept with its sha256 in `<work>/room_eve_2026-11-29/`.
