"""Descriptive quantities for the preprint that the frozen analysis output holds only row by row (answers the 2026-11-24
manuscript review: absolute powers, transient by span position, per-session extremes, secondary measures, meter facts).
Reads analysis_v5.json only; writes preprint_descriptives_v5.json next to it. Descriptive, not pre-specified."""
import hashlib, json, sys
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from runenv import env_record   # noqa: E402

RUN = WORK / 'run.noindex/v5_2026-11-22'
SRC, OUT, SPANS, N = RUN / 'analysis_v5.json', RUN / 'preprint_descriptives_v5.json', RUN / 'spans.json', 60
if len(sys.argv) == 5:   # v6 per workload: <analysis_W.json> <spans_W.json> <out.json> <n>; no arguments = v5 as before
    SRC, SPANS, OUT, N = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])

raw = SRC.read_bytes(); d = json.loads(raw)
g = d['results']['primary']['gpu_only']; A = set(g['sessions'])   # the 60 analysed sessions
S = [s for s in d['spans'] if s['session'] in A]
load = [s for s in S if 'k' in s]
assert len(A) == N and len(load) == N * 14, (len(A), len(load))
gap = {(s['session'], s['item']): s for s in S if s['item'].startswith('idle:gap:')}

def mean(x):
    x = [v for v in x if v is not None]; return float(np.mean(x)) if x else None

by_k = {}
for k in range(1, 15):
    r = [s for s in load if s['k'] == k]
    pairs = [(s['agree_wall_w'], s['agree_pm_w']) for s in r if s.get('agree_wall_w') and s.get('agree_pm_w') and s['agree_wall_w'] > 0 and s['agree_pm_w'] > 0]
    by_k[k] = dict(n=len(r), seconds=mean([s['seconds'] for s in r]), gpu_w=mean([s['gpu_w'] for s in r]),
                   die_C_start=mean([s['die_C_start'] for s in r]), die_C_end=mean([s['die_C_end'] for s in r]),
                   pm_interior_w=mean([s['pm_interior_w'] for s in r]), wall_interior_w=mean([s['wall_interior_w'] for s in r]),
                   ratio_geomean=float(np.exp(np.mean([np.log(w / p) for w, p in pairs]))) if pairs else None, n_ratio=len(pairs),
                   share_thermal_nominal_min=float(min(s['share_thermal_nominal'] for s in r)))
gaps = [gap[(s['session'], s['gap_item'])] for s in load if (s['session'], s.get('gap_item')) in gap]
absolute = dict(span_pm_interior_w=mean([s['pm_interior_w'] for s in load]), span_wall_interior_w=mean([s['wall_interior_w'] for s in load]),
                gap_pm_interior_w=mean([s['pm_interior_w'] for s in gaps]), gap_wall_interior_w=mean([s['wall_interior_w'] for s in gaps]),
                increment_wall_w=mean([s.get('agree_wall_w') for s in load]), increment_pm_w=mean([s.get('agree_pm_w') for s in load]),
                increment_pm_w_range=[float(min(s['agree_pm_w'] for s in load if s.get('agree_pm_w'))), float(max(s['agree_pm_w'] for s in load if s.get('agree_pm_w')))],
                cpu_share_of_onchip_span_energy=float(sum(s['cpu_j'] for s in load) / sum(s['total_j'] for s in load)),
                ane_j_max=float(max(s['ane_j'] for s in load)))
ps = d['per_session']['primary']['gpu_only']
per_session = {f'{m}_{w}': dict(min=float(min(ps[str(s)]['windows'][w][m] for s in A)), max=float(max(ps[str(s)]['windows'][w][m] for s in A)))
               for m in ('P', 'R') for w in ('3', '6')}
sec = {}
for meas in ('cpu_gpu_net_session', 'wall_plateau_net'):
    x = d['results']['primary'][meas]
    sec[meas] = dict(n=x['n'], **{f'{m}_6_{e}': dict(est=x['windows']['6'][m][e]['est'], ci90=x['windows']['6'][m][e]['ci90'])
                                  for m in ('P', 'R') for e in ('T_min', 'T_max')})
sess = d['sessions']
meter = dict(readings=d['meter_agreement']['shelly_readings'], zero_readings=d['meter_agreement']['shelly_zero_readings'],
             request_errors=d['meter_agreement']['shelly_errors'], apower_integral_j=d['meter_agreement']['apower_integral_j'],
             aenergy_counter_j=d['meter_agreement']['aenergy_counter_j'],
             cooldown_counter_over_held=mean([c['counter_w'] / c['held_mean_w'] for c in (sess[str(s)].get('wall_cooldown_w') or {} for s in A)
                                              if c.get('counter_w') and c.get('held_mean_w')]),
             cooldown_sessions_with_both=sum(1 for s in A if (sess[str(s)].get('wall_cooldown_w') or {}).get('held_mean_w') and (sess[str(s)].get('wall_cooldown_w') or {}).get('counter_w')),
             max_idle_gpu_w=float(max(sess[str(s)]['max_idle_gpu_w'] for s in A)))
resid_lag1 = {f'{m}_{w}': g['windows'][w][m]['resid_lag1'] for w in g['windows'] for m in ('P', 'R')}
RS = json.loads(SPANS.read_bytes()); T = [x for x in RS['spans'] if x['session'] in A]   # run file: span times
starts = sorted(x['start'] for x in T); ends = sorted(x['end'] for x in T)
out = dict(meta=dict(script=str(Path(__file__).relative_to(ROOT)), source=str(SRC), source_sha256=hashlib.sha256(raw).hexdigest(),
                     note=f'descriptive, not pre-specified; analysed sessions 1-{N} of the primary set; run_hours from the spans file (first to last span of those sessions)', spans=str(SPANS), spans_sha256=hashlib.sha256(SPANS.read_bytes()).hexdigest(), environment=env_record([__file__])),
           by_span_position=by_k, absolute=absolute, per_session_extremes=per_session, secondary_measures_w6=sec, meter=meter,
           resid_lag1=resid_lag1, run_hours=(ends[-1] - starts[0]) / 3600)
tmp = OUT.with_suffix('.tmp'); tmp.write_text(json.dumps(out, indent=1, default=float)); tmp.replace(OUT)
print(OUT)
