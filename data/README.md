# Data

## In this repository

`data/run.noindex/` holds the small derived files that the preprint's numbers are read from, at the paths the scripts expect (`ENERGY_WORK=data`):

- `rehearsal_2026-11-20/warmup_analysis.json`: two preliminary sessions;
- `warmup_2026-11-21/`: Experiment 1 analysis as pre-specified, and with the frozen-reading rule applied post hoc (`warmup_analysis_staleguard_2026-11-24.json`); `v5_power.json` is the design simulation for Experiment 2;
- `v5_2026-11-22/`: Experiment 2 analysis, descriptives and post hoc room-temperature analysis;
- `v6_2026-11-25/split/`: Experiment 3 analysis, descriptives and room-temperature analysis, per workload;
- `session_repeatability_2026-12-01.json`: post hoc session-to-session repeatability;
- `v6_2026-11-25/shelly_udp/shelly_support_package/crash_summary.csv`: the wall meter's firmware crashes during Experiment 3.

These are copies with metadata strings redacted (home paths, user and host names, development folder names, and one unrelated uncommitted file in the `git_dirty` lists, now `<unrelated file>`); no number was changed.
The files are licensed under CC BY 4.0 (`LICENSE`).
`SHA256SUMS.txt` lists the sha256 of each file as published here.
Checksums inside the files that refer to a source holding a redacted string read `withheld`; they would otherwise let anyone confirm a guess of the redacted text.
Git hashes inside the files refer to the private development repository.

## Data deposit (Zenodo, doi:10.5281/zenodo.24763885)

The raw recordings are too large for git and are deposited at Zenodo, https://doi.org/10.5281/zenodo.24763885 (CC BY 4.0).
The record holds `session_and_meter_files.zip` (every file below except the four `powermetrics` recordings, in this layout), the four recordings, `SHA256SUMS.txt` and a README that says where each recording goes.
Sizes and sha256 of the deposited files, at their place in the layout:

| File | Bytes | sha256 | Content |
|---|---|---|---|
| `pm_rehearsal_2026-11-20_window.plist.zst` | 155,263,936 | `748224c36ac42d965c399b7f1ccf75f5516d709a054b73f399380169c2e48def` | preliminary sessions: powermetrics, cut to the rehearsal window |
| `pm_run_2026-11-21.plist.zst` | 1,384,809,313 | `a7009fb89b2ba12fc8a75d12fc3fa6e659a76183a6fd3da9b4f926dc39d5c887` | Experiment 1: powermetrics |
| `room_eve_2026-11-24/Eve_Room_5E3E_Humidity.xlsx` | 162,776 | `65aba223480732676ced42e077013e17129e757519d9e4ad491610e94f49f41d` |  |
| `room_eve_2026-11-24/Eve_Room_5E3E_Temperature.xlsx` | 186,210 | `69622baf4b2955e63cce158f517404cb3d03c3016d38d9da613f72a901d4a31d` |  |
| `room_eve_2026-11-29/Eve_Room_5E3E_Humidity.xlsx` | 170,871 | `557b7a6376b43b548bef6054a0426eadb1c476dfcc228cf387f61b118752cd7f` |  |
| `room_eve_2026-11-29/Eve_Room_5E3E_Temperature.xlsx` | 195,679 | `43a84cd2255fde3bd8a0cb8fbdf7802435622b0678db4adcf568b0bc204cd802` |  |
| `dryrun_v5_2026-11-22/analysis_dryrun.json` | 578,746 | `0775b4c243bf4ef6cd634f6056c43c408bd28bafefd5c8411b4f6d3f44369f96` | redacted |
| `dryrun_v5_2026-11-22/pm.plist.zst` | 2,518,335,756 | `d8497bed8c702af79029e6baf98e07e95a1a86df36e8c57b3059a9b999ca1b72` | Experiment 2: powermetrics (covers the mechanical check and the run) |
| `dryrun_v5_2026-11-22/shelly_2026-11-22_114107.jsonl` | 80,700,322 | `91de5af7b0e11c022de62ac1e311b0c1d25d43c71559834cd7f90a96500e1ea8` |  |
| `dryrun_v5_2026-11-22/shelly_2026-11-23_022409.jsonl` | 187,693,795 | `f5c4da7a65ecbd6e44b5814b5fb0b1ff6237225893dbcd8151a49e1ed6424c2c` |  |
| `dryrun_v5_2026-11-22/shelly_check.json` | 133,914 | `0c91034a4ceae536885aab01b59cae529e14eb7f9b62e62d7ad9372ca02e93a2` | redacted |
| `dryrun_v5_2026-11-22/spans.json` | 116,188 | `6761e59cc22de0dbc1aea0e341177b80d68c6d7e0cf4b0a3e7a18b2d19303f33` | Experiment 2: mechanical check (8 sessions); redacted |
| `rehearsal_2026-11-20/shelly_2026-11-20_174919.jsonl` | 9,704,605 | `6cc933c9be430bc3404a973ff3be60c9c619585db541c503b0eb13388bdb8c66` |  |
| `rehearsal_2026-11-20/spans.json` | 31,003 | `58da3c529334297dd7729c2b7edc59e18130cc0f472c2f83be4a9b9e88cffdaf` | redacted |
| `v5_2026-11-22/runner.log` | 1,789 | `86b9332f12ad6f74c180019a4dae5af24a9dcde211c864ecac44402db720d026` |  |
| `v5_2026-11-22/spans.json` | 1,053,734 | `130bfb89e215f99bc81f73c19a426bb8c84fd57e1b48657625601be6f176f044` | Experiment 2: per-span and session records; redacted |
| `v5_2026-11-22/supervisor.log` | 767 | `e58fe33b7a522b7604e9654bf347e72573e2ecbe18f3806313879e2f2da53d58` |  |
| `v6_2026-11-25/pm/pm_01.plist.zst` | 7,334,799,397 | `58f7df7572b1b0c2d768d9e63082d5092e73dbd8d52471e8a32cab6599938f76` | Experiment 3: powermetrics, both workloads (about 295 GB decompressed) |
| `v6_2026-11-25/runner.log` | 3,982 | `8a35c5d4e787c50756aa154bdbb135b30aeaedca269aeca2a49f8a721e1ee541` | redacted |
| `v6_2026-11-25/shelly/shelly_2026-11-25_075219.jsonl` | 227,058,852 | `81080bcf4fe059a1cbd587daeec44386c52eb9777df9107178493c08f6e83f76` |  |
| `v6_2026-11-25/shelly/shelly_check.json` | 126,467 | `6362ad189c15b44ab59392f2bbc04dbd4c9341484ac042fc3763cfd95613741c` | redacted |
| `v6_2026-11-25/shelly_udp/shelly_udp_2026-11-25_090309.log` | 195,522,847 | `b30315ca38e36d9a42adde78bd426a506d8507892073f270c5b67fb44e339369` | redacted |
| `v6_2026-11-25/spans.json` | 1,933,744 | `d41891f8d95624402865ae48ec1b7571eaac5c4ca9e529e3485b854f2558c847` | Experiment 3: per-span and session records, both workloads; redacted |
| `v6_2026-11-25/split/spans_cnn.json` | 962,682 | `2cd363b68f0edc77ec0585a17a54e03a2af632ac699d2afd171e722261e94727` | redacted |
| `v6_2026-11-25/split/spans_transformer.json` | 961,649 | `a08a4a9c5a240b03496a3fee0ec3be2d43f4d25d0f4879823b6cda5c02ecf44c` | redacted |
| `v6_2026-11-25/supervisor.log` | 245 | `cd9e803500da366cee6b49497ad836727d20c889171019c7fb89198d2ea5fd6c` | redacted |
| `warmup_2026-11-21/runner.log` | 719 | `ba8329384d93d46c74756f9562b00cd69b32285208f05f23ff7832d854206d00` |  |
| `warmup_2026-11-21/shelly_2026-11-21_134954.jsonl` | 92,483,942 | `8971875b7a9575557c9bc4694fef27523bfd1b76beb97ecea2a5ba4c3b7c6820` |  |
| `warmup_2026-11-21/spans.json` | 422,098 | `0a622a46dc996d18ac1ac45745871ed4dd3cdb325d8821f644f51834413f21c3` | Experiment 1: per-span and session records; redacted |

In all, 12,193,416,028 bytes.
The `powermetrics` recordings are compressed with `zstd --long=27`; decompress with `zstd -d --long=27`.
The room-temperature exports are in `room_eve_2026-11-24/` (Experiment 2) and `room_eve_2026-11-29/` (Experiment 3).
Files marked redacted were changed before deposit; no measured value was changed:
- session records (`spans.json`) and the dry-run analysis: the process tables in the session snapshots (`ps`) read `withheld`; home paths, user and host names and development folder names are replaced by placeholders;
- plug checks (`shelly_check.json`): the plug's MAC address and device ID read `<plug-mac>`;
- Experiment 3 run logs: home paths replaced;
- the plug's UDP debug log: the core-dump payloads read `<withheld>`, and IP addresses, the plug's MAC address and the access point's BSSID are replaced by labels.

The plug's core dumps are not deposited; `crash_summary.csv` above holds the crash times, uptimes and heap sizes derived from them.
The `powermetrics` recordings are unchanged; their `tasks` sampler lists the names of the processes running on the study machine, which the analysis uses to separate the workload's CPU time from background activity.
