"""POST HOC (not pre-specified): room temperature from an Eve Room sensor against the v5 energy run.

The v5 pre-registration (frozen r5, 93944f9) states that no room sensor was used. The author placed an Eve Room
monitor on the desk about 1 m from the Mac Studio and exported its history on 2026-11-24. This script is descriptive:
it relates each analysed session's room temperature to its start temperature T_s and to the per-session window
estimates P_w, R_w that the frozen analysis wrote. It does not change, re-test or replace any pre-registered reading.

Usage: python v5_room_posthoc.py <v5 run folder> <eve folder> <out.json>
v6 (prereg v6 §6, per workload): python v5_room_posthoc.py <run> <eve> <out.json> <analysis_W.json> <spans_W.json> <n>
The v6 form only changes which files are read and the expected session count; the method is unchanged.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm

TZ = 'America/Los_Angeles'   # Eve export times are local (newest reading 14:11, exported 14:16 PST)


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def eve(path, col):
    d = pd.read_excel(path, header=3); d.columns = ['ts', col]
    d['t'] = pd.to_datetime(d['ts']).dt.tz_localize(TZ).map(lambda x: x.timestamp())
    return d.sort_values('t')[['t', col]].reset_index(drop=True)


def ols(y, X, names):
    f = sm.OLS(np.asarray(y, float), sm.add_constant(np.column_stack(X))).fit()
    return {n: dict(coef=float(f.params[i + 1]), se=float(f.bse[i + 1])) for i, n in enumerate(names)} | dict(r2=float(f.rsquared))


def main(run, ev, out, analysis=None, spans=None, n=60):
    analysis = analysis or run / 'analysis_v5.json'; spans = spans or run / 'spans.json'
    A = json.load(open(analysis)); S = json.load(open(spans))
    temp = eve(ev / 'Eve_Room_5E3E_Temperature.xlsx', 'C'); hum = eve(ev / 'Eve_Room_5E3E_Humidity.xlsx', 'RH')
    assert abs(np.interp(temp.t[5], temp.t, temp.C) - temp.C[5]) < 1e-12   # interpolation self-check
    ids = A['analysis_sets']['primary']; ps = A['per_session']['primary']['gpu_only']
    first = {}
    for s in S['spans']:
        if s['item'] == 'span:1': first.setdefault(str(s['session']), s['start'])
    rows = []
    for i in map(str, ids):
        t0 = first[i]; grid = np.linspace(t0 - 1500, t0, 26)   # the fixed 1500 s cool-down before span 1
        assert temp.t.min() <= grid[0] and grid[-1] <= temp.t.max(), f'session {i} outside the Eve record'
        rows.append(dict(session=int(i), t_span1=t0, hour_local=pd.Timestamp(t0, unit='s', tz=TZ).hour,
                         room_C_at_start=float(np.interp(t0, temp.t, temp.C)),
                         room_C_cooldown_mean=float(np.interp(grid, temp.t, temp.C).mean()),
                         rh_at_start=float(np.interp(t0, hum.t, hum.RH)), T_s=A['sessions'][i]['T_s'],
                         **{f'{m}_{w}': ps[i]['windows'][w][m] for w in ('0', '3', '6') for m in ('P', 'R')}))
    d = pd.DataFrame(rows); assert len(d) == n, len(d)
    room, Ts = d.room_C_cooldown_mean.values, d.T_s.values
    run_win = temp[(temp.t >= d.t_span1.min() - 1500) & (temp.t <= d.t_span1.max())]
    res = dict(
        note='POST HOC, descriptive; not pre-specified. Plain OLS standard errors (no AR(1) inflation).',
        n_sessions=len(d), eve_readings_in_run=int(len(run_win)),
        eve_max_gap_s=float(np.diff(run_win.t).max()),
        room_C_range_run=[float(run_win.C.min()), float(run_win.C.max())],
        room_C_cooldown_mean_range_sessions=[float(room.min()), float(room.max())],
        rh_range_sessions=[float(d.rh_at_start.min()), float(d.rh_at_start.max())],
        T_s_range=[float(Ts.min()), float(Ts.max())],
        corr_T_s_room=float(np.corrcoef(Ts, room)[0, 1]),
        T_s_on_room=ols(Ts, [room], ['room']),
        coldest5_T_s=d.nsmallest(5, 'T_s')[['session', 'hour_local', 'T_s', 'room_C_cooldown_mean']].to_dict('records'),
        warmest5_T_s=d.nlargest(5, 'T_s')[['session', 'hour_local', 'T_s', 'room_C_cooldown_mean']].to_dict('records'),
        models={f'{m}_{w}': dict(on_T_s=ols(d[f'{m}_{w}'], [Ts], ['T_s']), on_room=ols(d[f'{m}_{w}'], [room], ['room']),
                                 on_both=ols(d[f'{m}_{w}'], [Ts, room], ['T_s', 'room']))
                for w in ('0', '3', '6') for m in ('P', 'R')},
        blocks_6h=[dict(start=str(k), n=int(len(g)), room_C=float(g.room_C_cooldown_mean.mean()), T_s=float(g.T_s.mean()),
                        P_3=float(g.P_3.mean()), P_6=float(g.P_6.mean()))
                   for k, g in d.groupby(pd.to_datetime(d.t_span1, unit='s', utc=True).dt.tz_convert(TZ).dt.floor('6h'))],
        sessions=d.to_dict('records'))
    root = Path(__file__).resolve().parents[1]
    res['meta'] = dict(script=str(Path(__file__).resolve().relative_to(root)), script_sha256=sha(__file__),
                       git_hash=subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(),
                       inputs={str(p): sha(p) for p in (analysis, spans,
                                                        ev / 'Eve_Room_5E3E_Temperature.xlsx', ev / 'Eve_Room_5E3E_Humidity.xlsx')},
                       python=sys.version, pandas=pd.__version__, numpy=np.__version__, statsmodels=sm.__version__ if hasattr(sm, '__version__') else None)
    Path(out).write_text(json.dumps(res, indent=1, default=float)); print('->', out)


if __name__ == '__main__':
    x = sys.argv[1:]
    main(Path(x[0]), Path(x[1]), Path(x[2]), *([Path(x[3]), Path(x[4]), int(x[5])] if len(x) == 6 else []))
