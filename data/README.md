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

## Data deposit (Zenodo, DOI to be added)

The raw recordings are too large for git and are deposited separately, in the same layout.
Sizes of the files as they are on the study machine, and checksums of those the deposit holds unchanged:

| File | Bytes | sha256 | Content |
|---|---|---|---|
| `pm_rehearsal_2026-11-20_window.plist.zst` | 155,263,936 | `748224c36ac42d965c399b7f1ccf75f5516d709a054b73f399380169c2e48def` | preliminary sessions: powermetrics, cut to the rehearsal window |
| `rehearsal_2026-11-20/spans.json` | 400,778 | `withheld` |  |
| `rehearsal_2026-11-20/shelly_2026-11-20_174919.jsonl` | 9,704,605 | `6cc933c9be430bc3404a973ff3be60c9c619585db541c503b0eb13388bdb8c66` |  |
| `pm_run_2026-11-21.plist.zst` | 1,384,809,313 | `a7009fb89b2ba12fc8a75d12fc3fa6e659a76183a6fd3da9b4f926dc39d5c887` | Experiment 1: powermetrics |
| `warmup_2026-11-21/spans.json` | 4,856,345 | `withheld` | Experiment 1: per-span and session records |
| `warmup_2026-11-21/runner.log` | 719 | `ba8329384d93d46c74756f9562b00cd69b32285208f05f23ff7832d854206d00` |  |
| `warmup_2026-11-21/shelly_2026-11-21_134954.jsonl` | 92,483,942 | `8971875b7a9575557c9bc4694fef27523bfd1b76beb97ecea2a5ba4c3b7c6820` |  |
| `dryrun_v5_2026-11-22/pm.plist.zst` | 2,518,335,756 | `d8497bed8c702af79029e6baf98e07e95a1a86df36e8c57b3059a9b999ca1b72` | Experiment 2: powermetrics (covers the mechanical check and the run) |
| `dryrun_v5_2026-11-22/spans.json` | 1,528,963 | `withheld` | Experiment 2: mechanical check (8 sessions) |
| `dryrun_v5_2026-11-22/analysis_dryrun.json` | 579,177 | `withheld` |  |
| `dryrun_v5_2026-11-22/shelly_check.json` | 133,922 | `withheld` |  |
| `dryrun_v5_2026-11-22/shelly_2026-11-22_114107.jsonl` | 80,700,322 | `91de5af7b0e11c022de62ac1e311b0c1d25d43c71559834cd7f90a96500e1ea8` |  |
| `dryrun_v5_2026-11-22/shelly_2026-11-23_022409.jsonl` | 187,693,795 | `f5c4da7a65ecbd6e44b5814b5fb0b1ff6237225893dbcd8151a49e1ed6424c2c` |  |
| `v5_2026-11-22/spans.json` | 12,399,198 | `withheld` | Experiment 2: per-span and session records |
| `v5_2026-11-22/runner.log` | 1,789 | `86b9332f12ad6f74c180019a4dae5af24a9dcde211c864ecac44402db720d026` |  |
| `v5_2026-11-22/supervisor.log` | 767 | `e58fe33b7a522b7604e9654bf347e72573e2ecbe18f3806313879e2f2da53d58` |  |
| `v6_2026-11-25/spans.json` | 24,300,949 | `withheld` | Experiment 3: per-span and session records, both workloads |
| `v6_2026-11-25/runner.log` | 4,058 | `withheld` |  |
| `v6_2026-11-25/supervisor.log` | 321 | `withheld` |  |
| `v6_2026-11-25/split/spans_transformer.json` | 12,047,720 | `withheld` |  |
| `v6_2026-11-25/split/spans_cnn.json` | 12,049,970 | `withheld` |  |
| `v6_2026-11-25/shelly/shelly_check.json` | 126,475 | `withheld` |  |
| `v6_2026-11-25/shelly/shelly_2026-11-25_075219.jsonl` | 227,058,852 | `81080bcf4fe059a1cbd587daeec44386c52eb9777df9107178493c08f6e83f76` |  |
| `v6_2026-11-25/shelly_udp/shelly_udp_2026-11-25_090309.log` | 219,470,435 | `withheld` |  |
| `v6_2026-11-25/shelly_udp/shelly_plug_coredumps_redacted.zip` | 2,202,331 | `90a5abcef3a6a98ec2fded13e9f0168f91c37b6c74163e9f3506417577474a72` |  |
| `room_eve_2026-11-24/Eve_Room_5E3E_Humidity.xlsx` | 162,776 | `65aba223480732676ced42e077013e17129e757519d9e4ad491610e94f49f41d` |  |
| `room_eve_2026-11-24/Eve_Room_5E3E_Temperature.xlsx` | 186,210 | `69622baf4b2955e63cce158f517404cb3d03c3016d38d9da613f72a901d4a31d` |  |
| `room_eve_2026-11-29/Eve_Room_5E3E_Humidity.xlsx` | 170,871 | `557b7a6376b43b548bef6054a0426eadb1c476dfcc228cf387f61b118752cd7f` |  |
| `room_eve_2026-11-29/Eve_Room_5E3E_Temperature.xlsx` | 195,679 | `43a84cd2255fde3bd8a0cb8fbdf7802435622b0678db4adcf568b0bc204cd802` |  |
| `v6_2026-11-25/pm/pm_01.plist` (to be compressed) | 294,880,321,772 | to be computed at compression | Experiment 3: powermetrics, both workloads |

In all, 4,946,869,974 bytes plus the Experiment 3 recording.
The `powermetrics` recordings are compressed with `zstd --long=27`; decompress with `zstd -d --long=27`.
The Experiment 3 recording is not yet compressed; at the compression ratio of the Experiment 1 recording it would be several GB.
The room-temperature exports are in `room_eve_2026-11-24/` (Experiment 2) and `room_eve_2026-11-29/` (Experiment 3).
Before deposit, the files whose checksum reads `withheld` above are redacted: the session records (`spans.json`) lose their tables of running processes, and user and host names, network identifiers and the plug's network settings are removed from the session records, the dry-run analysis, the plug checks (`shelly_check.json`), the run logs and the plug's UDP debug log.
The deposit lists the checksums of the files it holds.
