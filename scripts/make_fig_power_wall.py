"""Figures 2 and 3 of the preprint, from result files only (no literals): GPU power and die temperature by span position
(preprint_descriptives_v5.json) and the per-span increase in wall power against on-chip power (analysis_v5.json)."""
import json
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUN = WORK / "run.noindex/v5_2026-11-22"
D = json.loads((RUN / "preprint_descriptives_v5.json").read_text())
A = json.loads((RUN / "analysis_v5.json").read_text())
HERE = Path(__file__).parent

# Figure 2: GPU power and die temperature at span end, by span position
k = sorted(int(x) for x in D["by_span_position"]); B = [D["by_span_position"][str(i)] for i in k]
fig, ax = plt.subplots(figsize=(6, 3.6)); ax2 = ax.twinx()
ax.plot(k, [b["gpu_w"] for b in B], "o-", color="C0", label="GPU power")
ax2.plot(k, [b["die_C_end"] for b in B], "s--", color="C3", label="die temperature at span end")
ax.set_xlabel("load span since session start"); ax.set_ylabel("mean GPU power (W)", color="C0"); ax2.set_ylabel("mean die temperature (°C)", color="C3")
ax.set_xticks(k); fig.legend(loc="lower right", bbox_to_anchor=(0.88, 0.2), frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(HERE.parent / "figures" / "fig_power_temp_v5.png", dpi=200); plt.close(fig)

# Figure 3: per-span increase in wall power against increase in on-chip power (pairs used in the ratio)
sess = set(A["results"]["primary"]["gpu_only"]["sessions"])
rows = [s for s in A["spans"] if "k" in s and s["session"] in sess and not A["sessions"][str(s["session"])]["baseline_contaminated"]
        and (s.get("agree_wall_w") or 0) > 0 and (s.get("agree_pm_w") or 0) > 0]
x = np.array([s["agree_pm_w"] for s in rows]); y = np.array([s["agree_wall_w"] for s in rows])
assert len(rows) == A["meter_agreement"]["wall_over_powermetrics"]["n_spans"], (len(rows), A["meter_agreement"]["wall_over_powermetrics"]["n_spans"])
r = A["meter_agreement"]["wall_over_powermetrics"]
fig, ax = plt.subplots(figsize=(4.8, 4.2))
ax.scatter(x, y, s=6, alpha=0.5, color="0.3")
xx = np.array([x.min(), x.max()])
ax.plot(xx, r["ratio"] * xx, color="C0", label=f"ratio {r['ratio']:.3f}")
for lim in r["ratio_loa95"]:
    ax.plot(xx, lim * xx, color="C0", ls=":", lw=1)
ax.set_xlabel("increase in on-chip power, span minus gap (W)"); ax.set_ylabel("increase in wall power, span minus gap (W)")
ax.legend(frameon=False, fontsize=8); fig.tight_layout(); fig.savefig(HERE.parent / "figures" / "fig_wall_onchip_v5.png", dpi=200)
print(len(rows), "spans")
