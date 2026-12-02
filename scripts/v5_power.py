"""v5 design aid: r2 estimands on v4 data (POST HOC) and power of the v5 tests (noise from v4).

Estimands per session, window w (load spans w+1..w+8, GPU joules in load order):
  L_w = mean(e_{w+6..w+8}); P_w = e_{w+1}/L_w - 1; R_w = (max - min)/L_w (range, flatness); F_w = max|e/L_w - 1| (descriptive).
Temperature T_s = mean of the last 4 cool-down trace readings (2 min) of the session.
v5 test (pre-specified; r4: primary = both ends at n = 60): OLS of the estimand on centred T; SE inflated by sqrt((1+RHO_STAR)/(1-RHO_STAR)), RHO_STAR 0.85;
  equivalence on P_w is an intersection-union test: TOST at both ends (T_min and T_max) of the observed T range must pass;
  flatness: one-sided upper bound of R_w at T_min and at T_max both < 0.01. t on n-2 df, alpha 0.05.
Comparison arms (mean-temperature TOST): plain OLS, Newey-West (maxlags 3), GLSAR(1), fixed inflation.
Usage: python v5_power.py <v4 run folder> <out.json>
"""
import json, sys, warnings
from pathlib import Path
import numpy as np
import statsmodels.api as sm
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from runenv import env_record   # noqa: E402

MARGIN, ALPHA, RHO_STAR = 0.01, 0.05, 0.85
INFL = float(np.sqrt((1 + RHO_STAR) / (1 - RHO_STAR)))
warnings.filterwarnings('ignore')


def window(e, w):
    x = np.asarray(e[w:w + 8], float); L = x[5:].mean()
    return dict(P=float(x[0] / L - 1), R=float((x.max() - x.min()) / L), F=float(np.max(np.abs(x / L - 1))))


def fit(y, T):
    Tc = T - T.mean(); f = sm.OLS(y, sm.add_constant(Tc)).fit()
    def at(t):   # fitted value and inflated SE at temperature t
        v = np.array([1.0, t - T.mean()]); return float(v @ f.params), float(np.sqrt(v @ f.cov_params() @ v) * INFL)
    return f, at, len(y) - 2


def tost_p(m, se, df):
    return float(max(1 - stats.t.cdf((m + MARGIN) / se, df), stats.t.cdf((m - MARGIN) / se, df)))


def equiv_iut(y, T):
    f, at, df = fit(y, T); return max(tost_p(*at(t), df) for t in (T.min(), T.max()))


def flat_upper(y, T):   # one-sided p that the range is below the margin, worst end
    f, at, df = fit(y, T); return max(float(stats.t.cdf((m - MARGIN) / se, df)) for m, se in (at(t) for t in (T.min(), T.max())))


def flat_mean(y, T):   # one-sided p that the range at the mean temperature is below the margin
    f, at, df = fit(y, T); m, se = at(T.mean()); return float(stats.t.cdf((m - MARGIN) / se, df))


def mean_t_tost(y, T, how):
    X = sm.add_constant(T - T.mean())
    if how == 'ols':
        f = sm.OLS(y, X).fit(); se = f.bse[0]
    elif how == 'hac':
        f = sm.OLS(y, X).fit(cov_type='HAC', cov_kwds=dict(maxlags=3)); se = f.bse[0]
    elif how == 'glsar':
        f = sm.GLSAR(y, X, rho=1).iterative_fit(maxiter=10); se = f.bse[0]
    else:
        f = sm.OLS(y, X).fit(); se = f.bse[0] * INFL
    return tost_p(f.params[0], se, len(y) - 2)


def ar1(n, rho, sd, rng):
    e = np.empty(n); e[0] = rng.normal(0, sd)
    for i in range(1, n):
        e[i] = rho * e[i - 1] + rng.normal(0, sd * np.sqrt(1 - rho ** 2))
    return e


def main(d, out, reps=3000):
    o = json.load(open(d / 'warmup_analysis.json')); R = json.load(open(d / 'spans.json')); S = o['sessions']
    load = {}
    for r in o['spans']:
        if r['item'].startswith(('warmup', 'span')):
            load.setdefault(str(r['session']), []).append(r['gpu_j'])
    Tcool = {k: float(np.mean([x[1] for x in v['cold_trace'][-4:]])) for k, v in R['sessions'].items()}
    res = dict(meta=dict(script=__file__, run=str(d), posthoc_and_design_aid=True, rho_star=RHO_STAR, inflation=INFL,
                         temperature='mean of last 4 cold_trace readings', environment=env_record([__file__])))
    # --- r2 estimands on v4 (post hoc). w=0 from none sessions; w=1..3 from warmup sessions (11 load spans).
    est = {}
    for w in range(4):
        cond = 'none' if w == 0 else 'warmup'
        ks = sorted((k for k in load if S[k]['condition'] == cond and int(k) <= 24), key=int)
        V = [window(load[k], w) for k in ks]; T = np.array([Tcool[k] for k in ks])
        e = {m: np.array([v[m] for v in V]) for m in ('P', 'R', 'F')}
        f, at, df = fit(e['P'], T)
        est[f'w{w}'] = dict(n=len(ks), P_mean=float(e['P'].mean()), R_mean=float(e['R'].mean()), F_mean=float(e['F'].mean()),
                            F_equals_absP=int(np.sum(np.isclose(e['F'], np.abs(e['P'])))),
                            T_min=float(T.min()), T_max=float(T.max()), P_at_Tmin=at(T.min())[0], P_at_Tmax=at(T.max())[0],
                            P_iut_p=equiv_iut(e['P'], T), R_flat_p=flat_upper(e['R'], T),
                            P_resid_lag1=float(np.corrcoef(f.resid[:-1], f.resid[1:])[0, 1]),
                            durbin_watson=float(sm.stats.durbin_watson(f.resid)))
    res['v4_estimands'] = est
    # --- noise model from v4 three-span (w=3) sessions
    ks = sorted((k for k in load if S[k]['condition'] == 'warmup' and int(k) <= 24), key=int)
    T3 = np.array([Tcool[k] for k in ks]); P3 = np.array([window(load[k], 3)['P'] for k in ks]); R3 = np.array([window(load[k], 3)['R'] for k in ks])
    bP, aP = np.polyfit(T3, P3, 1); sdP = float((P3 - aP - bP * T3).std(ddof=2))
    bR, aR = np.polyfit(T3, R3, 1); sdR = float((R3 - aR - bR * T3).std(ddof=2))
    T = np.array([Tcool[str(i)] for i in range(2, 26)]); Tc = T - T.mean()   # sessions 2-25: the lead-in removes the cold first session
    res['noise'] = dict(beta_P=float(bP), sd_P=sdP, beta_R=float(bR), sd_R=sdR, T_v4=T.tolist())
    rng = np.random.default_rng(11); pw = res['power'] = {}
    for rho in (0.0, 0.6, 0.85):
        # equivalence (IUT at both ends) for P; mu = value at mean T
        for mu in (-0.01, -0.005, 0.0, 0.003, 0.006):
            pw[f'P_meanT rho={rho} mu={mu}'] = float(np.mean([mean_t_tost(mu + bP * Tc + ar1(24, rho, sdP, rng), T, 'infl') < ALPHA for _ in range(reps)]))
            pw[f'P_iut rho={rho} mu={mu}'] = float(np.mean([equiv_iut(mu + bP * Tc + ar1(24, rho, sdP, rng), T) < ALPHA for _ in range(reps)]))
        # flatness on range; mu_R = range at mean T
        for mu in (0.006, 0.008, 0.01, 0.0142):
            pw[f'R_flat_meanT rho={rho} mu={mu}'] = float(np.mean([flat_mean(mu + bR * Tc + ar1(24, rho, sdR, rng), T) < ALPHA for _ in range(reps)]))
            pw[f'R_flat rho={rho} mu={mu}'] = float(np.mean([flat_upper(mu + bR * Tc + ar1(24, rho, sdR, rng), T) < ALPHA for _ in range(reps)]))
        # comparison of SE methods at the margin (mean-temperature TOST)
        for how in ('ols', 'hac', 'glsar', 'infl'):
            pw[f'size_meanT {how} rho={rho}'] = float(np.mean([mean_t_tost(-0.01 + bP * Tc + ar1(24, rho, sdP, rng), T, how) < ALPHA for _ in range(reps)]))
    # warmer/colder run: v4 temperatures shifted by +-1 C, true P -0.005 at the v4 mean
    for sh in (-1.0, 1.0):
        pw[f'P_meanT shift={sh}C mu_v4mean=-0.005 rho=0.6'] = float(np.mean([mean_t_tost(-0.005 + bP * (Tc + sh) + ar1(24, 0.6, sdP, rng), T + sh, 'infl') < ALPHA for _ in range(reps)]))
        pw[f'P_iut shift={sh}C mu_v4mean=-0.005 rho=0.6'] = float(np.mean([equiv_iut(-0.005 + bP * (Tc + sh) + ar1(24, 0.6, sdP, rng), T + sh) < ALPHA for _ in range(reps)]))
    # r4 (author choice 2026-11-22): primary = both ends (IUT), n = 60, fixed factor at RHO_STAR; v4 temperatures repeated
    p6 = res['power_n60'] = {}
    for n in (36, 48, 60, 72):   # sample-size curve, true P -0.005 at the mean, rho 0
        Tn = np.resize(T, n); p6[f'P_iut n={n} rho=0.0 mu=-0.005'] = rate(equiv_iut, -0.005, bP, sdP, 0.0, Tn, rng)
    T6 = np.resize(T, 60); m6 = T6.mean()
    for rho in (0.0, 0.6, 0.85):
        for mu in (-0.005, 0.0, 0.006):
            p6[f'P_iut rho={rho} mu={mu}'] = rate(equiv_iut, mu, bP, sdP, rho, T6, rng)
            p6[f'P_meanT rho={rho} mu={mu}'] = rate(lambda y, t: mean_t_tost(y, t, 'infl'), mu, bP, sdP, rho, T6, rng)
        # false pass: the fitted line sits on the margin at the worse end (P: coldest start; R: coldest start, slope < 0)
        p6[f'P_iut false pass cold end at -0.01 rho={rho}'] = rate(equiv_iut, -0.01 - bP * (T6.min() - m6), bP, sdP, rho, T6, rng)
        p6[f'P_meanT false pass mean at -0.01 rho={rho}'] = rate(lambda y, t: mean_t_tost(y, t, 'infl'), -0.01, bP, sdP, rho, T6, rng)
        for mu in (0.006, 0.008):
            p6[f'R_flat rho={rho} mu={mu}'] = rate(flat_upper, mu, bR, sdR, rho, T6, rng)
        p6[f'R_flat false pass cold end at 0.01 rho={rho}'] = rate(flat_upper, 0.01 - bR * (T6.min() - m6), bR, sdR, rho, T6, rng)
    for sh in (-1.0, 1.0):
        p6[f'P_iut shift={sh}C mu_v4mean=-0.005 rho=0.6'] = rate(equiv_iut, -0.005 + bP * sh, bP, sdP, 0.6, T6 + sh, rng)
    json.dump(res, open(out, 'w'), indent=1, default=str)
    print(json.dumps(dict(v4_estimands=est, noise={k: v for k, v in res['noise'].items() if k != 'T_v4'}, power=pw, power_n60=p6), indent=1))


def rate(test, mu, b, sd, rho, T, rng, reps=2000):
    """Share of simulated runs that pass `test`: true value mu at the mean of T, slope b, AR(1) noise (rho, sd)."""
    Tc = T - T.mean()
    return float(np.mean([test(mu + b * Tc + ar1(len(T), rho, sd, rng), T) < ALPHA for _ in range(reps)]))


if __name__ == '__main__':
    x = [1.0] * 5 + [1.0, 1.0, 1.0]; assert window(x, 0) == dict(P=0.0, R=0.0, F=0.0)   # self-checks
    w = window([0.9, 1, 1, 1, 1.02, 1, 1, 1], 0); assert abs(w['P'] + 0.1) < 1e-12 and abs(w['R'] - 0.12) < 1e-12 and abs(w['F'] - 0.1) < 1e-12
    rng0 = np.random.default_rng(0); e = ar1(20000, 0.6, 1.0, rng0); assert abs(np.corrcoef(e[:-1], e[1:])[0, 1] - 0.6) < 0.03
    main(Path(sys.argv[1]), Path(sys.argv[2]))
