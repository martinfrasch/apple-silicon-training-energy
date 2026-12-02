#!/usr/bin/env python3
"""Shelly power step test: does the AC meter see a GPU load step, how large is it, and how late does it show?
Runs shelly_log.py as a subprocess (the logger a registered run uses), holds the Mac idle, then drives --cycles GPU
on/off steps (fp32 matmul on MPS) with Mac wall/monotonic stamps at each edge. Per edge: idle and load levels (median
apower over the last --settle s before the edge), the midpoint-crossing delay and the 10-90 % rise/fall time, all
measured from the edge to the logger's post-request stamp w1. The plug's apower register updates about once per second,
so delays have about 1 s resolution. Not a registered run: background apps are not quit.
Usage: python scripts/shelly_step_test.py --ip <plug-ip>
"""
import argparse, json, signal, statistics as st, subprocess, sys, time
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from runenv import env_record  # noqa: E402
import torch  # noqa: E402  imported before the baseline, so import time is not inside the first edge


def gpu_load(seconds):
    a = torch.randn(4096, 4096, device='mps'); b = torch.randn(4096, 4096, device='mps'); t_end = time.monotonic() + seconds
    while time.monotonic() < t_end:
        (a @ b).sum().item()   # .item() syncs, so the load stops within one matmul of the edge


def edge_stats(rows, t_edge, t_next, settle, rising):
    """rows: (w1, apower). Levels from the last `settle` s before this edge and before the next one."""
    before = [p for t, p in rows if t_edge - settle <= t < t_edge]; after = [p for t, p in rows if t_next - settle <= t < t_next]
    lo, hi = st.median(before), st.median(after)
    assert abs(hi - lo) > 5, f'step of {hi - lo:.1f} W is not distinguishable at {t_edge}'   # an unseen step voids the test
    frac = lambda f: next((t - t_edge for t, p in rows if t >= t_edge and ((p - lo) / (hi - lo) >= f)), None)
    d10, d50, d90 = frac(0.1), frac(0.5), frac(0.9)
    return dict(rising=rising, level_before_W=lo, level_after_W=hi, step_W=hi - lo, delay50_s=d50,
                t10_90_s=(d90 - d10) if None not in (d10, d90) else None, n_before=len(before), n_after=len(after))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ip', required=True); ap.add_argument('--cycles', type=int, default=3)
    ap.add_argument('--on', type=float, default=20); ap.add_argument('--off', type=float, default=25)
    ap.add_argument('--baseline', type=float, default=30); ap.add_argument('--settle', type=float, default=8)
    ap.add_argument('--out', type=Path, default=WORK / 'step_test')
    a = ap.parse_args(); out = a.out / time.strftime('%Y-%m-%d_%H%M%S'); out.mkdir(parents=True)
    env = env_record([Path(__file__), ROOT / 'scripts/shelly_log.py'])
    log = subprocess.Popen([sys.executable, str(ROOT / 'scripts/shelly_log.py'), '--ip', a.ip,
                            '--hz', '5', '--out', str(out)])
    events = []
    try:
        mark = lambda kind: events.append(dict(kind=kind, w=time.time(), m=time.monotonic()))
        mark('start'); time.sleep(a.baseline)
        for _ in range(a.cycles):
            mark('on'); gpu_load(a.on); mark('off'); time.sleep(a.off)
        mark('end')
    finally:
        log.send_signal(signal.SIGINT); log.wait(timeout=10)
    (jl,) = out.glob('shelly_*.jsonl')
    raw = [json.loads(l) for l in jl.read_text().splitlines() if l.strip()]
    errs = [r for r in raw if 'error' in r]; rows = [(r['w1'], r['apower']) for r in raw if 'error' not in r]
    ts = [e['w'] for e in events]
    edges = [edge_stats(rows, ts[i], ts[i + 1], a.settle, events[i]['kind'] == 'on') for i in range(1, len(ts) - 1)]
    res = dict(script=str(Path(__file__).relative_to(ROOT)), env=env, args={k: str(v) for k, v in vars(a).items()},
               logger_file=jl.name, n_readings=len(rows), n_errors=len(errs), events=events, edges=edges)
    (out / 'step_test.json').write_text(json.dumps(res, indent=1))
    for e in edges:
        print(f"{'on ' if e['rising'] else 'off'} {e['level_before_W']:6.1f} -> {e['level_after_W']:6.1f} W  "
              f"step {e['step_W']:+6.1f}  delay50 {e['delay50_s']:.2f} s  10-90 {e['t10_90_s']}")
    print(f'{len(rows)} readings, {len(errs)} errors -> {out}/step_test.json')


if __name__ == '__main__':
    main()
