# Measuring training energy on Apple silicon

[![Code DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24763514.svg)](https://doi.org/10.5281/zenodo.24763514)
[![Data DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24763885.svg)](https://doi.org/10.5281/zenodo.24763885)
[![Code licence: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Data licence: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey.svg)](data/LICENSE)

Code, pre-specifications and derived results for the preprint *Measuring training energy on Apple silicon* (arXiv identifier to be added).

## How to cite

If you use this code or data, please cite the preprint and the archived record you used:

- **Preprint:** Frasch MG. *Measuring deep-learning training energy on Apple silicon: on-chip counters against a wall meter, and a thermal warm-up transient.* arXiv, 2026 (identifier to be added).
- **Code, pre-specifications and derived results:** Frasch MG. *Measuring training energy on Apple silicon: code, pre-specifications and derived results.* Zenodo. [doi:10.5281/zenodo.24763514](https://doi.org/10.5281/zenodo.24763514) (all versions).
- **Raw recordings:** Frasch MG. *Measuring training energy on Apple silicon: raw recordings.* Zenodo. [doi:10.5281/zenodo.24763885](https://doi.org/10.5281/zenodo.24763885).

Machine-readable citation: [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" button uses it).

The study asks two questions about Apple's `powermetrics` energy counters during neural-network training:

- Do they track an external wall meter, and at what ratio?
- How many unmeasured warm-up spans remove the thermal warm-up transient from per-span GPU energy?

It ran three pre-specified experiments on one machine:

| Experiment | Pre-specification | Workload | Sessions |
|---|---|---|---|
| 1 | `prespec/prespec_v4_experiment1.md` | Transformer encoder, synthetic data | 24 planned + 2 spare |
| 2 | `prespec/prespec_v5_experiment2.md` | Transformer encoder, synthetic data | 60 planned + lead-in and spares |
| 3 | `prespec/prespec_v6_experiment3.md` | Transformer encoder and ResNet-18 on CIFAR-10, alternating | 55 planned + 2 spare per workload |

No human or animal data are involved.

The scripts were written for the study machine. Three of them run as root (`prep_services_sudo.sh`, `restore_services_sudo.sh`, `pm_loop.sh`): read them before running them, and see "Running a new experiment" below.

## Hardware and software

- Mac Studio, Apple M5 Ultra, 256 GiB unified memory, macOS 27.2.1, mains power, low-power mode off.
- Python 3.12.16, PyTorch 2.15.0 on the MPS backend, float32, no CPU fallback (`requirements.txt` pins the analysis packages to the versions recorded in the run files).
- On-chip energy: `sudo powermetrics -i 100 --samplers cpu_power,gpu_power,ane_power,thermal,tasks -f plist`.
- Wall power: Shelly Plug US Gen4 (model S4PL-00116US), firmware 2.2.0, polled over its local RPC API (Matter and cloud off).
- Room temperature: Eve Room sensor about 1 m from the machine, exported as `.xlsx`.

Every result file records its own environment (host details redacted in the published copies), the code version and the sha256 of its inputs (withheld where an input holds a redacted string; see `PROVENANCE.md`).

## Layout

```
scripts/      runner, analysis, design simulation, loggers, machine preparation, figures
prespec/      the three pre-specifications, as frozen (see prespec/README.md)
data/         small derived result files, laid out as the scripts expect (see data/README.md)
figures/      figures made by the figure scripts
PROVENANCE.md where each file comes from, which code version produced each result, the freeze dates, and the edits made for publication
```

Scripts look for their run folder in `$ENERGY_WORK` (default `~/energy_work`), with run outputs under `$ENERGY_WORK/run.noindex/`.
The `.noindex` suffix keeps Spotlight from indexing the large recordings.

## Reproducing the results

### From the files in this repository

```
pip install -r requirements.txt
ENERGY_WORK=data python scripts/session_repeatability.py out/session_repeatability.json
```

This recomputes the post hoc session-to-session repeatability reported in the Discussion from the deposited analysis outputs.

### From the raw recordings (data deposit)

Download the deposit ([doi:10.5281/zenodo.24763885](https://doi.org/10.5281/zenodo.24763885)) into `$ENERGY_WORK`: unzip `session_and_meter_files.zip` there, so that it holds `run.noindex/` and the `room_eve_*` folders, put the four `powermetrics` recordings where the deposit's README says, and decompress them with `zstd -d --long=27`.

| Output | Command |
|---|---|
| Experiment 1 analysis as pre-specified | `python scripts/warmup_analyse_exp1.py --spans $R/warmup_2026-11-21/spans.json --pm $R/pm_run_2026-11-21.plist --shelly $R/warmup_2026-11-21/shelly_2026-11-21_134954.jsonl --planned 24 --out OUT.json` |
| Experiment 1 analysis with the frozen-reading rule (post hoc) | `python scripts/warmup_analyse.py --spans $R/warmup_2026-11-21/spans.json --pm $R/pm_run_2026-11-21.plist --shelly $R/warmup_2026-11-21/shelly_2026-11-21_134954.jsonl --planned 24 --out OUT.json` |
| Experiment 2 design simulation | `python scripts/v5_power.py $R/warmup_2026-11-21 OUT.json` |
| Experiment 2 analysis | `python scripts/warmup_analyse.py --spans $R/v5_2026-11-22/spans.json --pm $R/dryrun_v5_2026-11-22/pm.plist --shelly $R/dryrun_v5_2026-11-22/shelly_2026-11-22_114107.jsonl $R/dryrun_v5_2026-11-22/shelly_2026-11-23_022409.jsonl --planned 60 --out OUT.json` |
| Experiment 3 split by workload | `python scripts/split_spans_by_condition.py --spans $R/v6_2026-11-25/spans.json --out-dir $R/v6_2026-11-25/split` |
| Experiment 3 analysis, per workload `W` (`transformer`, `cnn`) | `python scripts/warmup_analyse.py --spans $R/v6_2026-11-25/split/spans_W.json --pm $R/v6_2026-11-25/pm/pm_01.plist --shelly $R/v6_2026-11-25/shelly/shelly_2026-11-25_075219.jsonl --planned 55 --out OUT.json` |
| Descriptives (Experiment 2) | `python scripts/derive_descriptives.py` |
| Descriptives (Experiment 3, per workload) | `python scripts/derive_descriptives.py ANALYSIS_W.json SPANS_W.json OUT.json 55` |
| Room temperature (post hoc, Experiment 2) | `python scripts/v5_room_posthoc.py $R/v5_2026-11-22 $ENERGY_WORK/room_eve_2026-11-24 OUT.json` |
| Room temperature (Experiment 3, per workload) | `python scripts/v5_room_posthoc.py $R/v6_2026-11-25 $ENERGY_WORK/room_eve_2026-11-29 OUT.json ANALYSIS_W.json SPANS_W.json 55` |
| Figures | `python scripts/make_fig_warmup.py` and `python scripts/make_fig_power_wall.py` |

Here `R=$ENERGY_WORK/run.noindex`.
The analysis of one Experiment 3 workload reads the full recording (about 295 GB uncompressed) and took about 1 h 45 min on the study machine.
Run it with a memory guard on smaller machines.

Before analyzing real data, run the synthetic self-test, which checks the whole analysis against known answers:

```
python scripts/warmup_analyse.py --selftest
```

### Running a new experiment

The pre-specifications give the exact settings.
In outline, for Experiment 3:

1. Quit apps that receive data: `python scripts/quiet_mac.py --check`, then `--quit` (restore afterwards with `--restore`). The app list in `quiet_mac.py` is the study machine's; edit it for yours.
2. Stop backup daemons and Spotlight indexing: `sudo bash scripts/prep_services_sudo.sh` (undo with `restore_services_sudo.sh`).
   - The daemon list is an example: it names the study machine's backup and anti-malware services (IDrive, Acronis, including Acronis Active Protection); edit it for yours.
   - The services stay disabled, also across reboots, until `restore_services_sudo.sh` is run; run it after the experiment even if the run crashed.
   - `prep_services_sudo.sh` turns Spotlight indexing off on every volume and saves which volumes had it on (`/var/db/energy_spotlight_on.txt`); `restore_services_sudo.sh` turns it back on for those volumes only.
   - `prep_services_sudo.sh`, `restore_services_sudo.sh` and `pm_loop.sh` run as root: read them before running them.
3. Start the on-chip recorder in a root restart loop: `mkdir -p $R/<run>/pm && sudo screen -dmS pm bash scripts/pm_loop.sh $R/<run>/pm` (create the folder yourself first; it must be inside your home folder and not a symbolic link).
4. Start the wall-meter logger: `python scripts/shelly_log.py --ip <plug-ip> --hz 2 --out $R/<run>/shelly`.
5. Start the supervised runner: `screen -dmS run bash scripts/run_v6.sh $R/<run> $R/<run>/pm 115 1500`.

The runner refuses to start if the gates in the pre-specification are not met (apps or daemons running, Spotlight on, too little free disk).
CIFAR-10 is read from the binary release at `$ENERGY_WORK/data/cifar10/cifar-10-batches-bin`.
The scripts do not check the download; check it by hand before unpacking:

```
md5 cifar-10-binary.tar.gz    # macOS; on Linux: md5sum
# expected: c32a1d4ab5d03f1284b67883e8d87530 (published on https://www.cs.toronto.edu/~kriz/cifar.html)
```

## Measurement checklist (macOS)

- Mains power, low-power mode off, no interactive work during the run.
- Quit sync and messaging apps (`quiet_mac.py`), and stop backup daemons and Spotlight indexing (`prep_services_sudo.sh`).
  iCloud Drive daemons (`bird`, `cloudd`) cannot be quit this way; `quiet_mac.py --check` reports their CPU share.
- Record `powermetrics` with the `tasks` sampler, so that residual background activity is measured rather than assumed.
- Keep run outputs in a folder excluded from Spotlight.
- Discard warm-up spans before measuring; the pre-specifications and the preprint give the evidence for the number.
- Check the wall meter before every run (`shelly_log.py --check`).

## Wall-meter notes (Shelly Plug US Gen4)

- `--check` reports the device, the achieved polling interval, request latency, how often `apower` changes and the clock offset; run it before every run.
- With authentication on, the logger reads the password from the macOS Keychain item named by `SHELLY_KEYCHAIN_SERVICE` (account `admin`).
- Set the relay's power-on state to on, so that a plug reboot does not cut power to the machine.
- In long runs the plug's firmware restarted itself repeatedly (heap exhaustion); the logger records the gaps, and the analysis drops spans without a wall reading.
  `shelly_udp_log.py` keeps the plug's UDP debug log, and `shelly_extract_coredumps.py`, `shelly_redact_coredumps.py` and `shelly_review_udp.py` read the crash reports from it.
- A `powermetrics` reading is the chip's own estimate; the wall meter was not calibrated, so absolute wall values carry its gain error.

## Licence

- **Code:** MIT License ([`LICENSE`](LICENSE)).
- **Derived data in `data/`:** CC BY 4.0 ([`data/LICENSE`](data/LICENSE)).
- **Figures (`figures/`) and pre-specifications (`prespec/`):** CC BY 4.0.
- **Raw recordings (Zenodo, [doi:10.5281/zenodo.24763885](https://doi.org/10.5281/zenodo.24763885)):** CC BY 4.0.

For citation, see [How to cite](#how-to-cite) at the top.
