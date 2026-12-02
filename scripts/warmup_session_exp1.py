#!/usr/bin/env python3
"""Confirmatory warm-up experiment for the Apple-silicon energy instrument study. No participant data: the workload is
torch.nn.TransformerEncoder (6 layers, d_model 512, 8 heads, ff 2048, dropout 0) trained with AdamW on seeded synthetic
tensors (batch 64 x 256 tokens, MSE to a fixed random target); nothing is analysed but time and energy.
Process start: an unrecorded burn-in (kernel compilation, allocation). Model and optimizer state are restored to the
same initial state before every span, so every span does identical work (identical final loss = determinism check).
Per session (conditions in blocked random order: each consecutive pair is one 'warmup' and one 'none'):
  COLD s idle; 60 s idle baseline; [warmup: one unmeasured span]; K measured spans of STEPS steps.
  Every span (warm-up or measured) is preceded by an identical 20 s gap whose housekeeping (atomic save, recorder
  growth check, NaN check) happens at the gap start, then sleep to a fixed deadline.
Records per session: cold-idle length and die temperature (IOHID sensors, sudo-free, Mac only), ps table and `pmset -g therm` at start and end; per span wall and monotonic stamps; on CUDA the
NVML total-energy counter (mJ) at span edges; mean die temperature at span start and end (Mac).
Optional temperature-gated cold start (--cold-tol): after --cold s, wait until the die temperature is back within tol of
the reference taken at run start (capped at --cold-max s); the cold-idle length is recorded. spans.json is rewritten atomically; a resumed run keeps every earlier
attempt under 'attempts', asserts identical arguments, appends an environment record, and redoes a partial session.
Gates for real runs: --services-paused (the author confirmed IDrive/Acronis schedules paused) and the quiet_mac.py
state file (apps quit). Usage:
  python scripts/warmup_session.py --pm-file F --steps N --services-paused
  dry run: --no-pm --no-gates --sessions 2 --k 3 --steps 5 --cold 1 --out <dir>   (warmup_analyse.py needs k >= 3)
  --calibrate: time 50 steps and print the steps for a 60-s span (no recording);   --device cuda on the workstation
"""
import argparse, copy, ctypes, json, math, os, subprocess, sys, time
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder
import numpy as np, torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from runenv import env_record   # noqa: E402
if sys.platform == 'darwin':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mac_temps import read as _temps, dies as _dies   # noqa: E402
    from quiet_mac import APPS as QUIET_APPS, running as _app_running   # noqa: E402
    die_c = lambda: float(np.mean(list(_dies(_temps()).values())))
else:
    die_c = lambda: None
    QUIET_APPS, _app_running = [], None
GAP, BASE, BURN_IN = 20.0, 60.0, 20
QUIET_STATE = WORK / 'quiet_state.json'
QUIET_MAX_AGE_S = 6 * 3600   # a quiet state older than this is stale: re-run quiet_mac.py --quit
REF_SAME_NIGHT_S = 20 * 3600   # a resume within this time of the first start reuses that start's cold reference


def sync(dev):
    torch.mps.synchronize() if dev == 'mps' else torch.cuda.synchronize() if dev == 'cuda' else None


def build(dev, seed=0):
    torch.manual_seed(seed)
    layer = torch.nn.TransformerEncoderLayer(512, 8, 2048, dropout=0.0, batch_first=True)
    m = torch.nn.TransformerEncoder(layer, 6, enable_nested_tensor=False).to(dev)
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(64, 256, 512, generator=g).to(dev); y = torch.randn(64, 256, 512, generator=g).to(dev)
    return m, torch.optim.AdamW(m.parameters(), 1e-4), x, y


def span(m, opt, x, y, steps, dev):
    sync(dev); t0 = time.time()
    for _ in range(steps):
        opt.zero_grad(set_to_none=True); loss = torch.nn.functional.mse_loss(m(x), y); loss.backward(); opt.step()
    sync(dev); return t0, time.time(), float(loss.detach().cpu())


class NVML:
    """Total-energy counter (mJ since driver load) via the driver library; no pynvml needed. None off CUDA."""
    def __init__(self, dev):
        self.h = None
        if dev == 'cuda':
            self.n = ctypes.CDLL('libnvidia-ml.so.1'); assert self.n.nvmlInit_v2() == 0
            self.h = ctypes.c_void_p(); assert self.n.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(self.h)) == 0

    def mj(self):
        if self.h is None:
            return None
        e = ctypes.c_ulonglong(); assert self.n.nvmlDeviceGetTotalEnergyConsumption(self.h, ctypes.byref(e)) == 0
        return int(e.value)


def growing(pm, wait=3.0, tries=1):
    if pm is None:
        return True
    for _ in range(tries):   # powermetrics output is buffered: allow several windows before declaring a stall
        if pm.exists():
            s = pm.stat().st_size; time.sleep(wait)
            if pm.stat().st_size > s:
                return True
        else:
            time.sleep(wait)
    return False


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    with open(tmp, 'w') as f:
        json.dump(obj, f, indent=1); f.flush(); os.fsync(f.fileno())
    tmp.replace(path)


def snapshot():
    run = lambda c: subprocess.run(c, capture_output=True, text=True, errors='replace').stdout   # some process names are not UTF-8
    mac = sys.platform == 'darwin'
    return dict(t=time.time(), ps=run(['ps', '-axo', 'user,%cpu,%mem,comm']),
                therm=run(['pmset', '-g', 'therm']) if mac else None,
                pmset=run(['pmset', '-g']) if mac else None,              # display sleep and power settings
                assertions=run(['pmset', '-g', 'assertions']) if mac else None,   # display/system sleep holders
                quiet_apps_running=[x for x in QUIET_APPS if _app_running(x)] if mac else None)


def ref_temp(n=12, every=5.0):
    """Cold reference: mean of n die-temperature reads `every` s apart (one read is too noisy for a 0.5 C gate)."""
    v = [die_c() for _ in range(n) if not time.sleep(every)]
    return None if v[0] is None else float(np.mean(v))


def blocked_order(n, seed=20261115):
    rng = np.random.default_rng(seed)
    return [c for _ in range(n // 2) for c in rng.permutation(['warmup', 'none']).tolist()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pm-file', type=Path); ap.add_argument('--no-pm', action='store_true')
    ap.add_argument('--out', type=Path, default=WORK / 'run.noindex/warmup')   # .noindex: Spotlight off
    ap.add_argument('--sessions', type=int, default=26); ap.add_argument('--k', type=int, default=8)   # 24 planned + 1 spare pair (prereg v3 §4)
    ap.add_argument('--steps', type=int, default=None); ap.add_argument('--cold', type=float, default=600.0)
    ap.add_argument('--device', default='mps'); ap.add_argument('--calibrate', action='store_true')
    ap.add_argument('--services-paused', action='store_true'); ap.add_argument('--no-gates', action='store_true')
    ap.add_argument('--cold-tol', type=float, default=0.5,
                    help='temperature-gated cold start: after --cold s, wait (max --cold-max s) until the mean die '
                         'temperature is within this many C of the reference taken at run start')
    ap.add_argument('--cold-max', type=float, default=2400.0)   # --cold-max equal to --cold gives a fixed cool-down (prereg v4)
    ap.add_argument('--warmup-spans', type=int, default=1, help='unmeasured warm-up spans in warmup sessions')
    a = ap.parse_args()
    dev = a.device
    ref = ref_temp() if not a.calibrate else None   # cold reference before any GPU work: the run must start from a long idle
    if dev == 'mps':
        assert torch.backends.mps.is_available() and os.environ.get('PYTORCH_ENABLE_MPS_FALLBACK', '0') == '0', 'MPS required, no CPU fallback'
    m, opt, x, y = build(dev)
    span(m, opt, x, y, BURN_IN, dev)   # unrecorded burn-in: first-ever compilation/allocation stays out of every span
    if a.calibrate:
        t0, t1, _ = span(m, opt, x, y, 50, dev)
        print(f'{(t1 - t0) / 50:.4f} s/step -> {int(round(60 / ((t1 - t0) / 50)))} steps for a 60-s span'); return
    assert a.steps, '--steps is required (fix it from --calibrate before the run)'
    assert a.sessions % 2 == 0, 'blocked order needs an even number of sessions'
    if not a.no_gates:
        assert a.services_paused, 'confirm the IDrive and Acronis schedules are paused, then pass --services-paused'
        assert dev != 'mps' or QUIET_STATE.exists(), 'run scripts/quiet_mac.py --quit first'
        assert dev != 'mps' or time.time() - QUIET_STATE.stat().st_mtime < QUIET_MAX_AGE_S, 'quiet state is stale: --restore, then --quit again'
        assert not snapshot()['quiet_apps_running'], f'apps to quit are running: {snapshot()["quiet_apps_running"]}'
    m0, o0 = copy.deepcopy(m.state_dict()), copy.deepcopy(opt.state_dict())
    reset = lambda: (m.load_state_dict(m0), opt.load_state_dict(copy.deepcopy(o0)))
    pm = None if a.no_pm else a.pm_file
    assert a.no_pm or pm is not None, '--pm-file or --no-pm'
    if not growing(pm):
        sys.exit(f'powermetrics file {pm} missing or not growing; start it first')
    nv = NVML(dev)
    a.out.mkdir(parents=True, exist_ok=True); out = a.out / 'spans.json'
    conds = blocked_order(a.sessions)
    args = {k: str(v) for k, v in vars(a).items() if k not in ('services_paused',)}
    start = dict(at=time.time(), pid=os.getpid(), env=env_record([__file__]), services_paused=a.services_paused, ref_die_C=ref,
                 quiet_state=QUIET_STATE.read_text() if QUIET_STATE.exists() else None)
    if out.exists():
        R = json.load(open(out))
        assert R['meta']['conditions'] == conds and R['meta']['args'] == args, 'arguments or order differ from the existing run'
    else:
        R = dict(meta=dict(args=args, conditions=conds, starts=[]), spans=[], sessions={}, attempts=[])
    first = R['meta']['starts'][0] if R['meta']['starts'] else None
    if first and first.get('ref_die_C') is not None and start['at'] - first['at'] < REF_SAME_NIGHT_S:
        ref = start['ref_die_C_used'] = first['ref_die_C']   # resumed hot after a crash: keep the night's cold reference
    else:
        start['ref_die_C_used'] = ref
    R['meta']['starts'].append(start)
    done = {int(s) for s, v in R['sessions'].items() if v.get('status') == 'complete'}
    partial = [s for s in R['spans'] if s['session'] not in done]
    if partial:   # keep the aborted attempt, analyse only the redone session
        R['attempts'].append(dict(at=time.time(), spans=partial, sessions={s: v for s, v in R['sessions'].items() if int(s) not in done}))
    R['spans'] = [s for s in R['spans'] if s['session'] in done]

    def gap(si, label):   # identical pre-span sequence: housekeeping first, then sleep to a fixed deadline
        g0, g0m = time.time(), time.monotonic(); save(out, R)
        if not growing(pm, 1.0, tries=10):
            R['sessions'][str(si)]['status'] = 'aborted: powermetrics file stopped growing'; save(out, R); sys.exit(2)
        time.sleep(max(0.0, GAP - (time.monotonic() - g0m)))
        R['spans'].append(dict(session=si, item=f'idle:gap:{label}', start=g0, end=time.time()))

    def run_span(si, item):
        reset(); c0 = die_c(); e0, m0_ = nv.mj(), time.monotonic()
        s0, s1, loss = span(m, opt, x, y, a.steps, dev)
        rec = dict(session=si, item=item, start=s0, end=s1, mono_s=time.monotonic() - m0_, steps=a.steps, loss=loss,
                   nvml_mj=None if e0 is None else nv.mj() - e0, die_C_start=c0, die_C_end=die_c())
        R['spans'].append(rec)
        if not math.isfinite(loss):
            R['sessions'][str(si)]['status'] = 'aborted: non-finite loss'; save(out, R); sys.exit(3)

    for si, cond in enumerate(conds, 1):
        if si in done:
            continue
        R['sessions'][str(si)] = dict(condition=cond, status='running', start_snapshot=snapshot())
        save(out, R); c0 = time.monotonic(); trace = R['sessions'][str(si)]['cold_trace'] = []
        while time.monotonic() - c0 < a.cold:   # die temperature every 30 s through the cool-down (cold-start equivalence)
            trace.append((time.monotonic() - c0, die_c())); time.sleep(min(30.0, max(0.0, a.cold - (time.monotonic() - c0))))
        if a.cold_tol is not None and ref is not None:
            while die_c() > ref + a.cold_tol and time.monotonic() - c0 < a.cold_max:
                time.sleep(5.0)
        R['sessions'][str(si)].update(cold_s=time.monotonic() - c0, die_C_at_baseline=die_c())
        t0 = time.time(); time.sleep(BASE); R['spans'].append(dict(session=si, item='idle:baseline', start=t0, end=time.time()))
        if cond == 'warmup':
            for j in range(1, a.warmup_spans + 1):
                lab = '' if a.warmup_spans == 1 else str(j)   # one span keeps the v3 labels
                gap(si, f'pre-warmup{lab}'); run_span(si, f'warmup:unmeasured{":" + lab if lab else ""}')
        for k in range(1, a.k + 1):
            gap(si, f'pre-{k}'); run_span(si, f'span:{k}')
        g0 = time.time(); time.sleep(GAP); R['spans'].append(dict(session=si, item='idle:after:last', start=g0, end=time.time()))
        R['sessions'][str(si)].update(status='complete', end_snapshot=snapshot()); save(out, R)
        print(f'session {si} ({cond}) complete', flush=True)


if __name__ == '__main__':
    _o = blocked_order(16)
    assert all(sorted(_o[i:i + 2]) == ['none', 'warmup'] for i in range(0, 16, 2)), _o
    main()
