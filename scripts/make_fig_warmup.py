"""Figure: warm-up transient in the 60-session confirmatory experiment. Reads analysis_v5.json only (no literals)."""
import json, sys
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = WORK / "run.noindex/v5_2026-11-22/analysis_v5.json"
OUT = Path(__file__).resolve().parents[1] / "figures" / "fig_warmup_v5.png"

d = json.loads(SRC.read_text())
g = d["results"]["primary"]["gpu_only"]
ps = d["per_session"]["primary"]["gpu_only"]
sess = [str(s) for s in g["sessions"]]
T = np.array([d["sessions"][s]["T_s"] for s in sess])
curves = np.array([ps[s]["curve"] for s in sess])
assert len(sess) == g["n"] and np.allclose(curves.mean(0), g["mean_curve"])

fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
k = np.arange(1, curves.shape[1] + 1)
for c in curves:
    a.plot(k, c, color="0.8", lw=0.6)
a.plot(k, g["mean_curve"], color="k", lw=2, label=f"mean of {g['n']} sessions")
for i, (w, col) in enumerate(((0, "C3"), (3, "C1"), (6, "C0"))):  # measured spans w+1..w+8; late level = last three
    y = 0.06 + 0.07 * i
    a.plot([w + 1, w + 8], [y, y], color=col, lw=2, transform=a.get_xaxis_transform())
    a.plot([w + 6, w + 8], [y, y], color=col, lw=6, alpha=0.5, transform=a.get_xaxis_transform())
    a.text(w + 8.2, y, f"w = {w}", color=col, fontsize=8, va="center", transform=a.get_xaxis_transform())
a.set_xlabel("load span since session start"); a.set_ylabel("GPU energy / session mean")
a.set_xticks(k); a.legend(frameon=False, fontsize=8); a.set_title("a", loc="left", fontweight="bold")

for w, col in ((3, "C1"), (6, "C0")):
    P = np.array([ps[s]["windows"][str(w)]["P"] for s in sess])
    b.scatter(T, P, s=12, color=col, label=f"w = {w}")
    W = g["windows"][str(w)]["P"]
    t = np.array([W["T_min"]["T"], W["T_max"]["T"]])
    b.plot(t, [W["T_min"]["est"], W["T_max"]["est"]], color=col)
    for e in ("T_min", "T_max"):
        b.plot([W[e]["T"]] * 2, W[e]["ci90"], color=col, lw=3, alpha=0.6)
b.axhspan(-d["meta"]["margin"], d["meta"]["margin"], color="0.9", zorder=0)
b.set_xlabel("starting die temperature T_s (°C)"); b.set_ylabel("P_w (first measured span / late level − 1)")
b.legend(frameon=False, fontsize=8); b.set_title("b", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(OUT, dpi=200)
print(OUT, file=sys.stderr)
