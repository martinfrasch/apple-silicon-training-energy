#!/usr/bin/env python3
"""Analysis of the warm-up experiment (pre-specification claudedocs/PREREG_APPLE_ENERGY_INSTRUMENT_2026-11-15_DRAFT.md,
sections 4-7; revised after the independent review claudedocs/reviews/ENERGY_FABLE_REVIEW_2026-11-20.md).
No participant data. Unit of analysis: the measurement session.
Inputs: warmup_session.py spans.json, the powermetrics plist (samplers cpu_power, gpu_power, ane_power, thermal, tasks)
and, optionally, the shelly_log.py JSON lines covering the run.
1. Sample times, per session (baseline start to the end of the last gap): read_samples/fit_clock from
   scripts/powermetrics_reader.py. Criterion: margin >= -CLOCK_TOL under the 'end' or 'start' stamp
   hypothesis. A session that fails is excluded (and replaced, step 5); there is no fallback timing.
2. Per span: GPU, CPU, ANE joules (boundary samples apportioned by overlap); CPU+GPU+ANE net of the session's idle
   baseline and net of the preceding 20 s gap; GPU-active and thermal-nominal shares; top background process CPU s
   from the `tasks` sampler, excluding the runner PIDs and powermetrics (reported separately).
3. Shelly (secondary): wall power is a ~1 Hz held register that lags and smears edges, so wall measures use interiors
   (HEAD s after the start, TAIL s before the end) of spans and gaps: wall_plateau_net = (span-interior mean -
   gap-interior mean) x span length (descriptive); agreement = (wall span - gap interior means) / (powermetrics span -
   gap interior means), as a log ratio with repeated-measures limits of agreement (session as cluster). Sensitivity:
   lag-shifted span mean (lag from correlation with powermetrics power) net of the gap interior.
4. Per session and measure: b = first-span coefficient of e_k = a + b[k=1] + c k (k = 1..K) as a fraction of the
   session's mean span energy; c likewise; D = (e_1 - mean e_2..K) / mean; second-span deviation (consistency check).
5. Exclusions (whole session): incomplete; clock criterion failed; thermal or performance warning level > 0 in
   `pmset -g therm` at start or end; GPU contamination (mean GPU power > GPU_IDLE_W in the interior of the baseline or of
   any pre-span gap; interiors because boundary samples apportion part of a span's energy to the adjacent idle period).
   Each excluded planned session is replaced by the first unused, non-excluded spare (sessions > --planned) of the same
   condition. Baseline CPU power > 1.5 x median excludes the session from the CPU+GPU measures only.
   Sensitivity set: planned sessions with GPU-contaminated ones kept in. Loss mismatches are reported.
6. Tests per measure: Test 1 one-sided t (b < 0) over 'none' sessions; Test 2 TOST |b| < 1 % over 'warmup' sessions;
   Welch contrast with 95 % CI; decision table on the primary measure (GPU only). 'Opposite direction' only when
   Test 1 fails and b > 0 is itself significant (one-sided, alpha 0.05).
Writes <out>/warmup_analysis.json.
Usage: python scripts/warmup_analyse.py --spans S --pm P [--shelly J ...]
       [--planned 24];   --selftest (synthetic run with known answers; must pass before real data are analysed)
"""
import argparse, hashlib, json, plistlib, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from runenv import env_record   # noqa: E402
from powermetrics_reader import read_samples, fit_clock   # noqa: E402

MARGIN, ALPHA, BASE_X, MAX_LAG = 0.01, 0.05, 1.5, 5.0
CLOCK_TOL, GPU_IDLE_W, HEAD, TAIL = 0.005, 0.2, 5.0, 3.0
PRIMARY = 'gpu_only'
MEASURES = ['gpu_only', 'cpu_gpu_net_session', 'cpu_gpu_net_pregap', 'wall_plateau_net', 'wall_lagshift_net']
CPU_MEASURES = {'cpu_gpu_net_session', 'cpu_gpu_net_pregap'}
NO_WARN = ('No thermal warning level has been recorded', 'No performance warning level has been recorded')


def therm_warning(txt):
    if all(n in txt for n in NO_WARN):
        return False
    lv = re.findall(r'(?i)(?:thermal|performance) warning level\D{0,20}?(\d+)', txt)
    if lv:
        return any(int(x) > 0 for x in lv)
    raise ValueError(f'unparsed `pmset -g therm` output, decide by hand: {txt!r}')


def session_clock(X, lo, hi):
    idx = np.nonzero((X['ts'] >= lo - 2) & (X['ts'] <= hi + 2))[0]
    assert len(idx) > 10 and np.all(np.diff(idx) == 1), 'session samples missing or not contiguous'
    dur = X['elapsed_ns'][idx] / 1e9; C = np.concatenate([[0.0], np.cumsum(dur)])
    hyp = {'end': fit_clock(X['ts'][idx], C[1:]), 'start': fit_clock(X['ts'][idx], C[:-1])}
    use = max(hyp, key=lambda k: hyp[k]['margin_s']); A, b = hyp[use]['A'], hyp[use]['b']
    return idx, A + b * C[:-1], A + b * C[1:], dict(fits=hyp, used=use, n=int(len(idx)),
                                                    criterion_passed=bool(hyp[use]['margin_s'] >= -CLOCK_TOL))


class PM:
    """powermetrics samples of one session with reconstructed [t0, t1]."""
    def __init__(self, X, idx, t0, t1):
        self.X, self.idx, self.t0, self.t1 = X, idx, t0, t1

    def w(self, s0, s1):
        assert self.t0[0] <= s0 and self.t1[-1] >= s1, f'interval {s0}-{s1} outside the session recording'
        return np.clip(np.minimum(self.t1, s1) - np.maximum(self.t0, s0), 0, None) / (self.t1 - self.t0)

    def joules(self, key, s0, s1):
        return float((self.X[key][self.idx] * self.w(s0, s1)).sum() / 1000)

    def total_j(self, s0, s1):
        return sum(self.joules(k, s0, s1) for k in ('cpu_mj', 'gpu_mj', 'ane_mj'))

    def power_w(self):
        x = self.X; d = self.t1 - self.t0
        return (x['cpu_mj'][self.idx] + x['gpu_mj'][self.idx] + x['ane_mj'][self.idx]) / 1000 / d


class Wall:
    """Shelly readings as a held register; reading time = midpoint of the request (Mac wall clock)."""
    def __init__(self, files):
        raw = [json.loads(l) for f in files for l in open(f) if l.strip()]
        ok = sorted((r for r in raw if 'error' not in r), key=lambda r: r['w0'])
        self.n_errors = len(raw) - len(ok); self.n = len(ok)
        self.t = np.array([(r['w0'] + r['w1']) / 2 for r in ok]); self.p = np.array([r['apower'] for r in ok], float)
        e = [r['aenergy']['total'] for r in ok if r.get('aenergy')]
        self.counter_j = (e[-1] - e[0]) * 3600.0 if e else None

    def at(self, tau):
        i = np.searchsorted(self.t, tau, side='right') - 1
        return np.where(i >= 0, self.p[np.clip(i, 0, None)], np.nan)

    def mean_w(self, a, b):
        """Mean held power on [a, b]; None if not covered or a reading gap > 2 s."""
        if b <= a or self.t[0] > a or self.t[-1] < b:
            return None
        inside = self.t[(self.t >= a) & (self.t <= b)]
        if np.diff(np.concatenate([[a], inside, [b]])).max() > 2.0:
            return None
        return float(self.at(np.arange(a, b, 0.02)).mean())

    def integrated_j(self):
        return float(np.sum(self.p[:-1] * np.diff(self.t)))


def interior(s):
    return s['start'] + HEAD, s['end'] - TAIL


def estimate_lag(wall, segs):
    """segs: [(t1, power W)] per analysed session. Shift (0..MAX_LAG s) maximising the correlation with wall power."""
    g, x = [], []
    for t1, pw in segs:
        gg = np.arange(max(t1[0], wall.t[0]), min(t1[-1], wall.t[-1] - MAX_LAG), 0.1)
        g.append(gg); x.append(pw[np.clip(np.searchsorted(t1, gg), 0, len(t1) - 1)])
    g, x = np.concatenate(g), np.concatenate(x)
    lags = np.round(np.arange(0, MAX_LAG + 1e-9, 0.1), 1)
    r = [float(np.corrcoef(x, wall.at(g + L))[0, 1]) for L in lags]
    i = int(np.argmax(r))
    return float(lags[i]), dict(zip(map(str, lags), r)), bool(i in (0, len(lags) - 1))


def fit_b(y):
    K = len(y); k = np.arange(1, K + 1); X = np.column_stack([np.ones(K), k == 1, k]).astype(float)
    coef = np.linalg.lstsq(X, y, rcond=None)[0]; m = y.mean()
    return dict(b=float(coef[1] / m), c=float(coef[2] / m), D=float((y[0] - y[1:].mean()) / m),
                second_span_dev=float((y[1] - (coef[0] + 2 * coef[2])) / m), mean_j=float(m))


def tests(bn, bw):
    out = dict(n_none=len(bn), n_warmup=len(bw), mean_b_none=float(np.mean(bn)) if len(bn) else None,
               mean_b_warmup=float(np.mean(bw)) if len(bw) else None)
    if len(bn) >= 2:
        p = float(stats.ttest_1samp(bn, 0.0, alternative='less').pvalue)
        out.update(test1_p=p, test1_pass=bool(p < ALPHA), opposite_p=float(stats.ttest_1samp(bn, 0.0, alternative='greater').pvalue))
    if len(bw) >= 2:
        p = max(stats.ttest_1samp(bw, -MARGIN, alternative='greater').pvalue, stats.ttest_1samp(bw, MARGIN, alternative='less').pvalue)
        out.update(test2_p=float(p), test2_pass=bool(p < ALPHA))
    if len(bn) >= 2 and len(bw) >= 2:
        w = stats.ttest_ind(bn, bw, equal_var=False); ci = w.confidence_interval(0.95)
        out.update(contrast=float(np.mean(bn) - np.mean(bw)), contrast_ci95=[float(ci.low), float(ci.high)], contrast_p=float(w.pvalue))
    return out


def decide(t):
    if 'test1_pass' not in t or 'test2_pass' not in t:
        return 'not decidable: fewer than 2 sessions in a condition'
    if not t['test1_pass'] and t['opposite_p'] < ALPHA:
        return 'opposite direction (b > 0 in none sessions, one-sided p < 0.05): no confirmatory reading; reported descriptively'
    return {(True, True): 'warm-up effect replicated and removed by one warm-up span',
            (True, False): 'effect replicated, removal not shown; see the between-condition contrast',
            (False, True): 'pilot effect not replicated; removal moot',
            (False, False): 'inconclusive; see the curves'}[(t['test1_pass'], t['test2_pass'])]


def rm_loa(d, g):
    """Bland & Altman (2007) limits of agreement for repeated measures where the true value varies."""
    d, g = np.asarray(d), np.asarray(g); u = np.unique(g); n, N = len(u), len(d)
    m = np.array([(g == x).sum() for x in u]); mu = np.array([d[g == x].mean() for x in u])
    msw = sum(((d[g == x] - y) ** 2).sum() for x, y in zip(u, mu)) / (N - n)
    msb = (m * (mu - d.mean()) ** 2).sum() / (n - 1) if n > 1 else 0.0
    var = max(msb - msw, 0.0) / ((N ** 2 - (m ** 2).sum()) / ((n - 1) * N)) + msw if n > 1 else msw
    sd = float(np.sqrt(var)); md = float(d.mean())
    return dict(n_spans=N, n_sessions=n, mean_log_ratio=md, sd=sd, ratio=float(np.exp(md)),
                ratio_loa95=[float(np.exp(md - 1.96 * sd)), float(np.exp(md + 1.96 * sd))])


def analysis_sets(sessions, planned):
    """Primary set with spare replacement; sensitivity set keeps GPU-contaminated planned sessions."""
    def reasons(v, gpu=True):
        return [r for r in ('incomplete', 'clock_failed', 'thermal_warning') + (('gpu_contaminated',) if gpu else ()) if v.get(r)]
    spares = [s for s in sorted(sessions) if s > planned and not reasons(sessions[s])]
    primary, repl = [], {}
    for s in sorted(x for x in sessions if x <= planned):
        if not reasons(sessions[s]):
            primary.append(s); continue
        sp = next((x for x in spares if sessions[x]['condition'] == sessions[s]['condition']), None)
        if sp is not None:
            spares.remove(sp); primary.append(sp); repl[s] = sp
    sens = [s for s in sorted(sessions) if s <= planned and not reasons(sessions[s], gpu=False)]
    return dict(primary=primary, sens_incl_gpu_contaminated=sens), repl


def analyse(spans_path, pm_path, shelly_files, out_path, planned=24):
    env = env_record([__file__, ROOT / 'scripts/powermetrics_reader.py'])
    R = json.load(open(spans_path)); S = R['spans']; K = int(R['meta']['args']['k'])
    assert K >= 3, 'b needs K >= 3 spans per session'
    pids = {s['pid'] for s in R['meta']['starts'] if 'pid' in s}
    assert pids, 'spans.json has no runner PID: cannot separate workload from background in the tasks sampler'
    X = read_samples(pm_path, max(s['end'] for s in S) + 5, tasks=True)
    wall = Wall(shelly_files) if shelly_files else None
    rows, sessions, pms = [], {}, {}
    for sk, sv in sorted(R['sessions'].items(), key=lambda kv: int(kv[0])):
        si = int(sk); info = dict(condition=sv['condition'], status=sv['status'], cold_s=sv.get('cold_s'),
                                  die_C_at_baseline=sv.get('die_C_at_baseline'),
                                  quiet_apps_running=[(sv.get(x) or {}).get('quiet_apps_running') for x in ('start_snapshot', 'end_snapshot')])
        sessions[si] = info
        if sv['status'] != 'complete':
            info['incomplete'] = True; continue
        info['thermal_warning'] = any(therm_warning((sv.get(x) or {}).get('therm') or '') for x in ('start_snapshot', 'end_snapshot'))
        ss = [s for s in S if s['session'] == si]
        idx, t0, t1, info['clock'] = session_clock(X, ss[0]['start'], ss[-1]['end'])
        info['clock_failed'] = not info['clock']['criterion_passed']
        pm = pms[si] = PM(X, idx, t0, t1); dur = t1 - t0
        prev, base, idle_gpu = None, None, []
        for s in ss:
            L = s['end'] - s['start']; w = pm.w(s['start'], s['end'])
            J = {c: pm.joules(f'{c}_mj', s['start'], s['end']) for c in ('cpu', 'gpu', 'ane')}
            bg, wl, pmc = {}, 0.0, 0.0
            for j in np.nonzero(w)[0]:
                for pid, name, ms in X['tasks'][idx[j]]:
                    v = ms / 1000 * dur[j] * w[j]
                    if pid in pids:
                        wl += v
                    elif name == 'powermetrics':
                        pmc += v
                    else:
                        bg[name] = bg.get(name, 0.0) + v
            top = max(bg.items(), key=lambda kv: kv[1]) if bg else (None, 0.0)
            a, b = interior(s)
            r = dict(session=si, item=s['item'], seconds=L, gpu_j=J['gpu'], cpu_j=J['cpu'], ane_j=J['ane'], total_j=sum(J.values()),
                     gpu_w=J['gpu'] / L, share_gpu_active=float((w * (X['gpu_idle'][idx] < 0.5)).sum() / w.sum()),
                     share_thermal_nominal=float((w * X['thermal_nominal'][idx]).sum() / w.sum()),
                     workload_cpu_s=wl, powermetrics_cpu_s=pmc, top_background=dict(name=top[0], cpu_s=top[1]),
                     loss=s.get('loss'), die_C_start=s.get('die_C_start'), die_C_end=s.get('die_C_end'),
                     pm_interior_w=pm.total_j(a, b) / (b - a) if b > a else None,
                     wall_interior_w=wall.mean_w(a, b) if wall else None)
            if s['item'] == 'idle:baseline' or s['item'].startswith('idle:gap:pre-'):
                idle_gpu.append(pm.joules('gpu_mj', a, b) / (b - a))   # interior: boundary samples share a span's energy
            if s['item'].startswith('span:'):
                r.update(k=int(s['item'].split(':')[1]), gpu_only=J['gpu'],
                         cpu_gpu_net_session=r['total_j'] - base['total_j'] / base['seconds'] * L,
                         cpu_gpu_net_pregap=r['total_j'] - prev['total_j'] / prev['seconds'] * L, gap_item=prev['item'])
                if wall and r['wall_interior_w'] is not None and prev['wall_interior_w'] is not None:
                    r['wall_plateau_net'] = (r['wall_interior_w'] - prev['wall_interior_w']) * L
                    r['agree_wall_w'] = r['wall_interior_w'] - prev['wall_interior_w']
                    r['agree_pm_w'] = r['pm_interior_w'] - prev['pm_interior_w']
            rows.append(r)
            if s['item'] == 'idle:baseline':
                base = r; info['baseline_cpu_w'] = r['cpu_j'] / L
            if s['item'].startswith('idle:gap'):
                prev = r
        info['max_idle_gpu_w'] = max(idle_gpu); info['gpu_contaminated'] = bool(max(idle_gpu) > GPU_IDLE_W)
        losses = [r['loss'] for r in rows if r['session'] == si and r['loss'] is not None]
        mode = max(set(losses), key=losses.count)
        info['loss_mismatch_items'] = [r['item'] for r in rows if r['session'] == si and r['loss'] not in (None, mode)]
        ks = sorted(r['k'] for r in rows if r['session'] == si and 'k' in r)
        assert ks == list(range(1, K + 1)), f'session {si}: measured spans {ks}'
    med = float(np.median([v['baseline_cpu_w'] for v in sessions.values() if 'baseline_cpu_w' in v]))
    for v in sessions.values():
        if 'baseline_cpu_w' in v:
            v['baseline_contaminated'] = bool(v['baseline_cpu_w'] > BASE_X * med)
    sets, repl = analysis_sets(sessions, planned)

    lag = lag_curve = lag_at_bound = None
    if wall and sets['primary']:
        lag, lag_curve, lag_at_bound = estimate_lag(wall, [(pms[si].t1, pms[si].power_w()) for si in sets['primary']])
        for r in rows:
            if 'k' in r and r['session'] in pms:
                s = next(x for x in S if x['session'] == r['session'] and x['item'] == r['item'])
                gi = next(x for x in rows if x['session'] == r['session'] and x['item'] == r['gap_item'])
                j = wall.mean_w(s['start'] + lag, s['end'] + lag)
                if j is not None and gi['wall_interior_w'] is not None:
                    r['wall_lagshift_net'] = (j - gi['wall_interior_w']) * r['seconds']

    def run_set(members):
        per_session, res = {}, {}
        for meas in MEASURES:
            bs = {'none': [], 'warmup': []}
            for si in members:
                v = sessions[si]
                if meas in CPU_MEASURES and v['baseline_contaminated']:
                    continue
                sp = sorted((r for r in rows if r['session'] == si and 'k' in r), key=lambda r: r['k'])
                if any(meas not in r for r in sp):
                    continue
                f = fit_b(np.array([r[meas] for r in sp])); f['curve'] = [r[meas] / f['mean_j'] for r in sp]
                per_session.setdefault(meas, {})[si] = f; bs[v['condition']].append(f['b'])
            ps = per_session.get(meas, {})
            cond = lambda c: [s for s in ps if sessions[s]['condition'] == c]
            res[meas] = dict(b=tests(bs['none'], bs['warmup']),
                             D_secondary=tests([ps[s]['D'] for s in cond('none')], [ps[s]['D'] for s in cond('warmup')]),
                             consistency=dict(mean_b_warmup=float(np.mean([ps[s]['b'] for s in cond('warmup')])) if cond('warmup') else None,
                                              mean_second_span_dev_none=float(np.mean([ps[s]['second_span_dev'] for s in cond('none')])) if cond('none') else None),
                             mean_curve={c: np.mean([ps[s]['curve'] for s in cond(c)], 0).tolist() for c in ('none', 'warmup') if cond(c)},
                             mean_c=float(np.mean([p['c'] for p in ps.values()])) if ps else None)
        return res, per_session
    results, per_session = {}, {}
    for name, members in sets.items():
        results[name], per_session[name] = run_set(members)

    agree = None
    if wall:
        cand = [r for r in rows if 'k' in r and r['session'] in sets['primary'] and not sessions[r['session']]['baseline_contaminated']]
        pairs = [(r['session'], np.log(r['agree_wall_w'] / r['agree_pm_w'])) for r in cand
                 if r.get('agree_wall_w', 0) > 0 and r.get('agree_pm_w', 0) > 0]
        agree = dict(method='interior means (HEAD/TAIL trimmed) of span minus preceding gap, wall over powermetrics',
                     n_candidate_spans=len(cand), n_dropped_nonpositive_or_missing=len(cand) - len(pairs),
                     wall_over_powermetrics=rm_loa([p[1] for p in pairs], [p[0] for p in pairs]) if len(pairs) > 2 else None,
                     lag_s=lag, lag_at_search_bound=lag_at_bound, lag_correlation=lag_curve, shelly_readings=wall.n,
                     shelly_errors=wall.n_errors, apower_integral_j=wall.integrated_j(), aenergy_counter_j=wall.counter_j,
                     aenergy_quantum_note='aenergy moves in ~0.119 Wh (~430 J) steps: whole-run check only')
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    git = lambda *c: subprocess.run(['git', '-C', str(ROOT), *c], capture_output=True, text=True).stdout.strip()
    out = dict(meta=dict(script=str(Path(__file__).resolve().relative_to(ROOT)), script_sha256=h(__file__), git_hash=git('rev-parse', 'HEAD'),
                         git_dirty=git('status', '--porcelain', 'scripts').splitlines(), spans=str(spans_path), spans_sha256=h(spans_path),
                         pm=str(pm_path), shelly=[str(f) for f in shelly_files], unit_of_analysis='measurement session',
                         splitter=None, groups_passed=None, primary_measure=PRIMARY, margin=MARGIN, alpha=ALPHA, planned=planned,
                         clock_tol_s=CLOCK_TOL, gpu_idle_w=GPU_IDLE_W, interior_head_tail_s=[HEAD, TAIL], environment=env),
               n_samples=int(len(X['ts'])), runner_pids=sorted(pids), attempts_aborted=len(R.get('attempts', [])),
               sessions=sessions, replacements=repl, analysis_sets=sets, baseline_cpu_w_median=med, results=results,
               decision_primary=decide(results['primary'][PRIMARY]['b']), meter_agreement=agree, per_session=per_session, spans=rows)
    out_path.write_text(json.dumps(out, indent=1, default=float))
    return out


def selftest():
    """Synthetic run at the design's lengths (60 s baseline, 20 s gaps, 60 s spans), 8 planned + 2 spare sessions:
    GPU 40 W in spans, first measured span 2 % low in 'none' sessions; CPU 3 W idle, 5 W in spans; wall =
    1.3 x (CPU+GPU) + 20 W through a 1-s register 1.8 s late. Session 2 (warmup) has 1 W GPU in its gaps (contaminated),
    session 3 (none) has stamps shifted by 1.5 s (clock fails): both must be replaced by spares 10 and 9."""
    rng = np.random.default_rng(7); K, conds, planned = 4, ['none', 'warmup'] * 5, 8
    d = WORK / 'selftest' / datetime.now().strftime('%Y-%m-%d_%H%M%S'); d.mkdir(parents=True)
    T, spans, sess, segs = 1.8e9, [], {}, []   # segs: (start, end, gpu W, cpu W)
    therm = 'Note: ' + '\nNote: '.join(NO_WARN)
    t = T + 3.0
    def add(si, item, L, gpu, cpu, **kw):
        nonlocal t
        spans.append(dict(session=si, item=item, start=t, end=t + L, **kw)); segs.append((t, t + L, gpu, cpu)); t += L
    bounds = {}
    for si, c in enumerate(conds, 1):
        sess[str(si)] = dict(condition=c, status='complete', start_snapshot=dict(therm=therm), end_snapshot=dict(therm=therm))
        segs.append((t, t + 5, 0.0, 3.0)); t += 5; b0 = t
        gg = 1.0 if si == 2 else 0.0
        add(si, 'idle:baseline', 60, 0.0, 3.0)
        if c == 'warmup':
            add(si, 'idle:gap:pre-warmup', 20, gg, 3.0); add(si, 'warmup:unmeasured', 60, 40.0, 5.0, loss=0.5)
        for k in range(1, K + 1):
            g = 40.0 * (1 - (0.02 if (k == 1 and c == 'none') else 0.0)) * (1 + 0.001 * rng.standard_normal())
            add(si, f'idle:gap:pre-{k}', 20, gg, 3.0); add(si, f'span:{k}', 60, g, 5.0, loss=0.5)
        add(si, 'idle:after:last', 20, 0.0, 3.0); bounds[si] = (b0, t)
    end = t + 5
    fine = T + np.arange(int((end - T) * 1000)) * 0.001   # not np.arange(T, end, 0.001): rounding builds up at epoch magnitude
    gp = np.zeros_like(fine); cp = np.full_like(fine, 3.0)
    for a, b, g, c in segs:
        m = (fine >= a) & (fine < b); gp[m] = g; cp[m] = c
    cg, cc = np.concatenate([[0], np.cumsum(gp) * 0.001]), np.concatenate([[0], np.cumsum(cp) * 0.001])
    with open(d / 'pm.plist', 'wb') as f:
        s0 = T
        while s0 < end - 0.3:
            L = 0.15 + 0.01 * rng.random(); i0, i1 = int((s0 - T) * 1000), int((s0 + L - T) * 1000)
            stamp = s0 + L + (1.5 if bounds[3][0] + 30 < s0 < bounds[3][1] - 30 else 0.0)   # session 3: broken clock
            p = dict(timestamp=datetime.fromtimestamp(int(stamp), timezone.utc).replace(tzinfo=None), elapsed_ns=int(L * 1e9),
                     processor=dict(cpu_energy=float(cc[i1] - cc[i0]) * 1000, gpu_energy=float(cg[i1] - cg[i0]) * 1000, ane_energy=0.0),
                     gpu=dict(idle_ratio=0.0 if gp[i0] > 0 else 1.0), thermal_pressure='Nominal',
                     tasks=[dict(pid=111, name='python3.12', cputime_ms_per_s=900.0), dict(pid=5, name='mds', cputime_ms_per_s=20.0),
                            dict(pid=9, name='powermetrics', cputime_ms_per_s=300.0)])
            f.write(plistlib.dumps(p) + b'\x00'); s0 += L
    W = lambda tau: 1.3 * (np.interp(tau, fine, gp) + np.interp(tau, fine, cp)) + 20.0
    with open(d / 'shelly.jsonl', 'w') as f:
        for tau in np.arange(T, end, 0.2):
            u = np.floor(tau); val = float(np.mean(W(np.linspace(u - 1 - 1.8, u - 1.8, 50))))
            f.write(json.dumps(dict(w0=tau, w1=tau + 0.04, apower=round(val, 1), aenergy=dict(total=0.0))) + '\n')
    R = dict(meta=dict(args=dict(k=str(K)), conditions=conds, starts=[dict(pid=111)]), spans=spans, sessions=sess, attempts=[])
    (d / 'spans.json').write_text(json.dumps(R))
    o = analyse(d / 'spans.json', d / 'pm.plist', [d / 'shelly.jsonl'], d / 'warmup_analysis.json', planned=planned)
    S_ = o['sessions']
    assert S_[2]['gpu_contaminated'] and not S_[1]['gpu_contaminated'], (S_[2]['max_idle_gpu_w'], S_[1]['max_idle_gpu_w'])
    assert S_[3]['clock_failed'] and all(not S_[s]['clock_failed'] for s in S_ if s != 3), {s: S_[s]['clock'] for s in S_}
    assert o['replacements'] == {2: 10, 3: 9}, o['replacements']
    assert 2 in o['analysis_sets']['sens_incl_gpu_contaminated'] and 2 not in o['analysis_sets']['primary']
    g1 = [r for r in o['spans'] if r['item'] == 'span:2' and r['session'] == 1][0]
    exp = [s for s in spans if s['session'] == 1 and s['item'] == 'span:2'][0]
    # overlap apportioning under-counts a load edge inside a ~0.15 s sample by ~1 J per edge (~0.1 % of a 60 s span)
    assert abs(g1['gpu_j'] / (np.interp(exp['start'] + 30, fine, gp) * 60) - 1) < 0.003, g1
    assert g1['top_background']['name'] == 'mds' and abs(g1['workload_cpu_s'] - 54.0) < 0.2 and abs(g1['powermetrics_cpu_s'] - 18.0) < 0.1, g1
    B = o['results']['primary']['gpu_only']['b']
    assert B['n_none'] == 4 and B['n_warmup'] == 4, B
    assert abs(B['mean_b_none'] + 0.02) < 0.003 and abs(B['mean_b_warmup']) < 0.003, B
    assert B['test1_pass'] and B['test2_pass'], B
    Bw = o['results']['primary']['wall_plateau_net']['b']; true_wall_b = -0.02 * 40 / 42   # wall net = 1.3 (GPU + 2 W)
    assert abs(Bw['mean_b_none'] - true_wall_b) < 0.003 and abs(Bw['mean_b_warmup']) < 0.003, Bw
    a = o['meter_agreement']; rat = a['wall_over_powermetrics']['ratio']
    assert a['n_dropped_nonpositive_or_missing'] == 0 and abs(rat / 1.3 - 1) < 0.005, a
    assert 0.5 <= a['lag_s'] <= 3.5 and not a['lag_at_search_bound'], a['lag_s']
    assert therm_warning('Thermal warning level set to 2.') and not therm_warning('Thermal warning level set to 0.')
    print(f"selftest passed: replacements {o['replacements']}, b none {B['mean_b_none']:+.4f} (true -0.02), b warmup "
          f"{B['mean_b_warmup']:+.4f} (true 0), wall b none {Bw['mean_b_none']:+.4f} (true {true_wall_b:+.4f}), "
          f"wall/pm {rat:.4f} (true 1.3), lag {a['lag_s']} s; decision: {o['decision_primary']}  [{d}]")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--spans', type=Path); ap.add_argument('--pm', type=Path)
    ap.add_argument('--shelly', type=Path, nargs='*', default=[]); ap.add_argument('--out', type=Path)
    ap.add_argument('--planned', type=int, default=24); ap.add_argument('--selftest', action='store_true'); a = ap.parse_args()
    if a.selftest:
        return selftest()
    out = a.out or a.spans.parent / 'warmup_analysis.json'
    o = analyse(a.spans, a.pm, a.shelly, out, a.planned)
    print(json.dumps(dict(sessions={k: dict(condition=v['condition'], **{x: v.get(x) for x in ('incomplete', 'clock_failed', 'thermal_warning',
                                                                                              'gpu_contaminated', 'baseline_contaminated', 'max_idle_gpu_w')})
                                    for k, v in o['sessions'].items()},
                          replacements=o['replacements'], primary=o['results']['primary'][PRIMARY]['b'], decision=o['decision_primary'],
                          agreement=(o['meter_agreement'] or {}).get('wall_over_powermetrics')), indent=1, default=str))
    print('->', out)


if __name__ == '__main__':
    main()
