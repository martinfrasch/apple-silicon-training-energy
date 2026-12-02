# Provenance

The code was developed in a private repository. Each file here is a copy of the version that produced the published results, with only the edits listed below.

## Which code version produced each result

| Result | Code version in the development repository |
|---|---|
| Experiment 1 run | `warmup_session.py` at f2e2c57 (pre-specification v4 frozen); published as `warmup_session_exp1.py` |
| Experiment 1 analysis as pre-specified | `warmup_analyse.py` at f2e2c57; published as `warmup_analyse_exp1.py` |
| Experiment 1 analysis with the frozen-reading rule (post hoc) | `warmup_analyse.py` as published here |
| Experiment 2 run and analysis | `warmup_session.py`, `warmup_analyse.py` and `v5_power.py` at 2e748bd (pre-specification v5 frozen at 93944f9, with the same code); the runner is published as `warmup_session_exp2.py` |
| Experiment 3 run | `warmup_session.py` at 37d9945 (pre-specification v6 frozen at 0df09ea) |
| Experiment 3 analysis | `warmup_analyse.py` as published here (unchanged since Experiment 2), after `split_spans_by_condition.py` |
| Descriptives, room temperature, repeatability | the scripts as published here |

The published `warmup_session.py` is the Experiment 3 version; it runs all three designs (`--design blocked` for Experiment 1, `single` for Experiment 2, `alt` for Experiment 3).
`warmup_session_exp1.py` and `warmup_session_exp2.py` are the runner versions that recorded Experiments 1 and 2.
The published `warmup_analyse.py` is the version that produced the Experiment 2 and 3 analyses; `warmup_analyse_exp1.py` is the earlier version that produced the pre-specified Experiment 1 analysis, before the frozen-reading rule for the wall meter was added.
The script checksums recorded in the result files are those of these versions in the development repository.
Checksums of development copies and data files that contain redacted strings (folder, user and host names, network settings) are withheld and read `withheld`, because they would let anyone confirm a guess of the redacted text.
The earlier versions import the published helpers (`runenv.py`, `mac_temps.py`, `quiet_mac.py`, `powermetrics_reader.py`); of these, only `quiet_mac.py` changed after Experiment 1, in its pre-run checks for running apps and daemons.

## Freeze dates

Dates and commits in the private development repository (times in PST):

| Pre-specification | Frozen at | Commit |
|---|---|---|
| v4, Experiment 1 | 2026-11-21 11:23 | f2e2c57 |
| v5, Experiment 2 | 2026-11-22 13:25 (code at 2e748bd, 2026-11-22 12:01; the text's own stamp reads 13:30) | 93944f9 |
| v6, Experiment 3 | 2026-11-25 07:51 | 0df09ea |

Later recorded deviations of v6: 37d9945 (2026-11-25 09:03, the plug's UDP debug log, logging only) and 56ca6b2 (2026-11-29 15:14, the room-temperature script takes per-workload inputs).
The development history itself is not published, because that repository also holds unrelated, unpublished work.
The freeze dates are therefore the author's record: git commit dates are set by the committer and cannot be checked from this repository. The development repository can be shown to an editor or reviewer on request.

## Edits made for publication

All edits are path, naming and comment changes, except the safety changes to `pm_loop.sh`, `shelly_udp_log.py` and the two service scripts below; no computation was changed:

- scripts moved into one `scripts/` folder (`parents[2]` became `parents[1]`, imports from the development helper folder now come from `scripts/`);
- data and run paths under the home folder became `$ENERGY_WORK` (default `~/energy_work`);
- `powermetrics_reader.py` holds `read_samples` and `fit_clock` copied verbatim from the development script `energy_session_analyse.py`, whose other code (an earlier pilot) is not used;
- the plug's IP address became a command-line argument and the Keychain item name an environment variable (`SHELLY_KEYCHAIN_SERVICE`);
- figure files are written to `figures/`;
- the pre-specifications: home paths became `<work>/`, internal status lines were removed, one clause naming unrelated studies was shortened, the author's travel dates were replaced by the length of the unattended window, and the CIFAR-10 md5 sentence now says that the checksum was checked by hand at download;
- comments: the CIFAR-10 md5 comment in `warmup_session.py` (checked by hand at download, not by the script), and notes that the app and daemon lists in `quiet_mac.py` and the two service scripts are examples to edit;
- `pm_loop.sh` (safety; the measurement is unchanged): it no longer creates DIR or changes the owner of any folder; it refuses a DIR that does not exist, is a symbolic link, or whose real path lies outside the invoking user's home folder, and it stops if the next output file or its log is a symbolic link;
- `shelly_udp_log.py` (safety, logging only): it takes the plug's address (`--plug`), drops datagrams from any other sender, and wakes every 5 s so the stop file is seen without traffic;
- `prep_services_sudo.sh` and `restore_services_sudo.sh` (safety; the measurement is unchanged): the study versions turned Spotlight indexing off and later on for every volume; the published versions save which volumes had indexing on and turn it back on for those only;
- result files: one unrelated uncommitted file in the recorded `git_dirty` lists became `<unrelated file>`, and checksums of sources that contain redacted strings became `withheld` (see above).

Checks after the edits:

- `warmup_analyse.py --selftest` prints identical results from the published and the development copies;
- `session_repeatability.py`, `derive_descriptives.py` (both Experiment 3 workloads) and `v5_room_posthoc.py` (Experiment 2 and both Experiment 3 workloads) reproduce the deposited outputs exactly, apart from their metadata;
- all five analyses (Experiment 1 as pre-specified and with the frozen-reading rule, Experiment 2, and both Experiment 3 workloads) were rerun from the raw recordings with the published scripts and reproduced the deposited results exactly, apart from their metadata.

## Files and their sources

| File | Source | sha256 of the source |
|---|---|---|
| `scripts/warmup_session.py` | scripts/energy_instrument/warmup_session.py | withheld |
| `scripts/warmup_analyse.py` | scripts/energy_instrument/warmup_analyse.py | withheld |
| `scripts/runenv.py` | scripts/runenv.py | `b7e3564db4769233…` |
| `scripts/mac_temps.py` | scripts/energy_instrument/mac_temps.py | `7c4405bc165f4a97…` |
| `scripts/quiet_mac.py` | scripts/energy_instrument/quiet_mac.py | withheld |
| `scripts/v5_power.py` | scripts/energy_instrument/v5_power.py | withheld |
| `scripts/split_spans_by_condition.py` | scripts/energy_instrument/split_spans_by_condition.py | `584557a703bdca04…` |
| `scripts/session_repeatability.py` | scripts/energy_instrument/session_repeatability.py | withheld |
| `scripts/v5_room_posthoc.py` | scripts/energy_instrument/v5_room_posthoc.py | `61ef171fff1b41ab…` |
| `scripts/derive_descriptives.py` | manuscript/energy_preprint/derive_v5_descriptives.py | withheld |
| `scripts/make_fig_warmup.py` | manuscript/energy_preprint/make_fig_warmup_v5.py | withheld |
| `scripts/make_fig_power_wall.py` | manuscript/energy_preprint/make_fig_power_wall_v5.py | withheld |
| `scripts/shelly_log.py` | scripts/energy_instrument/shelly_log.py | withheld |
| `scripts/shelly_udp_log.py` | scripts/energy_instrument/shelly_udp_log.py | `f490f895228237f9…` |
| `scripts/shelly_step_test.py` | scripts/energy_instrument/shelly_step_test.py | withheld |
| `scripts/shelly_extract_coredumps.py` | run folder, Experiment 3: extract_coredumps.py | `6b078139f9fb2348…` |
| `scripts/shelly_review_udp.py` | run folder, Experiment 3: review_udp.py | `39b49235c5e41670…` |
| `scripts/shelly_redact_coredumps.py` | run folder, Experiment 3: redact_coredumps.py | withheld |
| `scripts/pm_loop.sh` | scripts/energy_instrument/pm_loop.sh | withheld |
| `scripts/run_v6.sh` | scripts/energy_instrument/run_v6.sh | withheld |
| `scripts/prep_services_sudo.sh` | work folder: v5_prep_sudo.sh | withheld |
| `scripts/restore_services_sudo.sh` | work folder: v5_restore_sudo.sh | `1795dfe9e5228b72…` |
| `scripts/powermetrics_reader.py` | scripts/energy_session_analyse.py | withheld |
| `scripts/warmup_session_exp1.py` | scripts/energy_instrument/warmup_session.py at f2e2c57 | withheld |
| `scripts/warmup_analyse_exp1.py` | scripts/energy_instrument/warmup_analyse.py at f2e2c57 | withheld |
| `scripts/warmup_session_exp2.py` | scripts/energy_instrument/warmup_session.py at 2e748bd | withheld |
| `prespec/prespec_v4_experiment1.md` | claudedocs/PREREG_APPLE_ENERGY_INSTRUMENT_2026-11-15_DRAFT.md | withheld |
| `prespec/prespec_v5_experiment2.md` | claudedocs/PREREG_APPLE_ENERGY_INSTRUMENT_v5_2026-11-22_DRAFT.md | withheld |
| `prespec/prespec_v6_experiment3.md` | claudedocs/PREREG_APPLE_ENERGY_INSTRUMENT_v6_2026-11-24_DRAFT.md | withheld |
