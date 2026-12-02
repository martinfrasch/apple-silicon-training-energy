#!/usr/bin/env python3
"""powermetrics plist reader and clock reconstruction, used by warmup_analyse.py.
read_samples: parse the NUL-separated plist stream (one document per sample) into per-sample arrays.
fit_clock: sample i ends at A + b*C_i (C_i = cumulative elapsed_ns); (A, b) maximise the margin m with
ts_i + m <= A + b*C_i <= ts_i + 1 - m for every sample (linear program), since printed stamps are truncated to the second."""
import plistlib
from datetime import timezone
import numpy as np


def read_samples(pm, t_stop, tasks=False):
    """Parse complete plist documents up to the first one stamped after t_stop (the file may still be growing).
    tasks=True also keeps, per sample, the `tasks` sampler list as (pid, name, cputime_ms_per_s) tuples (object array);
    it raises if the sampler is absent, so a run recorded without it cannot pass silently."""
    cols = {k: [] for k in ('ts', 'elapsed_ns', 'cpu_mj', 'gpu_mj', 'ane_mj', 'gpu_idle', 'thermal_nominal')}
    if tasks:
        cols['tasks'] = []
    buf = b''
    with open(pm, 'rb') as f:
        while True:
            chunk = f.read(1 << 24)
            buf += chunk
            docs = buf.split(b'\x00'); buf = docs.pop()   # last piece may be incomplete
            for d in docs:
                d = d.strip()
                if not d:
                    continue
                p = plistlib.loads(d); pr = p['processor']
                ts = p['timestamp'].replace(tzinfo=timezone.utc).timestamp()
                cols['ts'].append(ts); cols['elapsed_ns'].append(p['elapsed_ns'])
                cols['cpu_mj'].append(pr['cpu_energy']); cols['gpu_mj'].append(pr['gpu_energy'])
                cols['ane_mj'].append(pr['ane_energy']); cols['gpu_idle'].append(p['gpu']['idle_ratio'])
                # strict on the new (tasks=True) path: a plist recorded without the thermal sampler must not read as 'not nominal'
                cols['thermal_nominal'].append((p['thermal_pressure'] if tasks else p.get('thermal_pressure')) == 'Nominal')
                if tasks:
                    cols['tasks'].append([(t['pid'], t['name'], t['cputime_ms_per_s']) for t in p['tasks']])
            if not chunk or (cols['ts'] and cols['ts'][-1] > t_stop):
                break
    return {k: (np.asarray(v) if k != 'tasks' else np.array(v + [None], dtype=object)[:-1]) for k, v in cols.items()}


def fit_clock(ts, c):
    """Max-margin (A, b, m): ts + m <= A + b*c <= ts + 1 - m. Times relative to ts[0] for conditioning."""
    from scipy.optimize import linprog
    t = ts - ts[0]; n = len(t); one = np.ones(n)
    # variables x = (A, b, m); maximise m
    G = np.vstack([np.column_stack([-one, -c, one]), np.column_stack([one, c, one])])
    hb = np.concatenate([-t, t + 1])
    r = linprog([0, 0, -1], A_ub=G, b_ub=hb, bounds=[(None, None), (0.99, 1.01), (None, 0.5)], method='highs')
    assert r.success, r.message
    A, b, m = r.x
    return dict(A=float(A + ts[0]), b=float(b), drift_ppm=float((b - 1) * 1e6), margin_s=float(m))
